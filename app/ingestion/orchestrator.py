"""Provider-neutral ingestion orchestration."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.database.db import SessionLocal, get_engine
from app.database.enums import TriggerType
from app.database.models import IngestionRun
from app.ingestion.exceptions import IngestionError
from app.ingestion.providers import (
    ProviderClient,
    ProviderInfo,
    ProviderMapper,
    ProviderPipeline,
)
from app.ingestion.repository import IngestionRepository, ProfileUpsertResult
from app.ingestion.schemas import IngestionResult

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], Session]


class IngestionOrchestrator:
    """Coordinates provider fetch, raw persistence, normalization, and upsert.

    The orchestrator contains no provider-specific branching. Adding a platform
    requires a ProviderClient and ProviderMapper with matching ProviderInfo.
    """

    def __init__(
        self,
        *,
        client: ProviderClient | None = None,
        mapper: ProviderMapper | None = None,
        providers: list[ProviderPipeline] | None = None,
        repository: IngestionRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        pipelines = providers or []
        if client is not None or mapper is not None:
            if client is None or mapper is None:
                raise IngestionError("Both provider client and mapper are required.")
            pipelines = [*pipelines, ProviderPipeline(client=client, mapper=mapper)]
        if not pipelines:
            raise IngestionError("At least one provider pipeline is required.")

        self._pipelines = self._validate_pipelines(pipelines)
        self._default_provider_slug = pipelines[0].provider.slug
        self.repository = repository or IngestionRepository()
        self._uses_default_session_factory = session_factory is None
        self.session_factory = session_factory or SessionLocal

    @property
    def provider(self) -> ProviderInfo:
        return self._pipelines[self._default_provider_slug].provider

    def ingest_username(
        self,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> IngestionResult:
        """Run ingestion for one username on one provider."""

        return self.ingest_provider(
            self._default_provider_slug,
            username,
            request_id=request_id,
            trigger_type=trigger_type,
        )

    def ingest_provider(
        self,
        provider_slug: str,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> IngestionResult:
        """Run ingestion for a specific registered provider."""

        pipeline = self._get_pipeline(provider_slug)
        normalized_username = self._normalize_username(username)
        start = time.perf_counter()
        run_id: uuid.UUID | None = None

        try:
            run_id = self._create_running_ingestion_run(
                provider=pipeline.provider,
                username=normalized_username,
                request_id=request_id,
                trigger_type=trigger_type,
            )
            raw_responses = pipeline.client.fetch_all(normalized_username)
            normalized_profile = pipeline.mapper.to_normalized_profile(
                normalized_username, raw_responses
            )

            with self._new_session() as session:
                with session.begin():
                    ingestion_run = self._get_run(session, run_id)
                    data_source = self.repository.get_or_create_data_source(
                        session, pipeline.provider
                    )
                    raw_by_endpoint = self.repository.persist_raw_responses(
                        session,
                        ingestion_run=ingestion_run,
                        data_source=data_source,
                        username=normalized_username,
                        responses=raw_responses,
                    )
                    primary_raw_response = raw_by_endpoint[
                        normalized_profile.primary_raw_endpoint
                    ]
                    profile_result = self.repository.upsert_external_profile(
                        session,
                        data_source=data_source,
                        raw_response=primary_raw_response,
                        normalized_profile=normalized_profile,
                    )
                    attributes_created = self.repository.replace_profile_attributes(
                        session,
                        profile=profile_result.profile,
                        attributes=normalized_profile.attributes,
                        raw_by_endpoint=raw_by_endpoint,
                    )
                    duration_ms = self._duration_ms(start)
                    self.repository.mark_run_succeeded(
                        session,
                        run_id,
                        records_created=len(raw_responses)
                        + attributes_created
                        + int(profile_result.created),
                        records_updated=int(profile_result.updated),
                        duration_ms=duration_ms,
                    )

            self._log_success(
                provider=pipeline.provider,
                username=normalized_username,
                run_id=run_id,
                raw_count=len(raw_responses),
                attribute_count=attributes_created,
                profile_result=profile_result,
                duration_ms=duration_ms,
            )
            return IngestionResult(
                provider=pipeline.provider.slug,
                ingestion_run_id=str(run_id),
                external_profile_id=str(profile_result.profile.id),
                username=normalized_username,
                status="succeeded",
                raw_responses_created=len(raw_responses),
                attributes_created=attributes_created,
                profile_created=profile_result.created,
                profile_updated=profile_result.updated,
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = self._duration_ms(start)
            failure_type, retryable = self._classify_failure(exc)
            error_message = self._error_message(exc)
            logger.exception(
                "provider_ingestion_failed",
                extra={
                    "provider": pipeline.provider.slug,
                    "username": normalized_username,
                    "ingestion_run_id": str(run_id) if run_id else None,
                    "duration_ms": round(duration_ms, 2),
                    "error": error_message,
                },
            )
            if run_id is not None:
                self._mark_failed(
                    pipeline.provider,
                    run_id,
                    error_message=error_message,
                    duration_ms=duration_ms,
                )
            return IngestionResult(
                provider=pipeline.provider.slug,
                ingestion_run_id=str(run_id) if run_id else "",
                username=normalized_username,
                status="failed",
                duration_ms=duration_ms,
                error_message=error_message,
                error_class=exc.__class__.__name__,
                error_status_code=self._status_code(exc),
                failure_type=failure_type,
                retryable=retryable,
            )

    def ingest_all(
        self,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> list[IngestionResult]:
        """Run ingestion across every registered provider."""

        return [
            self.ingest_provider(
                provider_slug,
                username,
                request_id=request_id,
                trigger_type=trigger_type,
            )
            for provider_slug in self._pipelines
        ]

    def _create_running_ingestion_run(
        self,
        *,
        provider: ProviderInfo,
        username: str,
        request_id: uuid.UUID | None,
        trigger_type: TriggerType,
    ) -> uuid.UUID:
        with self._new_session() as session:
            with session.begin():
                self.repository.get_or_create_data_source(session, provider)
                run = self.repository.create_ingestion_run(
                    session,
                    provider=provider,
                    username=username,
                    request_id=request_id,
                    trigger_type=trigger_type,
                )
                run_id = run.id

        logger.info(
            "provider_ingestion_started",
            extra={
                "provider": provider.slug,
                "username": username,
                "ingestion_run_id": str(run_id),
            },
        )
        return run_id

    def _mark_failed(
        self,
        provider: ProviderInfo,
        run_id: uuid.UUID,
        *,
        error_message: str,
        duration_ms: float,
    ) -> None:
        try:
            with self._new_session() as session:
                with session.begin():
                    self.repository.mark_run_failed(
                        session,
                        run_id,
                        error_message=error_message,
                        duration_ms=duration_ms,
                    )
        except Exception as exc:
            logger.exception(
                "provider_ingestion_failure_status_update_failed",
                extra={
                    "provider": provider.slug,
                    "ingestion_run_id": str(run_id),
                    "error": str(exc),
                },
            )

    def _get_run(self, session: Session, run_id: uuid.UUID) -> IngestionRun:
        run = session.get(IngestionRun, run_id)
        if run is None:
            raise IngestionError(f"Ingestion run does not exist: {run_id}")
        return run

    def _new_session(self) -> Session:
        if self._uses_default_session_factory:
            get_engine()
        return self.session_factory()

    def _normalize_username(self, username: str) -> str:
        normalized = username.strip()
        if not normalized:
            raise IngestionError("Provider username must not be empty.")
        return normalized

    def _validate_pipelines(
        self, pipelines: list[ProviderPipeline]
    ) -> dict[str, ProviderPipeline]:
        validated: dict[str, ProviderPipeline] = {}
        for pipeline in pipelines:
            if pipeline.client.provider.slug != pipeline.mapper.provider.slug:
                raise IngestionError(
                    "Provider client and mapper must use the same provider slug."
                )
            if pipeline.provider.slug in validated:
                raise IngestionError(
                    f"Duplicate provider pipeline registered: {pipeline.provider.slug}"
                )
            validated[pipeline.provider.slug] = pipeline
        return validated

    def _get_pipeline(self, provider_slug: str) -> ProviderPipeline:
        try:
            return self._pipelines[provider_slug]
        except KeyError as exc:
            raise IngestionError(
                f"Provider is not registered: {provider_slug}"
            ) from exc

    def _duration_ms(self, start: float) -> float:
        return (time.perf_counter() - start) * 1000

    def _error_message(self, exc: Exception) -> str:
        return f"{exc.__class__.__name__}: {exc}"

    def _status_code(self, exc: Exception) -> int | None:
        value = getattr(exc, "status_code", None)
        return value if isinstance(value, int) else None

    def _classify_failure(self, exc: Exception) -> tuple[str, bool]:
        name = exc.__class__.__name__
        status_code = self._status_code(exc)

        if name.endswith("UserNotFoundError"):
            return "permanent", False
        if name.endswith("ConfigurationError"):
            return "permanent", False
        if name.endswith("RateLimitError"):
            return "temporary", True
        if name.endswith("RequestError"):
            return "temporary", True
        if name.endswith("APIError"):
            if status_code == 404:
                return "permanent", False
            if status_code in {408, 429, 500, 502, 503, 504}:
                return "temporary", True
            return "permanent", False

        return "temporary", True

    def _log_success(
        self,
        *,
        provider: ProviderInfo,
        username: str,
        run_id: uuid.UUID,
        raw_count: int,
        attribute_count: int,
        profile_result: ProfileUpsertResult,
        duration_ms: float,
    ) -> None:
        logger.info(
            "provider_ingestion_succeeded",
            extra={
                "provider": provider.slug,
                "username": username,
                "ingestion_run_id": str(run_id),
                "external_profile_id": str(profile_result.profile.id),
                "duration_ms": round(duration_ms, 2),
                "raw_responses_created": raw_count,
                "attributes_created": attribute_count,
                "profile_created": profile_result.created,
                "profile_updated": profile_result.updated,
            },
        )
