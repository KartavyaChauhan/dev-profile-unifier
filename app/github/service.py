"""Application service for GitHub data ingestion."""

from __future__ import annotations

import uuid

from app.database.enums import TriggerType
from app.github.client import GitHubClient
from app.github.mapper import GitHubMapper
from app.github.repository import GitHubIngestionRepository
from app.github.schemas import GitHubIngestionResult
from app.ingestion.orchestrator import IngestionOrchestrator, SessionFactory
from app.ingestion.repository import IngestionRepository


class GitHubIngestionService:
    """Thin compatibility wrapper over the provider-neutral orchestrator."""

    def __init__(
        self,
        *,
        client: GitHubClient | None = None,
        mapper: GitHubMapper | None = None,
        repository: IngestionRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self.orchestrator = IngestionOrchestrator(
            client=client or GitHubClient(),
            mapper=mapper or GitHubMapper(),
            repository=repository or IngestionRepository(),
            session_factory=session_factory,
        )

    def ingest_username(
        self,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> GitHubIngestionResult:
        """Fetch and persist GitHub data for a username."""

        return self.orchestrator.ingest_username(
            username,
            request_id=request_id,
            trigger_type=trigger_type,
        )


__all__ = ["GitHubIngestionService", "GitHubIngestionRepository"]
