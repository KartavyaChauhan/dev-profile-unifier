"""Username scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, normalize_text


class UsernameScorer(ProfileScorer):
    signal_type = "username"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_username = normalize_text(left.username)
        right_username = normalize_text(right.username)
        if not left_username or not right_username:
            return SignalResult(
                self.signal_type, False, 0, "Username missing on one or both profiles"
            )
        if left_username == right_username:
            return SignalResult(
                self.signal_type,
                True,
                40,
                "Exact username match",
                {"username": left_username},
            )
        return SignalResult(
            self.signal_type,
            False,
            -20,
            "Different usernames",
            {"left_username": left_username, "right_username": right_username},
        )
