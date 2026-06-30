"""Company scorer."""

from __future__ import annotations

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import ProfileScorer, normalize_text


class CompanyScorer(ProfileScorer):
    signal_type = "company"

    def score(self, left: ResolvableProfile, right: ResolvableProfile) -> SignalResult:
        left_company = normalize_text(left.company)
        right_company = normalize_text(right.company)
        if not left_company or not right_company:
            return SignalResult(
                self.signal_type, False, 0, "Company missing on one or both profiles"
            )
        if left_company == right_company:
            return SignalResult(
                self.signal_type, True, 15, "Same company", {"company": left_company}
            )
        return SignalResult(
            self.signal_type,
            False,
            -5,
            "Different companies",
            {"left_company": left_company, "right_company": right_company},
        )
