"""Persisted resolver comparison and final decision."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, Numeric, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.enums import CandidateType, ResolutionDecision


class EntityResolutionCandidate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "entity_resolution_candidates"
    __table_args__ = (
        CheckConstraint(
            "overall_score >= 0 AND overall_score <= 1",
            name="overall_score_between_0_and_1",
        ),
        Index(
            "ix_entity_resolution_candidates_profiles",
            "left_external_profile_id",
            "right_external_profile_id",
        ),
        Index(
            "ix_entity_resolution_candidates_person_decision",
            "canonical_person_id",
            "decision",
        ),
    )

    entity_resolution_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("entity_resolution_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    candidate_type: Mapped[CandidateType] = mapped_column(
        Enum(CandidateType, name="candidate_type"),
        nullable=False,
    )
    left_external_profile_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("external_profiles.id", ondelete="SET NULL"),
        index=True,
    )
    right_external_profile_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("external_profiles.id", ondelete="SET NULL"),
        index=True,
    )
    canonical_person_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("canonical_people.id", ondelete="SET NULL"),
        index=True,
    )
    overall_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), nullable=False, index=True
    )
    decision: Mapped[ResolutionDecision] = mapped_column(
        Enum(ResolutionDecision, name="resolution_decision"),
        nullable=False,
        index=True,
    )
    # Human-readable summary stored with the decision so explanations do not
    # depend on rerunning the resolver or recreating feature extraction.
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    decision_metadata: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )

    entity_resolution_run = relationship(
        "EntityResolutionRun", back_populates="candidates"
    )
    left_external_profile = relationship(
        "ExternalProfile", foreign_keys=[left_external_profile_id]
    )
    right_external_profile = relationship(
        "ExternalProfile", foreign_keys=[right_external_profile_id]
    )
    canonical_person = relationship("CanonicalPerson")
    signals = relationship(
        "EntityResolutionSignal",
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="EntityResolutionSignal.created_at",
    )
