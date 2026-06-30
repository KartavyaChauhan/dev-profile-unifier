"""Data contracts for production orchestration pipeline."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PipelineErrorInfo(BaseModel):
    """Structured error payload for pipeline stage and provider failures."""

    provider: str | None = None
    stage: str | None = None
    type: Literal["temporary", "permanent"]
    retryable: bool
    reason: str


class PipelineResult(BaseModel):
    """Unified response from the end-to-end identity pipeline."""

    request_id: str
    duration_ms: float = Field(ge=0)
    providers_attempted: list[str] = Field(default_factory=list)
    providers_succeeded: list[str] = Field(default_factory=list)
    providers_failed: list[str] = Field(default_factory=list)
    entity_resolution_run_id: str | None = None
    canonical_person_id: str | None = None
    gemini_invoked: bool = False
    final_confidence: float = 0.0
    final_decision: str = "no_match"
    summary_generated: bool = False
    errors: list[PipelineErrorInfo] = Field(default_factory=list)
