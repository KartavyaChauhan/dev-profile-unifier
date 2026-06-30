"""Composable stage services used by pipeline orchestration."""

from __future__ import annotations

import itertools
import logging
import uuid
from dataclasses import dataclass
from typing import Literal, cast

from app.canonical.models import CanonicalBuildResult
from app.canonical.services import CanonicalProfileService
from app.database.enums import TriggerType
from app.entity_resolution.models import ResolutionDecisionValue, ResolutionResult
from app.entity_resolution.services import EntityResolutionService
from app.ingestion.orchestrator import IngestionOrchestrator
from app.ingestion.registry import build_default_ingestion_orchestrator
from app.ingestion.schemas import IngestionResult
from app.llm.schemas import VerificationResult
from app.pipeline.schemas import PipelineErrorInfo
from app.llm.service import GeminiVerificationService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestionStageOutput:
    results: list[IngestionResult]
    external_profile_ids: list[uuid.UUID]
    errors: list[PipelineErrorInfo]


@dataclass(frozen=True)
class ResolutionStageOutput:
    results: list[ResolutionResult]
    errors: list[PipelineErrorInfo]


class IngestionStageService:
    """Runs provider-neutral ingestion across registered providers."""

    def __init__(self, *, orchestrator: IngestionOrchestrator | None = None) -> None:
        self.orchestrator = orchestrator or build_default_ingestion_orchestrator()

    def run(self, *, identifier: str, request_id: uuid.UUID) -> IngestionStageOutput:
        results = self.orchestrator.ingest_all(
            identifier,
            request_id=request_id,
            trigger_type=TriggerType.API_REQUEST,
        )
        errors: list[PipelineErrorInfo] = []
        external_profile_ids: list[uuid.UUID] = []
        seen: set[uuid.UUID] = set()
        for result in results:
            if result.status != "succeeded":
                errors.append(classify_provider_ingestion_error(result))
                continue
            if not result.external_profile_id:
                errors.append(
                    PipelineErrorInfo(
                        provider=result.provider,
                        stage="ingestion",
                        type="temporary",
                        retryable=True,
                        reason="Missing external profile id from provider ingestion result.",
                    )
                )
                continue
            profile_id = uuid.UUID(result.external_profile_id)
            if profile_id in seen:
                continue
            seen.add(profile_id)
            external_profile_ids.append(profile_id)

        return IngestionStageOutput(
            results=results, external_profile_ids=external_profile_ids, errors=errors
        )


class ResolutionStageService:
    """Runs pairwise entity resolution over ingested profile ids."""

    def __init__(self, *, service: EntityResolutionService | None = None) -> None:
        self.service = service or EntityResolutionService()

    def run(self, *, profile_ids: list[uuid.UUID]) -> ResolutionStageOutput:
        if len(profile_ids) < 2:
            return ResolutionStageOutput(
                results=[],
                errors=[
                    PipelineErrorInfo(
                        stage="resolution",
                        type="permanent",
                        retryable=False,
                        reason="Insufficient profiles for pairwise resolution.",
                    )
                ],
            )

        results: list[ResolutionResult] = []
        errors: list[PipelineErrorInfo] = []
        for left_id, right_id in itertools.combinations(profile_ids, 2):
            try:
                results.append(self.service.resolve_pair(left_id, right_id))
            except Exception as exc:
                errors.append(
                    PipelineErrorInfo(
                        stage="resolution",
                        type="temporary",
                        retryable=True,
                        reason=(
                            f"Pairwise resolution failed for {left_id} vs {right_id}: "
                            f"{exc.__class__.__name__}: {exc}"
                        ),
                    )
                )
                logger.exception(
                    "pipeline_resolution_pair_failed",
                    extra={
                        "left_profile_id": str(left_id),
                        "right_profile_id": str(right_id),
                    },
                )

        return ResolutionStageOutput(results=results, errors=errors)


class CanonicalStageService:
    """Builds or updates canonical person from matched profiles."""

    def __init__(self, *, service: CanonicalProfileService | None = None) -> None:
        self.service = service or CanonicalProfileService()

    def run(
        self,
        *,
        profile_ids: list[uuid.UUID],
        resolution: ResolutionResult,
    ) -> CanonicalBuildResult:
        return self.service.build_from_profile_ids(
            profile_ids,
            entity_resolution_run_id=resolution.entity_resolution_run_id,
            entity_resolution_candidate_id=resolution.entity_resolution_candidate_id,
        )


class GeminiStageService:
    """Runs Gemini verification only for REVIEW outcomes."""

    def __init__(self, *, service: GeminiVerificationService | None = None) -> None:
        self.service = service or GeminiVerificationService()

    def run(self, *, resolution: ResolutionResult) -> VerificationResult:
        return self.service.verify(resolution)


def choose_top_match(results: list[ResolutionResult]) -> ResolutionResult | None:
    matches = [
        result for result in results if result.decision == ResolutionDecisionValue.MATCH
    ]
    if not matches:
        return None
    return max(matches, key=lambda result: result.confidence)


def choose_top_review(results: list[ResolutionResult]) -> ResolutionResult | None:
    reviews = [
        result
        for result in results
        if result.decision == ResolutionDecisionValue.REVIEW
    ]
    if not reviews:
        return None
    return max(reviews, key=lambda result: result.confidence)


def classify_provider_ingestion_error(result: IngestionResult) -> PipelineErrorInfo:
    message = result.error_message or "unknown_error"
    error_class = result.error_class or "UnknownError"

    if (
        result.failure_type in {"temporary", "permanent"}
        and result.retryable is not None
    ):
        failure_type = cast(Literal["temporary", "permanent"], result.failure_type)
        return PipelineErrorInfo(
            provider=result.provider,
            stage="ingestion",
            type=failure_type,
            retryable=result.retryable,
            reason=_human_reason(error_class=error_class, message=message),
        )

    return PipelineErrorInfo(
        provider=result.provider,
        stage="ingestion",
        type="temporary",
        retryable=True,
        reason=_human_reason(error_class=error_class, message=message),
    )


def _human_reason(*, error_class: str, message: str) -> str:
    if error_class.endswith("UserNotFoundError"):
        return "User not found"
    if error_class.endswith("RateLimitError"):
        return "Rate limit exceeded"
    if error_class.endswith("ConfigurationError"):
        return "Configuration error"
    if error_class.endswith("RequestError"):
        return "Upstream request failed"
    if error_class.endswith("APIError") and "non-json" in message.lower():
        return "Non-JSON response"
    return message
