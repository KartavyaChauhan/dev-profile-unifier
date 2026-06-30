"""Application service for Dev.to data ingestion."""

from __future__ import annotations

import uuid

from app.database.enums import TriggerType
from app.devto.client import DevToClient
from app.devto.mapper import DevToMapper
from app.devto.schemas import DevToIngestionResult
from app.ingestion.orchestrator import IngestionOrchestrator, SessionFactory
from app.ingestion.repository import IngestionRepository


class DevToIngestionService:
    """Thin provider wrapper over the generic IngestionOrchestrator."""

    def __init__(
        self,
        *,
        client: DevToClient | None = None,
        mapper: DevToMapper | None = None,
        repository: IngestionRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self.orchestrator = IngestionOrchestrator(
            client=client or DevToClient(),
            mapper=mapper or DevToMapper(),
            repository=repository or IngestionRepository(),
            session_factory=session_factory,
        )

    def ingest_username(
        self,
        username: str,
        *,
        request_id: uuid.UUID | None = None,
        trigger_type: TriggerType = TriggerType.API_REQUEST,
    ) -> DevToIngestionResult:
        """Fetch and persist Dev.to data for a username."""

        return self.orchestrator.ingest_username(
            username,
            request_id=request_id,
            trigger_type=trigger_type,
        )


__all__ = ["DevToIngestionService"]
