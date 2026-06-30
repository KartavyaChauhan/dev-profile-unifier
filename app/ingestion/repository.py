"""Provider-neutral persistence helpers for ingestion."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database.enums import IngestionRunStatus, TriggerType
from app.database.models import (
    DataSource,
    ExternalProfile,
    ExternalProfileAttribute,
    IngestionRun,
    RawExternalResponse,
)
from app.ingestion.providers import ProviderInfo
from app.ingestion.schemas import (
    NormalizedAttribute,
    NormalizedProfile,
    RawProviderResponse,
)

DEFAULT_ATTRIBUTE_CONFIDENCE = Decimal("1.0000")


@dataclass(frozen=True)
class ProfileUpsertResult:
    """Result of creating or updating an external profile."""

    profile: ExternalProfile
    created: bool
    updated: bool


class IngestionRepository:
    """Database-only operations shared by all provider ingestion flows."""

    def get_or_create_data_source(
        self, session: Session, provider: ProviderInfo
    ) -> DataSource:
        data_source = session.scalar(
            select(DataSource).where(DataSource.slug == provider.slug)
        )
        if data_source:
            return data_source

        data_source = DataSource(
            name=provider.name,
            slug=provider.slug,
            base_url=provider.base_url,
            is_active=True,
        )
        session.add(data_source)
        session.flush()
        return data_source

    def create_ingestion_run(
        self,
        session: Session,
        *,
        provider: ProviderInfo,
        username: str,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> IngestionRun:
        run = IngestionRun(
            request_id=request_id,
            trigger_type=trigger_type,
            status=IngestionRunStatus.RUNNING,
            started_at=datetime.now(UTC),
            run_metadata={"source": provider.slug, "username": username},
        )
        session.add(run)
        session.flush()
        return run

    def mark_run_succeeded(
        self,
        session: Session,
        run_id: uuid.UUID,
        *,
        records_created: int,
        records_updated: int,
        duration_ms: float,
    ) -> None:
        run = session.get(IngestionRun, run_id)
        if run is None:
            return
        run.status = IngestionRunStatus.SUCCEEDED
        run.finished_at = datetime.now(UTC)
        run.error_message = None
        run.run_metadata = {
            **(run.run_metadata or {}),
            "duration_ms": round(duration_ms, 2),
            "records_created": records_created,
            "records_updated": records_updated,
        }

    def mark_run_failed(
        self,
        session: Session,
        run_id: uuid.UUID,
        *,
        error_message: str,
        duration_ms: float,
    ) -> None:
        run = session.get(IngestionRun, run_id)
        if run is None:
            return
        run.status = IngestionRunStatus.FAILED
        run.finished_at = datetime.now(UTC)
        run.error_message = error_message[:2000]
        run.run_metadata = {
            **(run.run_metadata or {}),
            "duration_ms": round(duration_ms, 2),
            "error_type": "ingestion_failure",
        }

    def persist_raw_responses(
        self,
        session: Session,
        *,
        ingestion_run: IngestionRun,
        data_source: DataSource,
        username: str,
        responses: list[RawProviderResponse],
    ) -> dict[str, RawExternalResponse]:
        raw_by_endpoint: dict[str, RawExternalResponse] = {}
        for response in responses:
            raw_response = RawExternalResponse(
                ingestion_run_id=ingestion_run.id,
                data_source_id=data_source.id,
                external_identifier=username,
                request_url=response.request_url,
                request_params={
                    **response.request_params,
                    "endpoint": response.endpoint,
                    "latency_ms": round(response.latency_ms, 2),
                },
                response_status=response.status_code,
                response_headers=self._safe_headers(response.headers),
                response_body=response.body,
                fetched_at=response.fetched_at,
                content_hash=self._content_hash(ingestion_run.id, response),
            )
            session.add(raw_response)
            raw_by_endpoint[response.endpoint] = raw_response

        session.flush()
        return raw_by_endpoint

    def upsert_external_profile(
        self,
        session: Session,
        *,
        data_source: DataSource,
        raw_response: RawExternalResponse,
        normalized_profile: NormalizedProfile,
    ) -> ProfileUpsertResult:
        profile = session.scalar(
            select(ExternalProfile).where(
                ExternalProfile.data_source_id == data_source.id,
                ExternalProfile.external_id == normalized_profile.external_id,
            )
        )

        if profile is None:
            profile = ExternalProfile(
                data_source_id=data_source.id,
                external_id=normalized_profile.external_id,
                username=normalized_profile.username,
                profile_url=normalized_profile.profile_url,
                display_name=normalized_profile.display_name,
                bio=normalized_profile.bio,
                location=normalized_profile.location,
                website_url=normalized_profile.website,
                avatar_url=normalized_profile.avatar_url,
                raw_response_id=raw_response.id,
                first_seen_at=normalized_profile.first_seen_at,
                last_seen_at=normalized_profile.last_seen_at,
                normalized_payload=normalized_profile.to_external_profile_payload(),
            )
            session.add(profile)
            session.flush()
            return ProfileUpsertResult(profile=profile, created=True, updated=False)

        profile.username = normalized_profile.username
        profile.profile_url = normalized_profile.profile_url
        profile.display_name = normalized_profile.display_name
        profile.bio = normalized_profile.bio
        profile.location = normalized_profile.location
        profile.website_url = normalized_profile.website
        profile.avatar_url = normalized_profile.avatar_url
        profile.raw_response_id = raw_response.id
        profile.last_seen_at = normalized_profile.last_seen_at
        profile.normalized_payload = normalized_profile.to_external_profile_payload()
        session.flush()
        return ProfileUpsertResult(profile=profile, created=False, updated=True)

    def replace_profile_attributes(
        self,
        session: Session,
        *,
        profile: ExternalProfile,
        attributes: list[NormalizedAttribute],
        raw_by_endpoint: dict[str, RawExternalResponse],
    ) -> int:
        session.execute(
            delete(ExternalProfileAttribute).where(
                ExternalProfileAttribute.external_profile_id == profile.id
            )
        )

        for attribute in attributes:
            session.add(
                ExternalProfileAttribute(
                    external_profile_id=profile.id,
                    attribute_type=attribute.attribute_type,
                    attribute_key=attribute.attribute_key,
                    attribute_value=attribute.attribute_value,
                    confidence=DEFAULT_ATTRIBUTE_CONFIDENCE,
                    source_raw_response_id=self._source_raw_response_id(
                        attribute, raw_by_endpoint
                    ),
                )
            )

        session.flush()
        return len(attributes)

    def _source_raw_response_id(
        self,
        attribute: NormalizedAttribute,
        raw_by_endpoint: dict[str, RawExternalResponse],
    ) -> uuid.UUID | None:
        if attribute.source_endpoint in raw_by_endpoint:
            return raw_by_endpoint[attribute.source_endpoint].id
        if attribute.source_endpoint is None:
            return None
        return self._first_endpoint(raw_by_endpoint, attribute.source_endpoint)

    def _first_endpoint(
        self, raw_by_endpoint: dict[str, RawExternalResponse], prefix: str
    ) -> uuid.UUID | None:
        for endpoint, raw_response in raw_by_endpoint.items():
            if endpoint.startswith(prefix):
                return raw_response.id
        return None

    def _content_hash(
        self, ingestion_run_id: uuid.UUID, response: RawProviderResponse
    ) -> str:
        payload = {
            "ingestion_run_id": str(ingestion_run_id),
            "endpoint": response.endpoint,
            "request_url": response.request_url,
            "body": response.body,
        }
        serialized = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), default=str
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def _safe_headers(self, headers: dict[str, str]) -> dict[str, str]:
        return {
            key: value
            for key, value in headers.items()
            if key.lower() not in {"authorization", "cookie", "set-cookie"}
        }
