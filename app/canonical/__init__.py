"""Canonical profile builder package."""

from app.canonical.builder import CanonicalProfileBuilder
from app.canonical.exceptions import (
    CanonicalBuilderError,
    CanonicalLinkConflictError,
    CanonicalProfileNotFoundError,
    EmptyProfilesError,
)
from app.canonical.models import (
    CanonicalBuildResult,
    CanonicalProfileDraft,
    MergeResult,
    ProfileEnvelope,
)
from app.canonical.repository import CanonicalProfileRepository
from app.canonical.services import CanonicalProfileService
from app.canonical.strategies import MergeStrategy, default_strategies

__all__ = [
    "CanonicalBuildResult",
    "CanonicalBuilderError",
    "CanonicalLinkConflictError",
    "CanonicalProfileBuilder",
    "CanonicalProfileDraft",
    "CanonicalProfileNotFoundError",
    "CanonicalProfileRepository",
    "CanonicalProfileService",
    "EmptyProfilesError",
    "MergeResult",
    "MergeStrategy",
    "ProfileEnvelope",
    "default_strategies",
]
