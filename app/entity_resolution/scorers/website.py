"""Personal website scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, normalize_url


class WebsiteScorer(ProfileScorer):
    signal_type = "website"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_site = normalize_url(left.website)
        right_site = normalize_url(right.website)
        if not left_site or not right_site:
            return SignalResult(
                self.signal_type, False, 0, "Website missing on one or both profiles"
            )
        if left_site == right_site:
            return SignalResult(
                self.signal_type,
                True,
                30,
                "Same personal website",
                {"website": left_site},
            )
        return SignalResult(
            self.signal_type,
            False,
            -15,
            "Different personal websites",
            {"left_website": left_site, "right_website": right_site},
        )
