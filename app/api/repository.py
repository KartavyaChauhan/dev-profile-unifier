"""Read repositories for API handlers."""

from __future__ import annotations

from collections import defaultdict

from sqlalchemy import asc, desc
from sqlalchemy.orm import Query, Session

from app.database.models.audit_event import AuditEvent
from app.database.models.canonical_person import CanonicalPerson
from app.database.models.canonical_person_profile import CanonicalPersonProfile
from app.database.models.canonical_person_version import CanonicalPersonVersion
from app.database.models.data_source import DataSource
from app.database.models.entity_resolution_run import EntityResolutionRun
from app.database.models.external_profile import ExternalProfile
from app.database.models.ingestion_run import IngestionRun
from app.database.models.job_event import JobEvent
from app.database.models.llm_summary import LLMSummary


class ProfilesReadRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_profiles_query(
        self, *, provider: str | None, search: str | None, sort_by: str, sort_order: str
    ) -> Query:
        query = self._db.query(ExternalProfile).join(
            DataSource, ExternalProfile.data_source_id == DataSource.id
        )
        if provider:
            query = query.filter(DataSource.slug == provider)
        if search:
            like = f"%{search}%"
            query = query.filter(
                (ExternalProfile.username.ilike(like))
                | (ExternalProfile.display_name.ilike(like))
                | (ExternalProfile.external_id.ilike(like))
            )

        sort_columns = {
            "last_seen_at": ExternalProfile.last_seen_at,
            "created_at": ExternalProfile.created_at,
            "display_name": ExternalProfile.display_name,
            "username": ExternalProfile.username,
        }
        sort_column = sort_columns.get(sort_by, ExternalProfile.last_seen_at)
        return query.order_by(
            asc(sort_column) if sort_order == "asc" else desc(sort_column)
        )

    def get_provider_slug_map(self, *, source_ids: list) -> dict[str, str]:
        if not source_ids:
            return {}
        sources = self._db.query(DataSource).filter(DataSource.id.in_(source_ids)).all()
        return {str(source.id): source.slug for source in sources}

    def get_profile(self, profile_id: str) -> ExternalProfile | None:
        return (
            self._db.query(ExternalProfile)
            .filter(ExternalProfile.id == profile_id)
            .one_or_none()
        )

    def get_data_source(self, source_id) -> DataSource | None:
        return (
            self._db.query(DataSource).filter(DataSource.id == source_id).one_or_none()
        )

    def get_canonical(self, canonical_id: str) -> CanonicalPerson | None:
        return (
            self._db.query(CanonicalPerson)
            .filter(CanonicalPerson.id == canonical_id)
            .one_or_none()
        )

    def count_linked_profiles(self, canonical_person_id) -> int:
        return (
            self._db.query(CanonicalPersonProfile)
            .filter(CanonicalPersonProfile.canonical_person_id == canonical_person_id)
            .count()
        )

    def count_versions(self, canonical_person_id) -> int:
        return (
            self._db.query(CanonicalPersonVersion)
            .filter(CanonicalPersonVersion.canonical_person_id == canonical_person_id)
            .count()
        )

    def count_llm_summaries(self, canonical_person_id) -> int:
        return (
            self._db.query(LLMSummary)
            .filter(LLMSummary.canonical_person_id == canonical_person_id)
            .count()
        )

    def list_known_providers(self) -> list[DataSource]:
        return self._db.query(DataSource).order_by(asc(DataSource.name)).all()

    def get_job(self, job_id: str) -> JobEvent | None:
        return self._db.query(JobEvent).filter(JobEvent.id == job_id).one_or_none()


class AdminReadRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_ingestion_runs_query(self, *, status: str | None) -> Query:
        query = self._db.query(IngestionRun).order_by(desc(IngestionRun.created_at))
        if status:
            query = query.filter(IngestionRun.status == status)
        return query

    def list_entity_resolution_runs_query(self, *, status: str | None) -> Query:
        query = self._db.query(EntityResolutionRun).order_by(
            desc(EntityResolutionRun.created_at)
        )
        if status:
            query = query.filter(EntityResolutionRun.status == status)
        return query

    def list_llm_summaries_query(self, *, model_name: str | None) -> Query:
        query = self._db.query(LLMSummary).order_by(desc(LLMSummary.created_at))
        if model_name:
            query = query.filter(LLMSummary.model_name == model_name)
        return query

    def list_pipeline_runs_grouped(self) -> list[tuple[str, list[IngestionRun]]]:
        runs_by_request: dict[str, list[IngestionRun]] = defaultdict(list)
        runs = (
            self._db.query(IngestionRun)
            .filter(IngestionRun.request_id.isnot(None))
            .order_by(desc(IngestionRun.created_at))
            .all()
        )
        for run in runs:
            runs_by_request[str(run.request_id)].append(run)
        return sorted(
            runs_by_request.items(),
            key=lambda pair: pair[1][0].created_at,
            reverse=True,
        )

    def list_job_error_events(self) -> list[JobEvent]:
        return (
            self._db.query(JobEvent)
            .filter(JobEvent.error_message.isnot(None))
            .order_by(desc(JobEvent.created_at))
            .all()
        )

    def list_ingestion_error_runs(self) -> list[IngestionRun]:
        return (
            self._db.query(IngestionRun)
            .filter(IngestionRun.error_message.isnot(None))
            .order_by(desc(IngestionRun.created_at))
            .all()
        )

    def list_audit_error_events(self) -> list[AuditEvent]:
        return (
            self._db.query(AuditEvent)
            .filter(AuditEvent.event_type.ilike("%error%"))
            .order_by(desc(AuditEvent.created_at))
            .all()
        )
