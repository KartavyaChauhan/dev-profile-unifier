"""Typed DTOs for Dev.to provider payloads."""

from __future__ import annotations


from pydantic import BaseModel, ConfigDict, Field

from app.ingestion.schemas import IngestionResult, RawProviderResponse

DevToAPIResponse = RawProviderResponse
DevToIngestionResult = IngestionResult


class DevToUser(BaseModel):
    """Subset of public Dev.to user fields."""

    model_config = ConfigDict(extra="allow")

    id: int
    username: str
    name: str | None = None
    summary: str | None = None
    twitter_username: str | None = None
    github_username: str | None = None
    website_url: str | None = None
    location: str | None = None
    joined_at: str | None = None
    profile_image: str | None = None


class DevToArticleUser(BaseModel):
    """Nested user summary included in article responses."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    username: str | None = None
    twitter_username: str | None = None
    github_username: str | None = None
    website_url: str | None = None
    profile_image: str | None = None
    profile_image_90: str | None = None


class DevToArticle(BaseModel):
    """Published Dev.to article summary."""

    model_config = ConfigDict(extra="allow")

    id: int
    title: str
    description: str | None = None
    url: str | None = None
    canonical_url: str | None = None
    tag_list: list[str] = Field(default_factory=list)
    tags: str | None = None
    comments_count: int = 0
    positive_reactions_count: int = 0
    public_reactions_count: int | None = None
    reading_time_minutes: int | None = None
    page_views_count: int | None = None
    published_at: str | None = None
    published_timestamp: str | None = None
    created_at: str | None = None
    edited_at: str | None = None
    slug: str | None = None
    path: str | None = None
    user: DevToArticleUser | None = None


class DevToProfileImage(BaseModel):
    """Profile image lookup response."""

    model_config = ConfigDict(extra="allow")

    type_of: str | None = None
    image_of: str | None = None
    profile_image: str | None = None
    profile_image_90: str | None = None


class DevToPayload(BaseModel):
    """All Dev.to payloads fetched for one username."""

    username: str
    user: DevToUser
    articles: list[DevToArticle] = Field(default_factory=list)
    profile_image: DevToProfileImage | None = None
    raw_responses: list[DevToAPIResponse]
