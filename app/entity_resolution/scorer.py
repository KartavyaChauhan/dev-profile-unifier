"""Compatibility exports for scorer interfaces."""

from app.entity_resolution.scorers import default_scorers
from app.entity_resolution.scorers.base import ProfileScorer

__all__ = ["ProfileScorer", "default_scorers"]
