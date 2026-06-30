"""Schemas for Gemini verification flow."""

from __future__ import annotations

import uuid
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.entity_resolution.models import ResolutionDecisionValue, ResolutionResult


class GeminiDecision(StrEnum):
    MATCH = "MATCH"
    NO_MATCH = "NO_MATCH"


class GeminiVerificationPayload(BaseModel):
    """Strict JSON contract expected from Gemini."""

    model_config = ConfigDict(extra="forbid")

    decision: GeminiDecision
    confidence: int = Field(ge=0, le=100)
    reasoning: list[str] = Field(default_factory=list, min_length=1)


class GeminiUsage(BaseModel):
    """Usage metadata returned by Gemini when available."""

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class GeminiClientResult(BaseModel):
    """Validated LLM response plus request metadata."""

    payload: GeminiVerificationPayload
    raw_response: dict[str, Any]
    latency_ms: float = Field(ge=0)
    usage: GeminiUsage = Field(default_factory=GeminiUsage)
    provider: str
    model: str


class VerificationResult(BaseModel):
    """Service output for REVIEW verification decisions."""

    input_decision: ResolutionDecisionValue
    input_confidence: float
    performed: bool
    final_decision: ResolutionDecisionValue
    final_confidence: float
    reasoning: list[str] = Field(default_factory=list)
    model_provider: str | None = None
    model_name: str | None = None
    latency_ms: float | None = None
    persisted: bool = False
    llm_summary_id: str | None = None
    skipped_reason: str | None = None


class ResolverSignalSnapshot(BaseModel):
    type: str
    matched: bool
    score: float
    reason: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ResolverResultSnapshot(BaseModel):
    left_profile_id: str
    right_profile_id: str
    confidence: float
    decision: str
    signals: list[ResolverSignalSnapshot]
    reason: str
    deterministic: bool
    entity_resolution_run_id: str | None = None
    entity_resolution_candidate_id: str | None = None

    @classmethod
    def from_resolution_result(
        cls, result: ResolutionResult
    ) -> "ResolverResultSnapshot":
        return cls(
            left_profile_id=str(result.left_profile_id),
            right_profile_id=str(result.right_profile_id),
            confidence=result.confidence,
            decision=result.decision.value,
            signals=[
                ResolverSignalSnapshot(
                    type=signal.type,
                    matched=signal.matched,
                    score=signal.score,
                    reason=signal.reason,
                    metadata=signal.metadata,
                )
                for signal in result.signals
            ],
            reason=result.reason,
            deterministic=result.deterministic,
            entity_resolution_run_id=str(result.entity_resolution_run_id)
            if result.entity_resolution_run_id
            else None,
            entity_resolution_candidate_id=(
                str(result.entity_resolution_candidate_id)
                if result.entity_resolution_candidate_id
                else None
            ),
        )


class VerificationContext(BaseModel):
    """Context passed to prompts and persistence."""

    resolver_result: ResolverResultSnapshot
    profile_a: dict[str, Any]
    profile_b: dict[str, Any]
    existing_confidence: float


class SummaryPersistRequest(BaseModel):
    """Repository payload for llm_summaries inserts."""

    canonical_person_id: uuid.UUID
    entity_resolution_run_id: uuid.UUID | None = None
    summary_text: str
    model_provider: str
    model_name: str
    prompt_version: str
    input_snapshot: dict[str, Any]
