"""Typed DTOs used inside the GitHub ingestion layer."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.ingestion.schemas import (
    IngestionResult,
    NormalizedAttribute,
    NormalizedProfile,
    RawProviderResponse,
)


GitHubAPIResponse = RawProviderResponse
NormalizedGitHubProfile = NormalizedProfile
NormalizedGitHubAttribute = NormalizedAttribute
GitHubIngestionResult = IngestionResult


class GitHubRepository(BaseModel):
    """Subset of repository fields needed by this ingestion phase."""

    model_config = ConfigDict(extra="allow")

    id: int
    name: str
    full_name: str
    html_url: str | None = None
    description: str | None = None
    language: str | None = None
    topics: list[str] = Field(default_factory=list)
    stargazers_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    watchers_count: int = 0
    size: int = 0
    archived: bool = False
    fork: bool = False
    private: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
    pushed_at: datetime | None = None


class GitHubOrganization(BaseModel):
    """Subset of organization fields exposed by GitHub's user orgs endpoint."""

    model_config = ConfigDict(extra="allow")

    id: int
    login: str
    url: str | None = None
    html_url: str | None = None
    description: str | None = None
    avatar_url: str | None = None


class GitHubUserProfile(BaseModel):
    """Subset of GitHub user fields normalized into external_profiles."""

    model_config = ConfigDict(extra="allow")

    id: int
    login: str
    html_url: str | None = None
    avatar_url: str | None = None
    name: str | None = None
    company: str | None = None
    blog: str | None = None
    location: str | None = None
    email: str | None = None
    bio: str | None = None
    public_repos: int = 0
    followers: int = 0
    following: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("blog", mode="before")
    @classmethod
    def normalize_empty_blog(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class GitHubIngestionPayload(BaseModel):
    """All GitHub payloads fetched for a single username."""

    username: str
    user: GitHubUserProfile
    repositories: list[GitHubRepository]
    organizations: list[GitHubOrganization]
    languages_by_repo: dict[str, dict[str, int]]
    raw_responses: list[GitHubAPIResponse]
