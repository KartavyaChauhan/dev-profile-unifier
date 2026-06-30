"""Provider-neutral ingestion DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RawProviderResponse(BaseModel):
    """Complete HTTP response envelope persisted as immutable raw lineage."""

    endpoint: str
    request_url: str
    request_params: dict[str, Any] = Field(default_factory=dict)
    status_code: int
    headers: dict[str, str] = Field(default_factory=dict)
    body: dict[str, Any] | list[Any]
    latency_ms: float
    fetched_at: datetime


class NormalizedRepository(BaseModel):
    """Provider-neutral repository/project representation."""

    external_id: str | None = None
    name: str
    full_name: str | None = None
    url: str | None = None
    description: str | None = None
    primary_language: str | None = None
    languages: dict[str, int] = Field(default_factory=dict)
    topics: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class NormalizedAttribute(BaseModel):
    """Flexible normalized fact ready for external_profile_attributes."""

    attribute_type: str
    attribute_key: str
    attribute_value: dict[str, Any] | list[Any] | str | int | float | bool | None
    source_endpoint: str | None = None


class NormalizedProfile(BaseModel):
    """Provider-neutral profile used by persistence and future entity resolution."""

    source: str
    external_id: str
    username: str
    profile_url: str | None = None
    display_name: str | None = None
    bio: str | None = None
    location: str | None = None
    company: str | None = None
    website: str | None = None
    email: str | None = None
    avatar_url: str | None = None
    skills: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    repositories: list[NormalizedRepository] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    attributes: list[NormalizedAttribute] = Field(default_factory=list)
    first_seen_at: datetime
    last_seen_at: datetime
    primary_raw_endpoint: str = "user_profile"

    def to_external_profile_payload(self) -> dict[str, Any]:
        """Return the JSON payload stored on external_profiles."""

        return {
            "source": self.source,
            "company": self.company,
            "email": self.email,
            "skills": self.skills,
            "languages": self.languages,
            "repositories": [
                repository.model_dump(mode="json") for repository in self.repositories
            ],
            "tags": self.tags,
            "metadata": self.metadata,
        }


class IngestionResult(BaseModel):
    """Provider-neutral service result returned without exposing ORM models."""

    provider: str
    ingestion_run_id: str
    external_profile_id: str | None = None
    username: str
    status: str
    raw_responses_created: int = 0
    attributes_created: int = 0
    profile_created: bool = False
    profile_updated: bool = False
    duration_ms: float
    error_message: str | None = None
    error_class: str | None = None
    error_status_code: int | None = None
    failure_type: str | None = None
    retryable: bool | None = None
