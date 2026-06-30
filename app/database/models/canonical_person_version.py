"""Historical snapshots of derived canonical person state."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class CanonicalPersonVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "canonical_person_versions"
    __table_args__ = (
        UniqueConstraint(
            "canonical_person_id",
            "version_number",
            name="uq_canonical_person_versions_person_version",
        ),
        Index(
            "ix_canonical_person_versions_snapshot_gin",
            "snapshot",
            postgresql_using="gin",
        ),
    )

    canonical_person_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("canonical_people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_by_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("entity_resolution_runs.id", ondelete="SET NULL"),
        index=True,
    )

    canonical_person = relationship("CanonicalPerson", back_populates="versions")
    created_by_run = relationship("EntityResolutionRun")
