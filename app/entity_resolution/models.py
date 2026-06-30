"""Domain models for provider-agnostic entity resolution."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ResolutionDecisionValue(StrEnum):
    """Domain-level decision values before DB enum conversion."""

    MATCH = "match"
    REVIEW = "review"
    NO_MATCH = "no_match"


@dataclass(frozen=True)
class SignalResult:
    """Explainable output from one scorer or deterministic rule.

    ``score`` is a signed point contribution in the 0..100 confidence domain.
    Negative values represent evidence against a match.
    """

    type: str
    matched: bool
    score: float
    reason: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ResolutionResult:
    """Final result for a pairwise profile comparison."""

    left_profile_id: uuid.UUID
    right_profile_id: uuid.UUID
    confidence: float
    decision: ResolutionDecisionValue
    signals: list[SignalResult]
    reason: str
    deterministic: bool = False
    entity_resolution_run_id: uuid.UUID | None = None
    entity_resolution_candidate_id: uuid.UUID | None = None


@dataclass(frozen=True)
class ResolvableProfile:
    """Provider-neutral read model derived from external_profiles."""

    id: uuid.UUID
    source: str | None
    external_id: str
    username: str | None
    profile_url: str | None
    display_name: str | None
    bio: str | None
    location: str | None
    website: str | None
    company: str | None
    email: str | None
    github_username: str | None
    twitter_username: str | None
    linkedin_url: str | None
    github_url: str | None
    skills: set[str]
    languages: set[str]
    tags: set[str]
    repositories: set[str]
    metadata: dict[str, Any]
    attributes: dict[str, list[Any]]

    @property
    def tech_terms(self) -> set[str]:
        """All technology-like terms used by behavioral scorers."""

        return {
            *self.skills,
            *self.languages,
            *self.tags,
            *self.repositories,
        }
