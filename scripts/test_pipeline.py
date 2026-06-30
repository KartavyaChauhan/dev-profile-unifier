"""Smoke test for end-to-end IdentityPipelineOrchestrator execution."""

from __future__ import annotations

import json
import logging
import time
import uuid

from app.entity_resolution.models import ResolutionDecisionValue
from app.pipeline import IdentityPipelineOrchestrator, PipelineResult
from app.pipeline.schemas import PipelineErrorInfo
from app.pipeline.services import choose_top_match, choose_top_review

IDENTIFIER = "torvalds"
logger = logging.getLogger(__name__)


def main() -> None:
    orchestrator = IdentityPipelineOrchestrator()
    try:
        result = orchestrator.resolve(IDENTIFIER)
        logger.info(
            "pipeline_result\n%s",
            json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True),
        )
        return
    except Exception as exc:
        result = _recover_partial_result(
            orchestrator=orchestrator, identifier=IDENTIFIER, error=exc
        )
        logger.info(
            "pipeline_partial_result\n%s",
            json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True),
        )


def _recover_partial_result(
    *,
    orchestrator: IdentityPipelineOrchestrator,
    identifier: str,
    error: Exception,
) -> PipelineResult:
    request_id = uuid.uuid4()
    started = time.perf_counter()
    errors: list[PipelineErrorInfo] = [
        PipelineErrorInfo(
            stage="pipeline.resolve",
            type="temporary",
            retryable=True,
            reason=f"{error.__class__.__name__}: {error}",
        )
    ]

    providers_attempted: list[str] = []
    providers_succeeded: list[str] = []
    providers_failed: list[str] = []
    entity_resolution_run_id: str | None = None
    canonical_person_id: str | None = None
    gemini_invoked = False
    summary_generated = False
    final_decision = ResolutionDecisionValue.NO_MATCH
    final_confidence = 0.0

    ingestion_profile_ids: list[uuid.UUID] = []
    resolution_results = []
    best_match = None
    best_review = None

    try:
        ingestion_output = orchestrator.ingestion_stage.run(
            identifier=identifier, request_id=request_id
        )
        errors.extend(ingestion_output.errors)
        ingestion_profile_ids = ingestion_output.external_profile_ids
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
    except Exception as exc:
        errors.append(
            PipelineErrorInfo(
                stage="ingestion",
                type="temporary",
                retryable=True,
                reason=f"{exc.__class__.__name__}: {exc}",
            )
        )

    if len(ingestion_profile_ids) >= 2:
        try:
            resolution_output = orchestrator.resolution_stage.run(
                profile_ids=ingestion_profile_ids
            )
            errors.extend(resolution_output.errors)
            resolution_results = resolution_output.results
        except Exception as exc:
            errors.append(
                PipelineErrorInfo(
                    stage="resolution",
                    type="temporary",
                    retryable=True,
                    reason=f"{exc.__class__.__name__}: {exc}",
                )
            )

    if resolution_results:
        best_match = choose_top_match(resolution_results)
        best_review = choose_top_review(resolution_results)
        best_any = max(resolution_results, key=lambda item: item.confidence)
        entity_resolution_run_id = (
            str(best_any.entity_resolution_run_id)
            if best_any.entity_resolution_run_id
            else None
        )
        final_decision = best_any.decision
        final_confidence = best_any.confidence

    if best_match is not None:
        try:
            canonical = orchestrator.canonical_stage.run(
                profile_ids=sorted(
                    {best_match.left_profile_id, best_match.right_profile_id}
                ),
                resolution=best_match,
            )
            canonical_person_id = canonical.canonical_person_id
            final_decision = ResolutionDecisionValue.MATCH
            final_confidence = best_match.confidence
        except Exception as exc:
            errors.append(
                PipelineErrorInfo(
                    stage="canonical",
                    type="temporary",
                    retryable=True,
                    reason=f"{exc.__class__.__name__}: {exc}",
                )
            )
    elif best_review is not None:
        try:
            verification = orchestrator.gemini_stage.run(resolution=best_review)
            gemini_invoked = verification.performed
            summary_generated = verification.persisted
            final_decision = verification.final_decision
            final_confidence = verification.final_confidence
            if verification.final_decision == ResolutionDecisionValue.MATCH:
                try:
                    canonical = orchestrator.canonical_stage.run(
                        profile_ids=sorted(
                            {best_review.left_profile_id, best_review.right_profile_id}
                        ),
                        resolution=best_review,
                    )
                    canonical_person_id = canonical.canonical_person_id
                except Exception as exc:
                    errors.append(
                        PipelineErrorInfo(
                            stage="canonical_after_gemini",
                            type="temporary",
                            retryable=True,
                            reason=f"{exc.__class__.__name__}: {exc}",
                        )
                    )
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

    duration_ms = (time.perf_counter() - started) * 1000
    return PipelineResult(
        request_id=str(request_id),
        duration_ms=duration_ms,
        providers_attempted=providers_attempted,
        providers_succeeded=providers_succeeded,
        providers_failed=providers_failed,
        entity_resolution_run_id=entity_resolution_run_id,
        canonical_person_id=canonical_person_id,
        gemini_invoked=gemini_invoked,
        final_confidence=final_confidence,
        final_decision=final_decision.value,
        summary_generated=summary_generated,
        errors=errors,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
