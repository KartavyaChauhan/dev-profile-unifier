"""Confidence aggregation for entity resolution signals."""

from __future__ import annotations

from app.entity_resolution.models import ResolutionDecisionValue, SignalResult

MATCH_THRESHOLD = 90.0
REVIEW_THRESHOLD = 70.0
MIN_CONFIDENCE = 0.0
MAX_CONFIDENCE = 100.0


class ConfidenceEngine:
    """Aggregates signed signal scores into a bounded confidence decision."""

    def score(self, signals: list[SignalResult]) -> float:
        raw_score = sum(signal.score for signal in signals)
        return max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, raw_score))

    def decide(self, confidence: float) -> ResolutionDecisionValue:
        if confidence >= MATCH_THRESHOLD:
            return ResolutionDecisionValue.MATCH
        if confidence >= REVIEW_THRESHOLD:
            return ResolutionDecisionValue.REVIEW
        return ResolutionDecisionValue.NO_MATCH
