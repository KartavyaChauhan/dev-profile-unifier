"""Display name scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, normalize_text, similarity


class DisplayNameScorer(ProfileScorer):
    signal_type = "display_name"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_name = normalize_text(left.display_name)
        right_name = normalize_text(right.display_name)
        if not left_name or not right_name:
            return SignalResult(
                self.signal_type,
                False,
                0,
                "Display name missing on one or both profiles",
            )
        if left_name == right_name:
            return SignalResult(
                self.signal_type,
                True,
                15,
                "Exact display name match",
                {"display_name": left_name},
            )
        ratio = similarity(left_name, right_name)
        if ratio >= 0.85:
            return SignalResult(
                self.signal_type,
                True,
                8,
                "Very similar display names",
                {
                    "left_display_name": left_name,
                    "right_display_name": right_name,
                    "similarity": ratio,
                },
            )
        return SignalResult(
            self.signal_type,
            False,
            -5,
            "Different display names",
            {
                "left_display_name": left_name,
                "right_display_name": right_name,
                "similarity": ratio,
            },
        )
