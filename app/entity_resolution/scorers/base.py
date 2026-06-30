"""Scorer interface and helpers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from difflib import SequenceMatcher

from app.entity_resolution.models import ResolvableProfile, SignalResult


class ProfileScorer(ABC):
    """Independent pairwise scorer."""

    signal_type: str

    @abstractmethod
    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        """Return one explainable signal without mutating inputs."""


def normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.lower().strip().split())
    return cleaned or None


def normalize_url(value: str | None) -> str | None:
    cleaned = normalize_text(value)
    if not cleaned:
        return None
    return cleaned.removesuffix("/")


def similarity(left: str | None, right: str | None) -> float:
    if not left or not right:
        return 0.0
    normalized_left = normalize_text(left)
    normalized_right = normalize_text(right)
    if not normalized_left or not normalized_right:
        return 0.0
    return SequenceMatcher(None, normalized_left, normalized_right).ratio()
