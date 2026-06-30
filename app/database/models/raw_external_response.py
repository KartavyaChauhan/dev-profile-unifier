"""Immutable-ish raw API responses used for replayable processing."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class RawExternalResponse(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "raw_external_responses"
    __table_args__ = (
        Index(
            "ix_raw_external_responses_source_identifier",
            "data_source_id",
            "external_identifier",
        ),
        Index(
            "ix_raw_external_responses_response_body_gin",
            "response_body",
            postgresql_using="gin",
        ),
    )

    ingestion_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingestion_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    external_identifier: Mapped[str | None] = mapped_column(String(255), index=True)
    request_url: Mapped[str | None] = mapped_column(Text)
    request_params: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    response_status: Mapped[int | None] = mapped_column(Integer)
    response_headers: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    response_body: Mapped[dict | list] = mapped_column(JSONB, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    content_hash: Mapped[str | None] = mapped_column(
        String(128), unique=True, index=True
    )

    ingestion_run = relationship("IngestionRun", back_populates="raw_responses")
    data_source = relationship("DataSource", back_populates="raw_responses")
    external_profiles = relationship("ExternalProfile", back_populates="raw_response")
