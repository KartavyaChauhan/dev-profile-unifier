"""Domain models for canonical profile building."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from app.database.models import ExternalProfile


@dataclass(frozen=True)
class ProfileEnvelope:
    """Provider-neutral view of one normalized external profile."""

    profile_id: uuid.UUID
    provider: str
    username: str | None
    display_name: str | None
    bio: str | None
    location: str | None
    website_url: str | None
    avatar_url: str | None
    normalized_payload: dict[str, Any]
    attributes: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_external_profile(cls, profile: ExternalProfile) -> "ProfileEnvelope":
        attribute_values = []
        for attribute in profile.attributes:
            attribute_values.append(
                {
                    "attribute_type": attribute.attribute_type,
                    "attribute_key": attribute.attribute_key,
                    "attribute_value": attribute.attribute_value,
                }
            )

        provider = (
            profile.data_source.slug if profile.data_source is not None else "unknown"
        )
        return cls(
            profile_id=profile.id,
            provider=provider,
            username=profile.username,
            display_name=profile.display_name,
            bio=profile.bio,
            location=profile.location,
            website_url=profile.website_url,
            avatar_url=profile.avatar_url,
            normalized_payload=profile.normalized_payload or {},
            attributes=attribute_values,
        )


@dataclass(frozen=True)
class MergeResult:
    """Outcome returned by every merge strategy."""

    value: Any
    source: str | None
    confidence: float
    sources: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CanonicalProfileDraft:
    """Canonical profile aggregate built from already-matched external profiles."""

    profile_ids: list[uuid.UUID]
    merged_from: list[str]
    display_name: str | None
    username: str | None
    bio: str | None
    location: str | None
    website_url: str | None
    avatar_url: str | None
    company: str | None
    skills: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    repositories: list[dict[str, Any]] = field(default_factory=list)
    articles: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    field_results: dict[str, MergeResult] = field(default_factory=dict)
    overall_confidence: float = 0.0

    def provenance_payload(self) -> dict[str, Any]:
        """Return compatibility + structured provenance for every canonical field."""

        provenance: dict[str, Any] = {
            "fields": {},
            "merged_from": self.merged_from,
            "profile_ids": [str(profile_id) for profile_id in self.profile_ids],
        }

        for field_name, result in self.field_results.items():
            provenance["fields"][field_name] = {
                "source": result.source,
                "sources": result.sources,
                "confidence": round(result.confidence, 2),
            }
            if isinstance(result.value, list):
                provenance[f"{field_name}_sources"] = result.sources
            else:
                provenance[f"{field_name}_source"] = result.source

        return provenance

    def snapshot_payload(self) -> dict[str, Any]:
        """Return a full immutable snapshot for canonical_person_versions."""

        return {
            "canonical": {
                "display_name": self.display_name,
                "username": self.username,
                "bio": self.bio,
                "location": self.location,
                "website_url": self.website_url,
                "avatar_url": self.avatar_url,
                "company": self.company,
                "skills": self.skills,
                "languages": self.languages,
                "tags": self.tags,
                "repositories": self.repositories,
                "articles": self.articles,
                "metadata": self.metadata,
                "confidence": round(self.overall_confidence, 2),
            },
            "provenance": self.provenance_payload(),
        }


@dataclass(frozen=True)
class CanonicalBuildResult:
    """Service response returned after persistence."""

    canonical_person_id: str
    display_name: str | None
    confidence: int
    merged_from: list[str]
    version_number: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "canonical_person_id": self.canonical_person_id,
            "display_name": self.display_name,
            "confidence": self.confidence,
            "merged_from": self.merged_from,
            "version_number": self.version_number,
        }
