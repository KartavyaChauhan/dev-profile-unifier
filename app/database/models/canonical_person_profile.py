"""Link table between canonical people and external profiles."""

from __future__ import annotations

import uuid

from sqlalchemy import Enum, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.enums import LinkActorType, LinkStatus


class CanonicalPersonProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "canonical_person_profiles"
    __table_args__ = (
        UniqueConstraint(
            "external_profile_id",
            name="uq_canonical_person_profiles_external_profile_id",
        ),
        Index(
            "ix_canonical_person_profiles_person_status",
            "canonical_person_id",
            "link_status",
        ),
    )

    canonical_person_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("canonical_people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("external_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    link_status: Mapped[LinkStatus] = mapped_column(
        Enum(LinkStatus, name="link_status"),
        nullable=False,
        default=LinkStatus.ACTIVE,
        index=True,
    )
    linked_by: Mapped[LinkActorType] = mapped_column(
        Enum(LinkActorType, name="link_actor_type"),
        nullable=False,
        default=LinkActorType.SYSTEM,
    )
    entity_resolution_decision_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("entity_resolution_candidates.id", ondelete="SET NULL"),
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(String(1000))

    canonical_person = relationship("CanonicalPerson", back_populates="profiles")
    external_profile = relationship("ExternalProfile", back_populates="canonical_link")
    entity_resolution_decision = relationship(
        "EntityResolutionCandidate", foreign_keys=[entity_resolution_decision_id]
    )
