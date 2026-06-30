"""Production orchestration layer for end-to-end identity resolution."""

from __future__ import annotations

import logging
import time
import uuid

from app.entity_resolution.models import ResolutionDecisionValue
from app.pipeline.schemas import PipelineErrorInfo, PipelineResult
from app.pipeline.services import (
    CanonicalStageService,
    GeminiStageService,
    IngestionStageService,
    ResolutionStageOutput,
    ResolutionStageService,
    choose_top_match,
    choose_top_review,
)

logger = logging.getLogger(__name__)


class IdentityPipelineOrchestrator:
    """Coordinates ingestion, resolution, canonicalization, and Gemini verification."""

    def __init__(
        self,
        *,
        ingestion_stage: IngestionStageService | None = None,
        resolution_stage: ResolutionStageService | None = None,
        canonical_stage: CanonicalStageService | None = None,
        gemini_stage: GeminiStageService | None = None,
    ) -> None:
        self.ingestion_stage = ingestion_stage or IngestionStageService()
        self.resolution_stage = resolution_stage or ResolutionStageService()
        self.canonical_stage = canonical_stage or CanonicalStageService()
        self.gemini_stage = gemini_stage or GeminiStageService()

    def resolve(self, identifier: str) -> PipelineResult:
        """Run the production identity pipeline for a single external identifier."""

        request_id = uuid.uuid4()
        started = time.perf_counter()
        errors: list[PipelineErrorInfo] = []

        logger.info(
            "pipeline_started",
            extra={"request_id": str(request_id), "identifier": identifier},
        )

        ingestion_output = self.ingestion_stage.run(
            identifier=identifier, request_id=request_id
        )
        errors.extend(ingestion_output.errors)
        providers_attempted = [result.provider for result in ingestion_output.results]
        providers_succeeded = [
            result.provider
            for result in ingestion_output.results
            if result.status == "succeeded"
        ]
        providers_failed = [
            result.provider
            for result in ingestion_output.results
            if result.status != "succeeded"
        ]

        if len(ingestion_output.external_profile_ids) < 2:
            duration_ms = (time.perf_counter() - started) * 1000
            result = PipelineResult(
                request_id=str(request_id),
                duration_ms=duration_ms,
                providers_attempted=providers_attempted,
                providers_succeeded=providers_succeeded,
                providers_failed=providers_failed,
                final_confidence=0.0,
                final_decision=ResolutionDecisionValue.NO_MATCH.value,
                summary_generated=False,
                errors=[
                    *errors,
                    PipelineErrorInfo(
                        stage="pipeline",
                        type="temporary",
                        retryable=True,
                        reason="Insufficient profiles after ingestion.",
                    ),
                ],
            )
            logger.info("pipeline_completed", extra=result.model_dump(mode="json"))
            return result

        resolution_output = self.resolution_stage.run(
            profile_ids=ingestion_output.external_profile_ids
        )
        errors.extend(resolution_output.errors)

        pipeline_result = self._resolve_post_resolution(
            request_id=request_id,
            started=started,
            resolution_output=resolution_output,
            providers_attempted=providers_attempted,
            providers_succeeded=providers_succeeded,
            providers_failed=providers_failed,
            errors=errors,
        )
        logger.info("pipeline_completed", extra=pipeline_result.model_dump(mode="json"))
        return pipeline_result

    def _resolve_post_resolution(
        self,
        *,
        request_id: uuid.UUID,
        started: float,
        resolution_output: ResolutionStageOutput,
        providers_attempted: list[str],
        providers_succeeded: list[str],
        providers_failed: list[str],
        errors: list[PipelineErrorInfo],
    ) -> PipelineResult:
        duration_ms = (time.perf_counter() - started) * 1000
        if not resolution_output.results:
            return PipelineResult(
                request_id=str(request_id),
                duration_ms=duration_ms,
                providers_attempted=providers_attempted,
                providers_succeeded=providers_succeeded,
                providers_failed=providers_failed,
                final_confidence=0.0,
                final_decision=ResolutionDecisionValue.NO_MATCH.value,
                summary_generated=False,
                errors=[
                    *errors,
                    PipelineErrorInfo(
                        stage="pipeline",
                        type="temporary",
                        retryable=True,
                        reason="No resolution results were produced.",
                    ),
                ],
            )

        best_match = choose_top_match(resolution_output.results)
        if best_match is not None:
            canonical_profile_ids = sorted(
                {best_match.left_profile_id, best_match.right_profile_id}
            )
            canonical = self.canonical_stage.run(
                profile_ids=canonical_profile_ids, resolution=best_match
            )
            duration_ms = (time.perf_counter() - started) * 1000
            return PipelineResult(
                request_id=str(request_id),
                duration_ms=duration_ms,
                providers_attempted=providers_attempted,
                providers_succeeded=providers_succeeded,
                providers_failed=providers_failed,
                entity_resolution_run_id=(
                    str(best_match.entity_resolution_run_id)
                    if best_match.entity_resolution_run_id
                    else None
                ),
                canonical_person_id=canonical.canonical_person_id,
                gemini_invoked=False,
                final_confidence=best_match.confidence,
                final_decision=best_match.decision.value,
                summary_generated=False,
                errors=errors,
            )

        best_review = choose_top_review(resolution_output.results)
        if best_review is None:
            best_no_match = max(
                resolution_output.results, key=lambda item: item.confidence
            )
            return PipelineResult(
                request_id=str(request_id),
                duration_ms=duration_ms,
                providers_attempted=providers_attempted,
                providers_succeeded=providers_succeeded,
                providers_failed=providers_failed,
                entity_resolution_run_id=(
                    str(best_no_match.entity_resolution_run_id)
                    if best_no_match.entity_resolution_run_id
                    else None
                ),
                gemini_invoked=False,
                final_confidence=best_no_match.confidence,
                final_decision=best_no_match.decision.value,
                summary_generated=False,
                errors=errors,
            )

        gemini_invoked = False
        summary_generated = False
        final_decision = best_review.decision
        final_confidence = best_review.confidence
        canonical_person_id: str | None = None
        try:
            verification = self.gemini_stage.run(resolution=best_review)
            gemini_invoked = verification.performed
            summary_generated = verification.persisted
            final_decision = verification.final_decision
            final_confidence = verification.final_confidence
            if verification.final_decision == ResolutionDecisionValue.MATCH:
                canonical = self.canonical_stage.run(
                    profile_ids=sorted(
                        {best_review.left_profile_id, best_review.right_profile_id}
                    ),
                    resolution=best_review,
                )
                canonical_person_id = canonical.canonical_person_id
        except Exception as exc:
            errors.append(
                PipelineErrorInfo(
                    provider="gemini",
                    stage="gemini_verification",
                    type="temporary",
                    retryable=True,
                    reason=f"{exc.__class__.__name__}: {exc}",
                )
            )
            logger.exception(
                "pipeline_gemini_stage_failed",
                extra={
                    "request_id": str(request_id),
                    "left_profile_id": str(best_review.left_profile_id),
                    "right_profile_id": str(best_review.right_profile_id),
                },
            )

        duration_ms = (time.perf_counter() - started) * 1000
        return PipelineResult(
            request_id=str(request_id),
            duration_ms=duration_ms,
            providers_attempted=providers_attempted,
            providers_succeeded=providers_succeeded,
            providers_failed=providers_failed,
            entity_resolution_run_id=str(best_review.entity_resolution_run_id)
            if best_review.entity_resolution_run_id
            else None,
            canonical_person_id=canonical_person_id,
            gemini_invoked=gemini_invoked,
            final_confidence=final_confidence,
            final_decision=final_decision.value,
            summary_generated=summary_generated,
            errors=errors,
        )
