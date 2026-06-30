"""Application service for Stack Overflow data ingestion."""

from __future__ import annotations

import uuid

from app.database.enums import TriggerType
from app.ingestion.orchestrator import IngestionOrchestrator, SessionFactory
from app.ingestion.repository import IngestionRepository
from app.stackoverflow.client import StackOverflowClient
from app.stackoverflow.mapper import StackOverflowMapper
from app.stackoverflow.schemas import StackOverflowIngestionResult


class StackOverflowIngestionService:
    """Thin provider wrapper over the generic IngestionOrchestrator."""

    def __init__(
        self,
        *,
        client: StackOverflowClient | None = None,
        mapper: StackOverflowMapper | None = None,
        repository: IngestionRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self.orchestrator = IngestionOrchestrator(
            client=client or StackOverflowClient(),
            mapper=mapper or StackOverflowMapper(),
            repository=repository or IngestionRepository(),
            session_factory=session_factory,
        )

    def ingest_username(
        self,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> StackOverflowIngestionResult:
        """Fetch and persist Stack Overflow data for a user ID or display name."""

        return self.orchestrator.ingest_username(
            username,
            request_id=request_id,
            trigger_type=trigger_type,
        )


__all__ = ["StackOverflowIngestionService"]
