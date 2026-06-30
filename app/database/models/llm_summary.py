"""Generated LLM summaries for canonical people."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class LLMSummary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "llm_summaries"
    __table_args__ = (
        Index("ix_llm_summaries_model_prompt", "model_name", "prompt_version"),
    )

    canonical_person_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("canonical_people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entity_resolution_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("entity_resolution_runs.id", ondelete="SET NULL"),
        index=True,
    )
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    model_provider: Mapped[str] = mapped_column(String(100), nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    prompt_version: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    input_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)

    canonical_person = relationship("CanonicalPerson", back_populates="llm_summaries")
    entity_resolution_run = relationship("EntityResolutionRun")
