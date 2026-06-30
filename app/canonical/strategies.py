"""Field-level merge strategies for canonical profile building."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.canonical.models import MergeResult, ProfileEnvelope
from app.canonical.utils import (
    clean_text,
    clamp_confidence,
    deep_merge_dicts_safe,
    informative_text_score,
    looks_like_personal_website,
    pick_most_frequent,
    union_frequency_sorted,
)


class MergeStrategy(ABC):
    """Contract for all canonical field merge strategies."""

    field_name: str

    @abstractmethod
    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        """Merge one canonical field from matched provider profiles."""


class UsernameStrategy(MergeStrategy):
    field_name = "username"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        candidates = [
            (clean_text(profile.username), profile.provider)
            for profile in profiles
            if clean_text(profile.username)
        ]
        if not candidates:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])

        picked, frequency, sources = pick_most_frequent(
            (value, provider) for value, provider in candidates if value
        )
        confidence = clamp_confidence((frequency / len(candidates)) * 100)
        return MergeResult(
            value=picked,
            source=sources[0] if sources else None,
            confidence=confidence,
            sources=sources,
        )


class DisplayNameStrategy(MergeStrategy):
    field_name = "display_name"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        candidates = [
            (clean_text(profile.display_name), profile.provider)
            for profile in profiles
            if clean_text(profile.display_name)
        ]
        if not candidates:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])

        longest = max(candidates, key=lambda item: (len(item[0] or ""), item[0] or ""))
        longest_value = longest[0] or ""
        sources = sorted(
            {provider for value, provider in candidates if value == longest[0]}
        )
        coverage = len(candidates) / max(1, len(profiles))
        confidence = clamp_confidence(
            min(1.0, len(longest_value) / 40.0) * coverage * 100
        )
        return MergeResult(
            value=longest[0], source=longest[1], confidence=confidence, sources=sources
        )


class BioStrategy(MergeStrategy):
    field_name = "bio"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        candidates = [
            (clean_text(profile.bio), profile.provider)
            for profile in profiles
            if clean_text(profile.bio)
        ]
        if not candidates:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])

        ranked = sorted(
            candidates,
            key=lambda item: informative_text_score(item[0] or ""),
            reverse=True,
        )
        winner, source = ranked[0]
        score = informative_text_score(winner or "")
        confidence = clamp_confidence(score * 100)
        sources = sorted(
            {provider for value, provider in candidates if value == winner}
        )
        return MergeResult(
            value=winner, source=source, confidence=confidence, sources=sources
        )


class WebsiteStrategy(MergeStrategy):
    field_name = "website_url"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        candidates = [
            (clean_text(profile.website_url), profile.provider)
            for profile in profiles
            if clean_text(profile.website_url)
        ]
        if not candidates:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])

        personal = [
            (url, source)
            for url, source in candidates
            if looks_like_personal_website(url)
        ]
        picked_candidates = personal or candidates
        picked = picked_candidates[0]
        confidence = 90.0 if personal else 65.0
        sources = sorted({source for url, source in candidates if url == picked[0]})
        return MergeResult(
            value=picked[0], source=picked[1], confidence=confidence, sources=sources
        )


class LocationStrategy(MergeStrategy):
    field_name = "location"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        pairs = [
            (clean_text(profile.location), profile.provider)
            for profile in profiles
            if clean_text(profile.location)
        ]
        if not pairs:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])

        winner, frequency, sources = pick_most_frequent(
            (value, source) for value, source in pairs if value
        )
        confidence = clamp_confidence((frequency / len(pairs)) * 100)
        return MergeResult(
            value=winner,
            source=sources[0] if sources else None,
            confidence=confidence,
            sources=sources,
        )


class CompanyStrategy(MergeStrategy):
    field_name = "company"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        pairs: list[tuple[str, str]] = []
        for profile in profiles:
            company = clean_text(profile.normalized_payload.get("company"))
            if company:
                pairs.append((company, profile.provider))
        if not pairs:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])

        winner, frequency, sources = pick_most_frequent(pairs)
        confidence = clamp_confidence((frequency / len(pairs)) * 100)
        return MergeResult(
            value=winner,
            source=sources[0] if sources else None,
            confidence=confidence,
            sources=sources,
        )


class SkillsStrategy(MergeStrategy):
    field_name = "skills"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        pairs = self._collect_values(profiles, key="skills")
        values, sources_by_key = union_frequency_sorted(pairs)
        if not values:
            return MergeResult(value=[], source=None, confidence=0.0, sources=[])

        contributors = sorted(
            {source for source_set in sources_by_key.values() for source in source_set}
        )
        coverage = len(contributors) / max(1, len(profiles))
        return MergeResult(
            value=values,
            source=contributors[0],
            confidence=clamp_confidence(coverage * 100),
            sources=contributors,
        )

    def _collect_values(
        self, profiles: list[ProfileEnvelope], *, key: str
    ) -> list[tuple[str, str]]:
        pairs: list[tuple[str, str]] = []
        for profile in profiles:
            for value in profile.normalized_payload.get(key, []):
                if isinstance(value, str) and clean_text(value):
                    pairs.append((value, profile.provider))
        return pairs


class LanguagesStrategy(SkillsStrategy):
    field_name = "languages"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        pairs = self._collect_values(profiles, key="languages")
        values, sources_by_key = union_frequency_sorted(pairs)
        if not values:
            return MergeResult(value=[], source=None, confidence=0.0, sources=[])

        contributors = sorted(
            {source for source_set in sources_by_key.values() for source in source_set}
        )
        coverage = len(contributors) / max(1, len(profiles))
        return MergeResult(
            value=values,
            source=contributors[0],
            confidence=clamp_confidence(coverage * 100),
            sources=contributors,
        )


class TagsStrategy(SkillsStrategy):
    field_name = "tags"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        pairs = self._collect_values(profiles, key="tags")
        values, sources_by_key = union_frequency_sorted(pairs)
        if not values:
            return MergeResult(value=[], source=None, confidence=0.0, sources=[])

        contributors = sorted(
            {source for source_set in sources_by_key.values() for source in source_set}
        )
        coverage = len(contributors) / max(1, len(profiles))
        return MergeResult(
            value=values,
            source=contributors[0],
            confidence=clamp_confidence(coverage * 100),
            sources=contributors,
        )


class RepositoryStrategy(MergeStrategy):
    field_name = "repositories"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        seen: dict[str, dict[str, Any]] = {}
        sources_by_key: dict[str, set[str]] = {}

        for profile in profiles:
            for key, repository in self._repositories_from_profile(profile):
                seen.setdefault(key, repository)
                sources_by_key.setdefault(key, set()).add(profile.provider)

        if not seen:
            return MergeResult(value=[], source=None, confidence=0.0, sources=[])

        ordered = [seen[key] for key in sorted(seen)]
        all_sources = sorted(
            {
                source
                for key_sources in sources_by_key.values()
                for source in key_sources
            }
        )
        confidence = clamp_confidence((len(all_sources) / max(1, len(profiles))) * 100)
        return MergeResult(
            value=ordered,
            source=all_sources[0],
            confidence=confidence,
            sources=all_sources,
        )

    def _repositories_from_profile(
        self, profile: ProfileEnvelope
    ) -> list[tuple[str, dict[str, Any]]]:
        repositories = profile.normalized_payload.get("repositories", [])
        if not isinstance(repositories, list):
            return []

        parsed: list[tuple[str, dict[str, Any]]] = []
        for repository in repositories:
            if not isinstance(repository, dict):
                continue
            name = clean_text(repository.get("full_name") or repository.get("name"))
            url = clean_text(repository.get("url"))
            key = name or url
            if key:
                parsed.append((key, repository))
        return parsed


class ArticlesStrategy(MergeStrategy):
    field_name = "articles"

    ARTICLE_ATTRIBUTE_TYPES = {"article", "story", "question", "answer"}

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        entries: dict[str, dict[str, Any]] = {}
        sources_by_key: dict[str, set[str]] = {}

        for profile in profiles:
            for key, attribute_value in self._article_entries(profile):
                entries.setdefault(key, attribute_value)
                sources_by_key.setdefault(key, set()).add(profile.provider)

        if not entries:
            return MergeResult(value=[], source=None, confidence=0.0, sources=[])

        ordered = [entries[key] for key in sorted(entries)]
        all_sources = sorted(
            {source for source_set in sources_by_key.values() for source in source_set}
        )
        confidence = clamp_confidence((len(all_sources) / max(1, len(profiles))) * 100)
        return MergeResult(
            value=ordered,
            source=all_sources[0],
            confidence=confidence,
            sources=all_sources,
        )

    def _article_entries(
        self, profile: ProfileEnvelope
    ) -> list[tuple[str, dict[str, Any]]]:
        entries: list[tuple[str, dict[str, Any]]] = []
        for attribute in profile.attributes:
            if not self._is_article_attribute(attribute):
                continue
            attribute_value = attribute.get("attribute_value")
            if not isinstance(attribute_value, dict):
                continue
            key = self._article_key(attribute, attribute_value)
            if key:
                entries.append((key, attribute_value))
        return entries

    def _is_article_attribute(self, attribute: dict[str, Any]) -> bool:
        attribute_type = clean_text(str(attribute.get("attribute_type") or ""))
        if not attribute_type:
            return False
        return attribute_type.lower() in self.ARTICLE_ATTRIBUTE_TYPES

    def _article_key(
        self, attribute: dict[str, Any], attribute_value: dict[str, Any]
    ) -> str | None:
        candidate = clean_text(str(attribute.get("attribute_key") or ""))
        if candidate:
            return candidate
        return clean_text(
            str(attribute_value.get("url") or attribute_value.get("id") or "")
        )


class MetadataStrategy(MergeStrategy):
    field_name = "metadata"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        metadata_payloads: list[tuple[dict[str, Any], str]] = []
        for profile in profiles:
            metadata = profile.normalized_payload.get("metadata", {})
            if isinstance(metadata, dict) and metadata:
                metadata_payloads.append((metadata, profile.provider))

        if not metadata_payloads:
            return MergeResult(value={}, source=None, confidence=0.0, sources=[])

        merged, source_index = deep_merge_dicts_safe(metadata_payloads)
        sources = sorted(
            {source for key_sources in source_index.values() for source in key_sources}
        )
        coverage = len(sources) / max(1, len(profiles))
        confidence = clamp_confidence(coverage * 100)
        return MergeResult(
            value=merged, source=sources[0], confidence=confidence, sources=sources
        )


class AvatarStrategy(MergeStrategy):
    field_name = "avatar_url"

    def merge(self, profiles: list[ProfileEnvelope]) -> MergeResult:
        candidates = [
            (clean_text(profile.avatar_url), profile.provider)
            for profile in profiles
            if clean_text(profile.avatar_url)
        ]
        if not candidates:
            return MergeResult(value=None, source=None, confidence=0.0, sources=[])
        winner = candidates[0]
        sources = sorted({source for value, source in candidates if value == winner[0]})
        confidence = clamp_confidence((len(sources) / max(1, len(profiles))) * 100)
        return MergeResult(
            value=winner[0], source=winner[1], confidence=confidence, sources=sources
        )


def default_strategies() -> list[MergeStrategy]:
    """Return default field strategy list used by the canonical builder."""

    return [
        UsernameStrategy(),
        DisplayNameStrategy(),
        BioStrategy(),
        WebsiteStrategy(),
        LocationStrategy(),
        CompanyStrategy(),
        SkillsStrategy(),
        LanguagesStrategy(),
        TagsStrategy(),
        RepositoryStrategy(),
        ArticlesStrategy(),
        MetadataStrategy(),
        AvatarStrategy(),
    ]
