"""Provider-agnostic entity resolution engine."""

from app.entity_resolution.resolver import EntityResolver
from app.entity_resolution.services import EntityResolutionService

__all__ = ["EntityResolver", "EntityResolutionService"]
