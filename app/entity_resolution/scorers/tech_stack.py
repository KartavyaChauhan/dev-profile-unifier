"""Behavioral technology overlap scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer


class TechStackScorer(ProfileScorer):
    signal_type = "tech_stack"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_terms = left.tech_terms
        right_terms = right.tech_terms
        if not left_terms or not right_terms:
            return SignalResult(
                self.signal_type,
                False,
                0,
                "Technology data missing on one or both profiles",
            )
        overlap = left_terms.intersection(right_terms)
        union = left_terms.union(right_terms)
        overlap_ratio = len(overlap) / len(union) if union else 0
        if overlap:
            score = 10 if overlap_ratio >= 0.2 else 5
            return SignalResult(
                self.signal_type,
                True,
                score,
                "Technology/tag overlap",
                {"overlap": sorted(overlap), "overlap_ratio": overlap_ratio},
            )
        return SignalResult(
            self.signal_type,
            False,
            -5,
            "No technology/tag overlap",
            {"left_terms": sorted(left_terms), "right_terms": sorted(right_terms)},
        )
