"""Admin API endpoints for operations and diagnostics."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_admin_api_service
from app.api.service import AdminApiService
from app.schemas.response import (
    PaginatedAdminErrorsResponse,
    PaginatedEntityResolutionRunsResponse,
    PaginatedIngestionRunsResponse,
    PaginatedLLMSummariesResponse,
    PaginatedPipelineRunsResponse,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/ingestions", response_model=PaginatedIngestionRunsResponse)
def list_ingestion_runs(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    service: AdminApiService = Depends(get_admin_api_service),
) -> PaginatedIngestionRunsResponse:
    return service.list_ingestion_runs(page=page, size=size, status=status)


@router.get("/entity-resolution", response_model=PaginatedEntityResolutionRunsResponse)
def list_entity_resolution_runs(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    service: AdminApiService = Depends(get_admin_api_service),
) -> PaginatedEntityResolutionRunsResponse:
    return service.list_entity_resolution_runs(page=page, size=size, status=status)


@router.get("/llm-summaries", response_model=PaginatedLLMSummariesResponse)
def list_llm_summaries(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    model_name: str | None = Query(default=None),
    service: AdminApiService = Depends(get_admin_api_service),
) -> PaginatedLLMSummariesResponse:
    return service.list_llm_summaries(page=page, size=size, model_name=model_name)


@router.get("/pipeline-runs", response_model=PaginatedPipelineRunsResponse)
def list_pipeline_runs(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    service: AdminApiService = Depends(get_admin_api_service),
) -> PaginatedPipelineRunsResponse:
    return service.list_pipeline_runs(page=page, size=size)


@router.get("/errors", response_model=PaginatedAdminErrorsResponse)
def list_admin_errors(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    service: AdminApiService = Depends(get_admin_api_service),
) -> PaginatedAdminErrorsResponse:
    return service.list_admin_errors(page=page, size=size)
