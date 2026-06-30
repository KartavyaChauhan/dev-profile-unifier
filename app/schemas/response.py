"""Response schemas for profile unifier APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PageMeta(BaseModel):
    page: int = Field(ge=1)
    size: int = Field(ge=1)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class PipelineErrorInfoResponse(BaseModel):
    provider: str | None = None
    stage: str | None = None
    type: str
    retryable: bool
    reason: str


class PipelineResultResponse(BaseModel):
    request_id: str
    duration_ms: float
    providers_attempted: list[str]
    providers_succeeded: list[str]
    providers_failed: list[str]
    entity_resolution_run_id: str | None = None
    canonical_person_id: str | None = None
    gemini_invoked: bool
    final_confidence: float
    final_decision: str
    summary_generated: bool
    errors: list[PipelineErrorInfoResponse] = Field(default_factory=list)


class ResolveProfileResponse(BaseModel):
    result: PipelineResultResponse


class ProfileResponse(BaseModel):
    id: str
    provider: str
    external_id: str
    username: str | None = None
    display_name: str | None = None
    profile_url: str | None = None
    location: str | None = None
    website_url: str | None = None
    last_seen_at: datetime
    canonical_person_id: str | None = None


class ProfilesListResponse(BaseModel):
    items: list[ProfileResponse]
    page: PageMeta


class ProfileDetailResponse(ProfileResponse):
    bio: str | None = None
    avatar_url: str | None = None
    normalized_payload: dict[str, Any] = Field(default_factory=dict)


class CanonicalProfileResponse(BaseModel):
    id: str
    display_name: str | None = None
    username: str | None = None
    bio: str | None = None
    location: str | None = None
    website_url: str | None = None
    avatar_url: str | None = None
    status: str
    linked_profiles: int
    versions: int
    llm_summaries: int


class ProviderResponse(BaseModel):
    name: str
    slug: str
    base_url: str | None = None


class ProvidersListResponse(BaseModel):
    items: list[ProviderResponse]


class JobStatusResponse(BaseModel):
    id: str
    job_type: str
    job_id: str
    status: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: int | None = None
    error_message: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class IngestionRunResponse(BaseModel):
    id: str
    request_id: str | None = None
    status: str
    trigger_type: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error_message: str | None = None
    run_metadata: dict[str, Any] = Field(default_factory=dict)


class EntityResolutionRunResponse(BaseModel):
    id: str
    ingestion_run_id: str | None = None
    status: str
    resolver_version: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None


class LLMSummaryResponse(BaseModel):
    id: str
    canonical_person_id: str
    entity_resolution_run_id: str | None = None
    summary_text: str
    model_provider: str
    model_name: str
    prompt_version: str
    created_at: datetime


class PipelineRunResponse(BaseModel):
    request_id: str
    ingestion_run_count: int
    latest_status: str
    latest_started_at: datetime | None = None
    latest_finished_at: datetime | None = None


class AdminErrorResponse(BaseModel):
    source: str
    id: str
    status: str
    error_message: str
    created_at: datetime | None = None


class PaginatedIngestionRunsResponse(BaseModel):
    items: list[IngestionRunResponse]
    page: PageMeta


class PaginatedEntityResolutionRunsResponse(BaseModel):
    items: list[EntityResolutionRunResponse]
    page: PageMeta


class PaginatedLLMSummariesResponse(BaseModel):
    items: list[LLMSummaryResponse]
    page: PageMeta


class PaginatedPipelineRunsResponse(BaseModel):
    items: list[PipelineRunResponse]
    page: PageMeta


class PaginatedAdminErrorsResponse(BaseModel):
    items: list[AdminErrorResponse]
    page: PageMeta


class APIErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class APIErrorResponse(BaseModel):
    error: APIErrorDetail
