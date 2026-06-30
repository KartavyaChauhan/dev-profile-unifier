"""Deterministic match rules that run before weighted scoring."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.entity_resolution.models import ResolvableProfile, SignalResult
from app.entity_resolution.scorers.base import normalize_text, normalize_url


class DeterministicRule(ABC):
    """Rule that can prove two profiles are a match without weighted scoring."""

    @abstractmethod
    def evaluate(
        self, left: ResolvableProfile, right: ResolvableProfile
    ) -> SignalResult | None:
        """Return a match signal when the rule fires."""


class EmailMatchRule(DeterministicRule):
    def evaluate(
        self, left: ResolvableProfile, right: ResolvableProfile
    ) -> SignalResult | None:
        left_email = normalize_text(left.email)
        right_email = normalize_text(right.email)
        if left_email and right_email and left_email == right_email:
            return SignalResult(
                "email", True, 100, "Same email address", {"email": left_email}
            )
        return None


class GitHubURLMatchRule(DeterministicRule):
    def evaluate(
        self, left: ResolvableProfile, right: ResolvableProfile
    ) -> SignalResult | None:
        left_url = normalize_url(left.github_url)
        right_url = normalize_url(right.github_url)
        if left_url and right_url and left_url == right_url:
            return SignalResult(
                "github_url",
                True,
                100,
                "Same explicit GitHub URL",
                {"github_url": left_url},
            )
        return None


class WebsiteMatchRule(DeterministicRule):
    def evaluate(
        self, left: ResolvableProfile, right: ResolvableProfile
    ) -> SignalResult | None:
        left_site = normalize_url(left.website)
        right_site = normalize_url(right.website)
        if left_site and right_site and left_site == right_site:
            return SignalResult(
                "website",
                True,
                100,
                "Same explicit personal website",
                {"website": left_site},
            )
        return None


class ExplicitSocialLinkRule(DeterministicRule):
    """Match when one provider explicitly links the other's public profile URL."""

    def evaluate(
        self, left: ResolvableProfile, right: ResolvableProfile
    ) -> SignalResult | None:
        left_links = {
            normalize_url(value)
            for value in [left.github_url, left.linkedin_url]
            if value
        }
        right_links = {
            normalize_url(value)
            for value in [right.github_url, right.linkedin_url]
            if value
        }
        left_profile_url = normalize_url(left.profile_url)
        right_profile_url = normalize_url(right.profile_url)
        if right_profile_url and right_profile_url in left_links:
            return SignalResult(
                "explicit_link",
                True,
                100,
                "Left profile explicitly links right profile",
                {"url": right_profile_url},
            )
        if left_profile_url and left_profile_url in right_links:
            return SignalResult(
                "explicit_link",
                True,
                100,
                "Right profile explicitly links left profile",
                {"url": left_profile_url},
            )
        return None


def default_deterministic_rules() -> list[DeterministicRule]:
    """Return deterministic rules in priority order."""

    return [
        EmailMatchRule(),
        GitHubURLMatchRule(),
        WebsiteMatchRule(),
        ExplicitSocialLinkRule(),
    ]
