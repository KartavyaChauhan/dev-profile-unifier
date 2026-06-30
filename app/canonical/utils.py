"""Utility helpers for canonical merge logic."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import Any
from urllib.parse import urlparse

PROVIDER_HOST_TOKENS = {
    "github.com",
    "stackoverflow.com",
    "stackexchange.com",
    "dev.to",
    "news.ycombinator.com",
}


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split()).strip()
    return cleaned or None


def canonical_key(value: str) -> str:
    cleaned = clean_text(value)
    return cleaned.lower() if cleaned else ""


def pick_most_frequent(
    values: Iterable[tuple[str, str]],
) -> tuple[str | None, int, list[str]]:
    """Pick the most frequent normalized value and preserve a display version."""

    count_by_key: Counter[str] = Counter()
    display_by_key: dict[str, str] = {}
    source_by_key: dict[str, set[str]] = {}

    for value, source in values:
        normalized = canonical_key(value)
        if not normalized:
            continue
        count_by_key[normalized] += 1
        display_by_key.setdefault(normalized, clean_text(value) or value)
        source_by_key.setdefault(normalized, set()).add(source)

    if not count_by_key:
        return None, 0, []

    winner, winner_count = min(
        count_by_key.items(),
        key=lambda item: (-item[1], -len(item[0]), item[0]),
    )
    return display_by_key[winner], winner_count, sorted(source_by_key[winner])


def informative_text_score(value: str) -> float:
    """Score text informativeness based on lexical richness and length."""

    cleaned = clean_text(value) or ""
    if not cleaned:
        return 0.0
    tokens = [token for token in cleaned.lower().split(" ") if token]
    unique_ratio = (len(set(tokens)) / len(tokens)) if tokens else 0.0
    return min(1.0, (len(cleaned) / 220.0)) * 0.7 + unique_ratio * 0.3


def url_domain(value: str | None) -> str | None:
    if not value:
        return None
    parsed = urlparse(value)
    host = parsed.netloc.lower()
    if not host:
        return None
    if host.startswith("www."):
        return host[4:]
    return host


def looks_like_personal_website(value: str | None) -> bool:
    domain = url_domain(value)
    if domain is None:
        return False
    if domain in PROVIDER_HOST_TOKENS:
        return False
    return not any(domain.endswith(f".{provider}") for provider in PROVIDER_HOST_TOKENS)


def union_frequency_sorted(
    values: Iterable[tuple[str, str]],
) -> tuple[list[str], dict[str, set[str]]]:
    """Return stable union sorted by descending frequency then alpha."""

    counter: Counter[str] = Counter()
    display_by_key: dict[str, str] = {}
    sources_by_key: dict[str, set[str]] = {}

    for value, source in values:
        normalized = canonical_key(value)
        if not normalized:
            continue
        counter[normalized] += 1
        display_by_key.setdefault(normalized, clean_text(value) or value)
        sources_by_key.setdefault(normalized, set()).add(source)

    ordered_keys = sorted(counter, key=lambda key: (-counter[key], key))
    return [display_by_key[key] for key in ordered_keys], sources_by_key


def clamp_confidence(value: float) -> float:
    return max(0.0, min(100.0, value))


def deep_merge_dicts_safe(
    dicts: Iterable[tuple[dict[str, Any], str]],
) -> tuple[dict[str, Any], dict[str, set[str]]]:
    """Merge dictionaries recursively without dropping keys from any source."""

    merged: dict[str, Any] = {}
    sources: dict[str, set[str]] = {}

    for payload, source in dicts:
        for key, value in payload.items():
            sources.setdefault(key, set()).add(source)
            if key not in merged:
                merged[key] = value
                continue

            merged[key], nested_sources = _merge_value(merged[key], value, source)
            for nested_key, nested_value in nested_sources.items():
                sources.setdefault(f"{key}.{nested_key}", set()).update(nested_value)

    return merged, sources


def _merge_value(
    existing: Any, incoming: Any, source: str
) -> tuple[Any, dict[str, set[str]]]:
    if isinstance(existing, dict) and isinstance(incoming, dict):
        merged, nested_sources = deep_merge_dicts_safe(
            [(existing, source), (incoming, source)]
        )
        return merged, nested_sources

    if isinstance(existing, list) and isinstance(incoming, list):
        return _merge_unique_list(existing, incoming), {}

    if existing in (None, "", [], {}):
        return incoming, {}

    return existing, {}


def _merge_unique_list(existing: list[Any], incoming: list[Any]) -> list[Any]:
    return existing + [item for item in incoming if item not in existing]
