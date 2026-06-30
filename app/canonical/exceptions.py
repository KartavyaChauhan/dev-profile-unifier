"""Canonical profile builder exceptions."""

from __future__ import annotations


class CanonicalBuilderError(Exception):
    """Base exception for canonical profile build/persist failures."""


class EmptyProfilesError(CanonicalBuilderError):
    """Raised when the builder receives no profiles."""


class CanonicalProfileNotFoundError(CanonicalBuilderError):
    """Raised when one or more requested external profiles are missing."""


class CanonicalLinkConflictError(CanonicalBuilderError):
    """Raised when profiles map to conflicting canonical people."""
