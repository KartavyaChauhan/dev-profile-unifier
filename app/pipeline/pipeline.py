"""Public pipeline entrypoint."""

from __future__ import annotations

from app.pipeline.orchestrator import IdentityPipelineOrchestrator
from app.pipeline.schemas import PipelineResult


class IdentityPipeline:
    """Simple facade exposing resolve(identifier) for callers."""

    def __init__(
        self, *, orchestrator: IdentityPipelineOrchestrator | None = None
    ) -> None:
        self.orchestrator = orchestrator or IdentityPipelineOrchestrator()

    def resolve(self, identifier: str) -> PipelineResult:
        return self.orchestrator.resolve(identifier)
