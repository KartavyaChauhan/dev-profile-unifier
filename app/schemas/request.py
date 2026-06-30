"""Request schemas for profile unifier APIs."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ResolveProfileRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
