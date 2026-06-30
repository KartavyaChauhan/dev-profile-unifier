"""Utility helpers for LLM verification."""

from __future__ import annotations

import json
from typing import Any


def clamp_confidence(value: float) -> float:
    return max(0.0, min(100.0, value))


def extract_json_object(value: str) -> dict[str, Any]:
    """Extract a JSON object from plain text or fenced markdown output."""

    text = value.strip()
    if text.startswith("```"):
        text = _strip_fence(text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("Response does not contain a valid JSON object.")
    parsed = json.loads(text[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object response.")
    return parsed


def compact_profile_snapshot(profile: dict[str, Any]) -> dict[str, Any]:
    """Trim profile data to the fields useful for LLM comparison prompts."""

    keys = [
        "id",
        "provider",
        "external_id",
        "username",
        "display_name",
        "bio",
        "location",
        "website_url",
        "profile_url",
        "company",
        "skills",
        "languages",
        "tags",
        "repositories",
    ]
    return {key: profile.get(key) for key in keys}


def _strip_fence(value: str) -> str:
    lines = value.splitlines()
    if not lines:
        return value
    if lines[0].strip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()
