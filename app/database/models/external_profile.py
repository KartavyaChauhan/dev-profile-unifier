"""Normalized account-level profile from a single external source."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExternalProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "external_profiles"
    __table_args__ = (
        UniqueConstraint(
            "data_source_id",
            "external_id",
            name="uq_external_profiles_source_external_id",
        ),
        Index("ix_external_profiles_source_username", "data_source_id", "username"),
        Index(
            "ix_external_profiles_identity_fields",
            "username",
            "display_name",
            "website_url",
        ),
    )

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), index=True)
    profile_url: Mapped[str | None] = mapped_column(String(1000), index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), index=True)
    bio: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(255), index=True)
    website_url: Mapped[str | None] = mapped_column(String(1000), index=True)
    avatar_url: Mapped[str | None] = mapped_column(String(1000))
    raw_response_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("raw_external_responses.id", ondelete="SET NULL"),
        index=True,
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    normalized_payload: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )

    data_source = relationship("DataSource", back_populates="external_profiles")
    raw_response = relationship(
        "RawExternalResponse", back_populates="external_profiles"
    )
    attributes = relationship(
        "ExternalProfileAttribute",
        back_populates="external_profile",
        cascade="all, delete-orphan",
    )
    canonical_link = relationship(
        "CanonicalPersonProfile", back_populates="external_profile", uselist=False
    )
