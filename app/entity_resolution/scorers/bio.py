"""Bio similarity scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, similarity


class BioScorer(ProfileScorer):
    signal_type = "bio"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        if not left.bio or not right.bio:
            return SignalResult(
                self.signal_type, False, 0, "Bio missing on one or both profiles"
            )
        ratio = similarity(left.bio, right.bio)
        if ratio >= 0.75:
            return SignalResult(
                self.signal_type, True, 10, "Very similar bios", {"similarity": ratio}
            )
        if ratio <= 0.2:
            return SignalResult(
                self.signal_type,
                False,
                -10,
                "Completely different bios",
                {"similarity": ratio},
            )
        return SignalResult(
            self.signal_type,
            False,
            0,
            "Bio similarity inconclusive",
            {"similarity": ratio},
        )
