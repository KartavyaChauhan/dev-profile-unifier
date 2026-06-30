"""Core provider-agnostic entity resolver."""

from __future__ import annotations

import logging

from app.entity_resolution.confidence import ConfidenceEngine
from app.entity_resolution.models import (
    ResolvableProfile,
    ResolutionDecisionValue,
    ResolutionResult,
    SignalResult,
)
from app.entity_resolution.scorers import default_scorers
from app.entity_resolution.scorers.base import ProfileScorer
from app.entity_resolution.signals import DeterministicRule, default_deterministic_rules

logger = logging.getLogger(__name__)


class EntityResolver:
    """Runs deterministic rules, scorers, and confidence aggregation."""

    def __init__(
        self,
        *,
        scorers: list[ProfileScorer] | None = None,
        deterministic_rules: list[DeterministicRule] | None = None,
        confidence_engine: ConfidenceEngine | None = None,
    ) -> None:
        self.scorers = scorers or default_scorers()
        self.deterministic_rules = deterministic_rules or default_deterministic_rules()
        self.confidence_engine = confidence_engine or ConfidenceEngine()

    def resolve_pair(
        self, left: ResolvableProfile, right: ResolvableProfile
    ) -> ResolutionResult:
        """Resolve whether two external profiles represent the same person."""

        deterministic_signal = self._run_deterministic_rules(left, right)
        if deterministic_signal:
            return ResolutionResult(
                left_profile_id=left.id,
                right_profile_id=right.id,
                confidence=100.0,
                decision=ResolutionDecisionValue.MATCH,
                signals=[deterministic_signal],
                reason=deterministic_signal.reason,
                deterministic=True,
            )

        signals = [scorer.score(left, right) for scorer in self.scorers]
        confidence = self.confidence_engine.score(signals)
        decision = self.confidence_engine.decide(confidence)
        reason = self._build_reason(decision, confidence, signals)
        logger.info(
            "entity_resolution_pair_scored",
            extra={
                "left_profile_id": str(left.id),
                "right_profile_id": str(right.id),
                "confidence": confidence,
                "decision": decision.value,
            },
        )
        return ResolutionResult(
            left_profile_id=left.id,
            right_profile_id=right.id,
            confidence=confidence,
            decision=decision,
            signals=signals,
            reason=reason,
        )

    def _run_deterministic_rules(
        self,
        left: ResolvableProfile,
        right: ResolvableProfile,
    ) -> SignalResult | None:
        for rule in self.deterministic_rules:
            signal = rule.evaluate(left, right)
            if signal:
                return signal
        return None

    def _build_reason(
        self,
        decision: ResolutionDecisionValue,
        confidence: float,
        signals: list[SignalResult],
    ) -> str:
        positive = [signal for signal in signals if signal.score > 0]
        negative = [signal for signal in signals if signal.score < 0]
        top_positive = sorted(positive, key=lambda signal: signal.score, reverse=True)[
            :3
        ]
        top_negative = sorted(negative, key=lambda signal: signal.score)[:2]
        parts = [f"Decision {decision.value} with confidence {confidence:.1f}."]
        if top_positive:
            parts.append(
                "Positive evidence: "
                + "; ".join(signal.reason for signal in top_positive)
                + "."
            )
        if top_negative:
            parts.append(
                "Negative evidence: "
                + "; ".join(signal.reason for signal in top_negative)
                + "."
            )
        return " ".join(parts)
