"""Prompt builders for Gemini verification."""

from __future__ import annotations

import json

from app.llm.schemas import VerificationContext

PROMPT_VERSION = "gemini-verification-v1"


def build_gemini_verification_prompt(context: VerificationContext) -> str:
    """Build strict JSON-only prompt for REVIEW verification."""

    payload = {
        "task": "You are verifying whether two normalized developer profiles belong to the same person.",
        "constraints": [
            "Do not invent facts.",
            "Use only provided data.",
            "Return JSON only, no markdown.",
            "Decision must be MATCH or NO_MATCH.",
        ],
        "existing_confidence": context.existing_confidence,
        "resolver_decision": context.resolver_result.decision,
        "resolver_reason": context.resolver_result.reason,
        "signals": [
            signal.model_dump(mode="json") for signal in context.resolver_result.signals
        ],
        "profile_a": context.profile_a,
        "profile_b": context.profile_b,
        "output_schema": {
            "decision": "MATCH | NO_MATCH",
            "confidence": "integer 0..100",
            "reasoning": ["short bullet sentence", "short bullet sentence"],
        },
        "instruction": "Respond with one JSON object only.",
    }
    return json.dumps(payload, indent=2, ensure_ascii=True)
