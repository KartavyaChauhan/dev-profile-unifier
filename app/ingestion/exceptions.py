"""Provider-neutral ingestion exceptions."""

from __future__ import annotations


class IngestionError(Exception):
    """Base class for ingestion orchestration failures."""
