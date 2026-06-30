"""Provider-neutral ingestion architecture."""

from app.ingestion.orchestrator import IngestionOrchestrator
from app.ingestion.schemas import (
    IngestionResult,
    NormalizedAttribute,
    NormalizedProfile,
    RawProviderResponse,
)

__all__ = [
    "IngestionOrchestrator",
    "IngestionResult",
    "NormalizedAttribute",
    "NormalizedProfile",
    "RawProviderResponse",
]
