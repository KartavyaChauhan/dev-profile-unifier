"""Unified person identity derived from one or more external profiles."""

from __future__ import annotations

from sqlalchemy import Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.enums import CanonicalPersonStatus


class CanonicalPerson(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "canonical_people"

    canonical_display_name: Mapped[str | None] = mapped_column(String(255), index=True)
    canonical_username: Mapped[str | None] = mapped_column(String(255), index=True)
    canonical_bio: Mapped[str | None] = mapped_column(Text)
    canonical_location: Mapped[str | None] = mapped_column(String(255), index=True)
    canonical_website_url: Mapped[str | None] = mapped_column(String(1000), index=True)
    primary_avatar_url: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[CanonicalPersonStatus] = mapped_column(
        Enum(CanonicalPersonStatus, name="canonical_person_status"),
        nullable=False,
        default=CanonicalPersonStatus.ACTIVE,
        index=True,
    )

    profiles = relationship(
        "CanonicalPersonProfile",
        back_populates="canonical_person",
        cascade="all, delete-orphan",
    )
    versions = relationship(
        "CanonicalPersonVersion",
        back_populates="canonical_person",
        cascade="all, delete-orphan",
    )
    llm_summaries = relationship(
        "LLMSummary", back_populates="canonical_person", cascade="all, delete-orphan"
    )
