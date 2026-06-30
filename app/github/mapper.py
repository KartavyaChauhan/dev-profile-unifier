"""Map GitHub API payloads into database-ready normalized objects."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.github.constants import (
    ATTR_LANGUAGE,
    ATTR_ORGANIZATION,
    ATTR_PROFILE_METRICS,
    ATTR_REPOSITORY,
    ATTR_TOPIC,
    GITHUB_PROVIDER,
)
from app.github.schemas import (
    GitHubAPIResponse,
    GitHubIngestionPayload,
    GitHubOrganization,
    GitHubRepository,
    GitHubUserProfile,
    NormalizedGitHubAttribute,
    NormalizedGitHubProfile,
)
from app.ingestion.providers import ProviderInfo, ProviderMapper
from app.ingestion.schemas import NormalizedProfile, NormalizedRepository


class GitHubMapper(ProviderMapper):
    """Converts GitHub response envelopes into normalized persistence DTOs."""

    @property
    def provider(self) -> ProviderInfo:
        return GITHUB_PROVIDER

    def build_payload(
        self, username: str, raw_responses: list[GitHubAPIResponse]
    ) -> GitHubIngestionPayload:
        user_body = self._single_dict(raw_responses, "user_profile")
        repository_bodies = self._list_items(raw_responses, "repositories:page:")
        organization_bodies = self._list_items(raw_responses, "organizations:page:")
        languages_by_repo = self._languages_by_repo(raw_responses)

        return GitHubIngestionPayload(
            username=username,
            user=GitHubUserProfile.model_validate(user_body),
            repositories=[
                GitHubRepository.model_validate(item) for item in repository_bodies
            ],
            organizations=[
                GitHubOrganization.model_validate(item) for item in organization_bodies
            ],
            languages_by_repo=languages_by_repo,
            raw_responses=raw_responses,
        )

    def to_normalized_profile(
        self,
        username: str,
        raw_responses: list[GitHubAPIResponse],
    ) -> NormalizedProfile:
        """Return the provider-neutral profile DTO used by downstream systems."""

        payload = self.build_payload(username, raw_responses)
        profile = self.to_profile(payload)
        return profile.model_copy(update={"attributes": self.to_attributes(payload)})

    def to_profile(self, payload: GitHubIngestionPayload) -> NormalizedGitHubProfile:
        user = payload.user
        now = datetime.now(UTC)
        return NormalizedGitHubProfile(
            source=GITHUB_PROVIDER.slug,
            external_id=str(user.id),
            username=user.login,
            profile_url=user.html_url,
            display_name=self._clean_text(user.name) or user.login,
            bio=self._clean_text(user.bio),
            location=self._clean_text(user.location),
            company=self._clean_company(user.company),
            website=self._normalize_url(user.blog),
            email=self._clean_text(user.email),
            avatar_url=user.avatar_url,
            languages=self._language_names(payload.languages_by_repo),
            repositories=self._normalized_repositories(
                payload.repositories, payload.languages_by_repo
            ),
            tags=self._topic_names(payload.repositories),
            first_seen_at=now,
            last_seen_at=now,
            metadata={
                "github_created_at": user.created_at.isoformat()
                if user.created_at
                else None,
                "github_updated_at": user.updated_at.isoformat()
                if user.updated_at
                else None,
                "public_repos": user.public_repos,
                "followers": user.followers,
                "following": user.following,
                "repository_count_ingested": len(payload.repositories),
                "organization_count_ingested": len(payload.organizations),
            },
            primary_raw_endpoint="user_profile",
        )

    def to_attributes(
        self, payload: GitHubIngestionPayload
    ) -> list[NormalizedGitHubAttribute]:
        attributes: list[NormalizedGitHubAttribute] = []
        attributes.extend(self._profile_metric_attributes(payload.user))
        attributes.extend(
            self._repository_attributes(payload.repositories, payload.languages_by_repo)
        )
        attributes.extend(self._organization_attributes(payload.organizations))
        attributes.extend(self._language_attributes(payload.languages_by_repo))
        attributes.extend(self._topic_attributes(payload.repositories))
        return attributes

    def _profile_metric_attributes(
        self, user: GitHubUserProfile
    ) -> list[NormalizedGitHubAttribute]:
        return [
            NormalizedGitHubAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="followers",
                attribute_value=user.followers,
                source_endpoint="user_profile",
            ),
            NormalizedGitHubAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="following",
                attribute_value=user.following,
                source_endpoint="user_profile",
            ),
            NormalizedGitHubAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="public_repos",
                attribute_value=user.public_repos,
                source_endpoint="user_profile",
            ),
            NormalizedGitHubAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="company",
                attribute_value=self._clean_company(user.company),
                source_endpoint="user_profile",
            ),
            NormalizedGitHubAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="email",
                attribute_value=self._clean_text(user.email),
                source_endpoint="user_profile",
            ),
        ]

    def _repository_attributes(
        self,
        repositories: list[GitHubRepository],
        languages_by_repo: dict[str, dict[str, int]],
    ) -> list[NormalizedGitHubAttribute]:
        attributes: list[NormalizedGitHubAttribute] = []
        for repository in repositories:
            attributes.append(
                NormalizedGitHubAttribute(
                    attribute_type=ATTR_REPOSITORY,
                    attribute_key=repository.full_name,
                    source_endpoint="repositories",
                    attribute_value={
                        "id": repository.id,
                        "name": repository.name,
                        "full_name": repository.full_name,
                        "url": repository.html_url,
                        "description": self._clean_text(repository.description),
                        "primary_language": repository.language,
                        "languages": languages_by_repo.get(repository.full_name, {}),
                        "topics": repository.topics,
                        "stars": repository.stargazers_count,
                        "forks": repository.forks_count,
                        "open_issues": repository.open_issues_count,
                        "watchers": repository.watchers_count,
                        "size": repository.size,
                        "archived": repository.archived,
                        "fork": repository.fork,
                        "private": repository.private,
                        "created_at": repository.created_at.isoformat()
                        if repository.created_at
                        else None,
                        "updated_at": repository.updated_at.isoformat()
                        if repository.updated_at
                        else None,
                        "pushed_at": repository.pushed_at.isoformat()
                        if repository.pushed_at
                        else None,
                    },
                )
            )
        return attributes

    def _organization_attributes(
        self, organizations: list[GitHubOrganization]
    ) -> list[NormalizedGitHubAttribute]:
        return [
            NormalizedGitHubAttribute(
                attribute_type=ATTR_ORGANIZATION,
                attribute_key=organization.login,
                source_endpoint="organizations",
                attribute_value={
                    "id": organization.id,
                    "login": organization.login,
                    "url": organization.html_url or organization.url,
                    "description": self._clean_text(organization.description),
                    "avatar_url": organization.avatar_url,
                },
            )
            for organization in organizations
        ]

    def _language_attributes(
        self, languages_by_repo: dict[str, dict[str, int]]
    ) -> list[NormalizedGitHubAttribute]:
        language_totals: dict[str, int] = {}
        for language_map in languages_by_repo.values():
            for language, bytes_count in language_map.items():
                language_totals[language] = (
                    language_totals.get(language, 0) + bytes_count
                )

        total_bytes = sum(language_totals.values())
        return [
            NormalizedGitHubAttribute(
                attribute_type=ATTR_LANGUAGE,
                attribute_key=language,
                source_endpoint="repository_languages",
                attribute_value={
                    "language": language,
                    "bytes": bytes_count,
                    "share": round(bytes_count / total_bytes, 6) if total_bytes else 0,
                },
            )
            for language, bytes_count in sorted(
                language_totals.items(), key=lambda item: item[1], reverse=True
            )
        ]

    def _topic_attributes(
        self, repositories: list[GitHubRepository]
    ) -> list[NormalizedGitHubAttribute]:
        topic_counts: dict[str, int] = {}
        for repository in repositories:
            for topic in repository.topics:
                topic_counts[topic] = topic_counts.get(topic, 0) + 1

        return [
            NormalizedGitHubAttribute(
                attribute_type=ATTR_TOPIC,
                attribute_key=topic,
                source_endpoint="repositories",
                attribute_value={"topic": topic, "repository_count": count},
            )
            for topic, count in sorted(topic_counts.items())
        ]

    def _normalized_repositories(
        self,
        repositories: list[GitHubRepository],
        languages_by_repo: dict[str, dict[str, int]],
    ) -> list[NormalizedRepository]:
        return [
            NormalizedRepository(
                external_id=str(repository.id),
                name=repository.name,
                full_name=repository.full_name,
                url=repository.html_url,
                description=self._clean_text(repository.description),
                primary_language=repository.language,
                languages=languages_by_repo.get(repository.full_name, {}),
                topics=repository.topics,
                metadata={
                    "stars": repository.stargazers_count,
                    "forks": repository.forks_count,
                    "open_issues": repository.open_issues_count,
                    "watchers": repository.watchers_count,
                    "size": repository.size,
                    "archived": repository.archived,
                    "fork": repository.fork,
                    "private": repository.private,
                    "created_at": repository.created_at.isoformat()
                    if repository.created_at
                    else None,
                    "updated_at": repository.updated_at.isoformat()
                    if repository.updated_at
                    else None,
                    "pushed_at": repository.pushed_at.isoformat()
                    if repository.pushed_at
                    else None,
                },
            )
            for repository in repositories
        ]

    def _language_names(
        self, languages_by_repo: dict[str, dict[str, int]]
    ) -> list[str]:
        language_totals: dict[str, int] = {}
        for language_map in languages_by_repo.values():
            for language, bytes_count in language_map.items():
                language_totals[language] = (
                    language_totals.get(language, 0) + bytes_count
                )
        return [
            language
            for language, _bytes_count in sorted(
                language_totals.items(), key=lambda item: item[1], reverse=True
            )
        ]

    def _topic_names(self, repositories: list[GitHubRepository]) -> list[str]:
        return sorted(
            {topic for repository in repositories for topic in repository.topics}
        )

    def _single_dict(
        self, responses: list[GitHubAPIResponse], endpoint: str
    ) -> dict[str, Any]:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, dict):
                return response.body
        raise ValueError(f"Missing GitHub response endpoint: {endpoint}")

    def _list_items(
        self, responses: list[GitHubAPIResponse], endpoint_prefix: str
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for response in responses:
            if response.endpoint.startswith(endpoint_prefix) and isinstance(
                response.body, list
            ):
                items.extend(item for item in response.body if isinstance(item, dict))
        return items

    def _languages_by_repo(
        self, responses: list[GitHubAPIResponse]
    ) -> dict[str, dict[str, int]]:
        languages: dict[str, dict[str, int]] = {}
        for response in responses:
            if not response.endpoint.startswith(
                "repository_languages:"
            ) or not isinstance(response.body, dict):
                continue
            full_name = response.endpoint.split(":", maxsplit=1)[1]
            languages[full_name] = {
                str(language): int(bytes_count)
                for language, bytes_count in response.body.items()
                if isinstance(bytes_count, int)
            }
        return languages

    def _normalize_url(self, value: str | None) -> str | None:
        cleaned = self._clean_text(value)
        if not cleaned:
            return None
        if cleaned.startswith(("http://", "https://")):
            return cleaned
        return f"https://{cleaned}"

    def _clean_text(self, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    def _clean_company(self, value: str | None) -> str | None:
        cleaned = self._clean_text(value)
        if cleaned and cleaned.startswith("@"):
            return cleaned[1:]
        return cleaned
