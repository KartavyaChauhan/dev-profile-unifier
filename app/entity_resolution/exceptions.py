"""Entity resolution exception hierarchy."""

from __future__ import annotations


class EntityResolutionError(Exception):
    """Base class for entity resolution failures."""


class ProfileNotFoundError(EntityResolutionError):
    """Raised when a requested external profile does not exist."""


class ResolutionPersistenceError(EntityResolutionError):
    """Raised when resolution evidence cannot be persisted."""
