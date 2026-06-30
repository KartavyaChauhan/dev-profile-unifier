"""Profile aggregation API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_pipeline_orchestrator, get_profiles_api_service
from app.api.exceptions import NotFoundError
from app.api.service import ProfilesApiService
from app.pipeline.orchestrator import IdentityPipelineOrchestrator
from app.schemas.request import ResolveProfileRequest
from app.schemas.response import (
    CanonicalProfileResponse,
    JobStatusResponse,
    PipelineErrorInfoResponse,
    PipelineResultResponse,
    ProfileDetailResponse,
    ProfilesListResponse,
    ProvidersListResponse,
    ResolveProfileResponse,
)

router = APIRouter(tags=["profiles"])


@router.post("/profiles/resolve", response_model=ResolveProfileResponse)
def resolve_profile(
    payload: ResolveProfileRequest,
    orchestrator: IdentityPipelineOrchestrator = Depends(get_pipeline_orchestrator),
) -> ResolveProfileResponse:
    result = orchestrator.resolve(identifier=payload.identifier)
    return ResolveProfileResponse(
        result=PipelineResultResponse(
            request_id=result.request_id,
            duration_ms=result.duration_ms,
            providers_attempted=result.providers_attempted,
            providers_succeeded=result.providers_succeeded,
            providers_failed=result.providers_failed,
            entity_resolution_run_id=result.entity_resolution_run_id,
            canonical_person_id=result.canonical_person_id,
            gemini_invoked=result.gemini_invoked,
            final_confidence=result.final_confidence,
            final_decision=result.final_decision,
            summary_generated=result.summary_generated,
            errors=[
                PipelineErrorInfoResponse(
                    provider=err.provider,
                    stage=err.stage,
                    type=err.type,
                    retryable=err.retryable,
                    reason=err.reason,
                )
                for err in result.errors
            ],
        )
    )


@router.get("/profiles", response_model=ProfilesListResponse)
def list_profiles(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    provider: str | None = Query(default=None),
    search: str | None = Query(default=None),
    sort_by: str = Query(default="last_seen_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    service: ProfilesApiService = Depends(get_profiles_api_service),
) -> ProfilesListResponse:
    return service.list_profiles(
        page=page,
        size=size,
        provider=provider,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/profiles/{profile_id}", response_model=ProfileDetailResponse)
def get_profile(
    profile_id: str, service: ProfilesApiService = Depends(get_profiles_api_service)
) -> ProfileDetailResponse:
    profile = service.get_profile_detail(profile_id)
    if profile is None:
        raise NotFoundError(resource="profile", value=profile_id)
    return profile


@router.get("/canonical/{canonical_id}", response_model=CanonicalProfileResponse)
def get_canonical_profile(
    canonical_id: str, service: ProfilesApiService = Depends(get_profiles_api_service)
) -> CanonicalProfileResponse:
    profile = service.get_canonical_profile(canonical_id)
    if profile is None:
        raise NotFoundError(resource="canonical", value=canonical_id)
    return profile


@router.get("/providers", response_model=ProvidersListResponse)
def list_providers(
    service: ProfilesApiService = Depends(get_profiles_api_service),
) -> ProvidersListResponse:
    return service.list_providers()


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
def get_job(
    job_id: str, service: ProfilesApiService = Depends(get_profiles_api_service)
) -> JobStatusResponse:
    job = service.get_job_status(job_id)
    if job is None:
        raise NotFoundError(resource="job", value=job_id)
    return job
