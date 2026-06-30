"""Location scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, normalize_text


class LocationScorer(ProfileScorer):
    signal_type = "location"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_location = normalize_text(left.location)
        right_location = normalize_text(right.location)
        if not left_location or not right_location:
            return SignalResult(
                self.signal_type, False, 0, "Location missing on one or both profiles"
            )
        if left_location == right_location:
            return SignalResult(
                self.signal_type, True, 15, "Same location", {"location": left_location}
            )
        if self._country_token(left_location) and self._country_token(
            left_location
        ) != self._country_token(right_location):
            return SignalResult(
                self.signal_type,
                False,
                -20,
                "Different location/country tokens",
                {"left_location": left_location, "right_location": right_location},
            )
        return SignalResult(
            self.signal_type,
            False,
            -5,
            "Different locations",
            {"left_location": left_location, "right_location": right_location},
        )

    def _country_token(self, value: str) -> str | None:
        parts = [part.strip() for part in value.split(",") if part.strip()]
        return parts[-1] if len(parts) > 1 else None
