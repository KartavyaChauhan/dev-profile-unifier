"""Typed DTOs for Stack Overflow provider payloads."""

from __future__ import annotations


from pydantic import BaseModel, ConfigDict, Field

from app.ingestion.schemas import (
    IngestionResult,
    RawProviderResponse,
)

StackOverflowAPIResponse = RawProviderResponse
StackOverflowIngestionResult = IngestionResult


class StackOverflowUser(BaseModel):
    """Subset of Stack Exchange user fields used for normalization."""

    model_config = ConfigDict(extra="allow")

    user_id: int
    account_id: int | None = None
    display_name: str
    link: str | None = None
    profile_image: str | None = None
    website_url: str | None = None
    location: str | None = None
    about_me: str | None = None
    reputation: int = 0
    creation_date: int | None = None
    last_access_date: int | None = None
    user_type: str | None = None
    accept_rate: int | None = None


class StackOverflowTag(BaseModel):
    """Top tag returned by /users/{id}/top-tags."""

    model_config = ConfigDict(extra="allow")

    tag_name: str
    answer_count: int = 0
    answer_score: int = 0
    question_count: int = 0
    question_score: int = 0


class StackOverflowQuestion(BaseModel):
    """Question summary returned by /users/{id}/questions."""

    model_config = ConfigDict(extra="allow")

    question_id: int
    title: str
    link: str | None = None
    tags: list[str] = Field(default_factory=list)
    score: int = 0
    answer_count: int = 0
    view_count: int = 0
    is_answered: bool = False
    creation_date: int | None = None
    last_activity_date: int | None = None


class StackOverflowAnswer(BaseModel):
    """Answer summary returned by /users/{id}/answers."""

    model_config = ConfigDict(extra="allow")

    answer_id: int
    question_id: int | None = None
    score: int = 0
    is_accepted: bool = False
    link: str | None = None
    creation_date: int | None = None
    last_activity_date: int | None = None


class StackOverflowBadge(BaseModel):
    """Badge summary returned by /users/{id}/badges."""

    model_config = ConfigDict(extra="allow")

    badge_id: int
    name: str
    rank: str | None = None
    award_count: int = 0
    link: str | None = None


class StackOverflowReputationEvent(BaseModel):
    """Reputation history event."""

    model_config = ConfigDict(extra="allow")

    reputation_change: int = 0
    post_id: int | None = None
    post_type: str | None = None
    creation_date: int | None = None


class StackOverflowPayload(BaseModel):
    """All Stack Overflow payloads fetched for one resolved user."""

    username: str
    user: StackOverflowUser
    top_tags: list[StackOverflowTag] = Field(default_factory=list)
    questions: list[StackOverflowQuestion] = Field(default_factory=list)
    answers: list[StackOverflowAnswer] = Field(default_factory=list)
    badges: list[StackOverflowBadge] = Field(default_factory=list)
    reputation_events: list[StackOverflowReputationEvent] = Field(default_factory=list)
    raw_responses: list[StackOverflowAPIResponse]
