"""GitHub URL scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, normalize_url


class GitHubLinkScorer(ProfileScorer):
    signal_type = "github_link"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_url = normalize_url(left.github_url)
        right_url = normalize_url(right.github_url)
        if not left_url or not right_url:
            return SignalResult(
                self.signal_type, False, 0, "GitHub URL missing on one or both profiles"
            )
        if left_url == right_url:
            return SignalResult(
                self.signal_type, True, 50, "Same GitHub URL", {"github_url": left_url}
            )
        return SignalResult(
            self.signal_type,
            False,
            -25,
            "Different GitHub URLs",
            {"left_github_url": left_url, "right_github_url": right_url},
        )
