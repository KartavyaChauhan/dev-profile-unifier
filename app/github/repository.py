"""GitHub compatibility wrapper around provider-neutral persistence."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models import DataSource
from app.github.constants import GITHUB_PROVIDER
from app.ingestion.repository import IngestionRepository, ProfileUpsertResult


class GitHubIngestionRepository(IngestionRepository):
    """Backward-compatible repository facade for GitHub callers."""

    def get_or_create_data_source(self, session: Session) -> DataSource:  # type: ignore[override]
        return super().get_or_create_data_source(session, GITHUB_PROVIDER)


__all__ = ["GitHubIngestionRepository", "ProfileUpsertResult"]
