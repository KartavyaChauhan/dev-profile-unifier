"""A versioned execution of the entity resolver."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.enums import ResolutionRunStatus


class EntityResolutionRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "entity_resolution_runs"

    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingestion_runs.id", ondelete="SET NULL"),
        index=True,
    )
    resolver_version: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    status: Mapped[ResolutionRunStatus] = mapped_column(
        Enum(ResolutionRunStatus, name="resolution_run_status"),
        nullable=False,
        default=ResolutionRunStatus.PENDING,
        index=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    parameters: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    notes: Mapped[str | None] = mapped_column(String(2000))

    ingestion_run = relationship(
        "IngestionRun", back_populates="entity_resolution_runs"
    )
    candidates = relationship(
        "EntityResolutionCandidate",
        back_populates="entity_resolution_run",
        cascade="all, delete-orphan",
    )
