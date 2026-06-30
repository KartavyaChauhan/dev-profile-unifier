"""Application service for Hacker News data ingestion."""

from __future__ import annotations

import uuid

from app.database.enums import TriggerType
from app.hackernews.client import HackerNewsClient
from app.hackernews.mapper import HackerNewsMapper
from app.hackernews.schemas import HackerNewsIngestionResult
from app.ingestion.orchestrator import IngestionOrchestrator, SessionFactory
from app.ingestion.repository import IngestionRepository


class HackerNewsIngestionService:
    """Thin provider wrapper over the generic IngestionOrchestrator."""

    def __init__(
        self,
        *,
        client: HackerNewsClient | None = None,
        mapper: HackerNewsMapper | None = None,
        repository: IngestionRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self.orchestrator = IngestionOrchestrator(
            client=client or HackerNewsClient(),
            mapper=mapper or HackerNewsMapper(),
            repository=repository or IngestionRepository(),
            session_factory=session_factory,
        )

    def ingest_username(
        self,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> HackerNewsIngestionResult:
        """Fetch and persist Hacker News data for a username."""

        return self.orchestrator.ingest_username(
            username,
            request_id=request_id,
            trigger_type=trigger_type,
        )


__all__ = ["HackerNewsIngestionService"]
