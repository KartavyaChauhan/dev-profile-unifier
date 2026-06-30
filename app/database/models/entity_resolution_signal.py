"""Signal-level resolver evidence for fully explainable decisions."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class EntityResolutionSignal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "entity_resolution_signals"
    __table_args__ = (
        CheckConstraint(
            "signal_score >= 0 AND signal_score <= 1",
            name="signal_score_between_0_and_1",
        ),
        Index(
            "ix_entity_resolution_signals_candidate_type", "candidate_id", "signal_type"
        ),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("entity_resolution_candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    signal_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # JSONB keeps evidence durable even when the shape varies by signal type.
    signal_value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(
        JSONB, nullable=True
    )
    signal_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), nullable=False, index=True
    )
    weight: Mapped[Decimal | None] = mapped_column(Numeric(7, 4))
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    signal_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )

    candidate = relationship("EntityResolutionCandidate", back_populates="signals")
