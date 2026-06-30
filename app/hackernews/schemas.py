"""Typed DTOs for Hacker News provider payloads."""

from __future__ import annotations


from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.ingestion.schemas import IngestionResult, RawProviderResponse

HackerNewsAPIResponse = RawProviderResponse
HackerNewsIngestionResult = IngestionResult


class HackerNewsUser(BaseModel):
    """Subset of Algolia HN user fields."""

    model_config = ConfigDict(extra="allow")

    username: str
    about: str | None = None
    karma: int | None = None
    created_at: str | None = None
    created_at_i: int | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_algolia_user_id(cls, data: object) -> object:
        """Algolia returns HN usernames as ``id`` on the user endpoint."""

        if isinstance(data, dict) and not data.get("username") and data.get("id"):
            return {**data, "username": data["id"]}
        return data


class HackerNewsHit(BaseModel):
    """Story/comment hit from Algolia HN search."""

    model_config = ConfigDict(extra="allow")

    objectID: str
    author: str | None = None
    title: str | None = None
    story_title: str | None = None
    url: str | None = None
    story_url: str | None = None
    story_id: int | None = None
    parent_id: int | None = None
    points: int | None = None
    num_comments: int | None = None
    comment_text: str | None = None
    story_text: str | None = None
    created_at: str | None = None
    created_at_i: int | None = None
    tags: list[str] = Field(default_factory=list, alias="_tags")


class HackerNewsPayload(BaseModel):
    """All Hacker News payloads fetched for one username."""

    username: str
    user: HackerNewsUser
    submissions: list[HackerNewsHit] = Field(default_factory=list)
    comments: list[HackerNewsHit] = Field(default_factory=list)
    raw_responses: list[HackerNewsAPIResponse]
