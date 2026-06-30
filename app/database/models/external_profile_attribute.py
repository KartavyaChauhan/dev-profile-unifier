"""Flexible facts extracted from source profiles."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Index, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExternalProfileAttribute(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "external_profile_attributes"
    __table_args__ = (
        Index(
            "ix_external_profile_attributes_type_key", "attribute_type", "attribute_key"
        ),
        Index(
            "ix_external_profile_attributes_value_gin",
            "attribute_value",
            postgresql_using="gin",
        ),
    )

    external_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("external_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attribute_type: Mapped[str] = mapped_column(String(100), nullable=False)
    attribute_key: Mapped[str] = mapped_column(String(100), nullable=False)
    attribute_value: Mapped[dict | list | str | int | float | bool | None] = (
        mapped_column(JSONB, nullable=True)
    )
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    source_raw_response_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("raw_external_responses.id", ondelete="SET NULL"),
        index=True,
    )

    external_profile = relationship("ExternalProfile", back_populates="attributes")
    source_raw_response = relationship("RawExternalResponse")
