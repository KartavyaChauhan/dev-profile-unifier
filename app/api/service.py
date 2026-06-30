"""Service layer for API read endpoints."""

from __future__ import annotations

from typing import Any

from app.api.pagination import paginated_query, pagination_meta
from app.api.repository import AdminReadRepository, ProfilesReadRepository
from app.ingestion.registry import default_provider_pipelines
from app.schemas.response import (
    AdminErrorResponse,
    CanonicalProfileResponse,
    EntityResolutionRunResponse,
    IngestionRunResponse,
    JobStatusResponse,
    LLMSummaryResponse,
    PaginatedAdminErrorsResponse,
    PaginatedEntityResolutionRunsResponse,
    PaginatedIngestionRunsResponse,
    PaginatedLLMSummariesResponse,
    PaginatedPipelineRunsResponse,
    PipelineRunResponse,
    ProfileDetailResponse,
    ProfileResponse,
    ProfilesListResponse,
    ProviderResponse,
    ProvidersListResponse,
)


class ProfilesApiService:
    def __init__(self, repository: ProfilesReadRepository) -> None:
        self._repository = repository

    def list_profiles(
        self,
        *,
        page: int,
        size: int,
        provider: str | None,
        search: str | None,
        sort_by: str,
        sort_order: str,
    ) -> ProfilesListResponse:
        query = self._repository.list_profiles_query(
            provider=provider,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        items: list[Any]
        items, page_meta = paginated_query(query=query, page=page, size=size)
        source_ids = [item.data_source_id for item in items]
        provider_map = self._repository.get_provider_slug_map(source_ids=source_ids)
        return ProfilesListResponse(
            items=[
                ProfileResponse(
                    id=str(item.id),
                    provider=provider_map.get(str(item.data_source_id), "unknown"),
                    external_id=item.external_id,
                    username=item.username,
                    display_name=item.display_name,
                    profile_url=item.profile_url,
                    location=item.location,
                    website_url=item.website_url,
                    last_seen_at=item.last_seen_at,
                    canonical_person_id=str(item.canonical_link.canonical_person_id)
                    if item.canonical_link
                    else None,
                )
                for item in items
            ],
            page=page_meta,
        )

    def get_profile_detail(self, profile_id: str) -> ProfileDetailResponse | None:
        item = self._repository.get_profile(profile_id)
        if item is None:
            return None
        provider = self._repository.get_data_source(item.data_source_id)
        return ProfileDetailResponse(
            id=str(item.id),
            provider=provider.slug if provider else "unknown",
            external_id=item.external_id,
            username=item.username,
            display_name=item.display_name,
            profile_url=item.profile_url,
            location=item.location,
            website_url=item.website_url,
            last_seen_at=item.last_seen_at,
            canonical_person_id=str(item.canonical_link.canonical_person_id)
            if item.canonical_link
            else None,
            bio=item.bio,
            avatar_url=item.avatar_url,
            normalized_payload=item.normalized_payload or {},
        )

    def get_canonical_profile(
        self, canonical_id: str
    ) -> CanonicalProfileResponse | None:
        person = self._repository.get_canonical(canonical_id)
        if person is None:
            return None
        linked_count = self._repository.count_linked_profiles(person.id)
        version_count = self._repository.count_versions(person.id)
        llm_count = self._repository.count_llm_summaries(person.id)
        return CanonicalProfileResponse(
            id=str(person.id),
            display_name=person.canonical_display_name,
            username=person.canonical_username,
            bio=person.canonical_bio,
            location=person.canonical_location,
            website_url=person.canonical_website_url,
            avatar_url=person.primary_avatar_url,
            status=person.status.value,
            linked_profiles=linked_count,
            versions=version_count,
            llm_summaries=llm_count,
        )

    def list_providers(self) -> ProvidersListResponse:
        known = self._repository.list_known_providers()
        if known:
            return ProvidersListResponse(
                items=[
                    ProviderResponse(
                        name=item.name, slug=item.slug, base_url=item.base_url
                    )
                    for item in known
                ]
            )
        pipelines = default_provider_pipelines()
        return ProvidersListResponse(
            items=[
                ProviderResponse(
                    name=pipeline.client.provider.name,
                    slug=pipeline.client.provider.slug,
                    base_url=pipeline.client.provider.base_url,
                )
                for pipeline in pipelines
            ]
        )

    def get_job_status(self, job_id: str) -> JobStatusResponse | None:
        item = self._repository.get_job(job_id)
        if item is None:
            return None
        return JobStatusResponse(
            id=str(item.id),
            job_type=item.job_type,
            job_id=item.job_id,
            status=item.status.value,
            started_at=item.started_at,
            finished_at=item.finished_at,
            duration_ms=item.duration_ms,
            error_message=item.error_message,
            metadata=item.job_metadata or {},
        )


class AdminApiService:
    def __init__(self, repository: AdminReadRepository) -> None:
        self._repository = repository

    def list_ingestion_runs(
        self, *, page: int, size: int, status: str | None
    ) -> PaginatedIngestionRunsResponse:
        query = self._repository.list_ingestion_runs_query(status=status)
        items: list[Any]
        items, page_meta = paginated_query(query=query, page=page, size=size)
        return PaginatedIngestionRunsResponse(
            items=[
                IngestionRunResponse(
                    id=str(item.id),
                    request_id=str(item.request_id) if item.request_id else None,
                    status=item.status.value,
                    trigger_type=item.trigger_type.value,
                    started_at=item.started_at,
                    finished_at=item.finished_at,
                    error_message=item.error_message,
                    run_metadata=item.run_metadata or {},
                )
                for item in items
            ],
            page=page_meta,
        )

    def list_entity_resolution_runs(
        self,
        *,
        page: int,
        size: int,
        status: str | None,
    ) -> PaginatedEntityResolutionRunsResponse:
        query = self._repository.list_entity_resolution_runs_query(status=status)
        items: list[Any]
        items, page_meta = paginated_query(query=query, page=page, size=size)
        return PaginatedEntityResolutionRunsResponse(
            items=[
                EntityResolutionRunResponse(
                    id=str(item.id),
                    ingestion_run_id=str(item.ingestion_run_id)
                    if item.ingestion_run_id
                    else None,
                    status=item.status.value,
                    resolver_version=item.resolver_version,
                    started_at=item.started_at,
                    finished_at=item.finished_at,
                    parameters=item.parameters or {},
                    notes=item.notes,
                )
                for item in items
            ],
            page=page_meta,
        )

    def list_llm_summaries(
        self,
        *,
        page: int,
        size: int,
        model_name: str | None,
    ) -> PaginatedLLMSummariesResponse:
        query = self._repository.list_llm_summaries_query(model_name=model_name)
        items: list[Any]
        items, page_meta = paginated_query(query=query, page=page, size=size)
        return PaginatedLLMSummariesResponse(
            items=[
                LLMSummaryResponse(
                    id=str(item.id),
                    canonical_person_id=str(item.canonical_person_id),
                    entity_resolution_run_id=(
                        str(item.entity_resolution_run_id)
                        if item.entity_resolution_run_id
                        else None
                    ),
                    summary_text=item.summary_text,
                    model_provider=item.model_provider,
                    model_name=item.model_name,
                    prompt_version=item.prompt_version,
                    created_at=item.created_at,
                )
                for item in items
            ],
            page=page_meta,
        )

    def list_pipeline_runs(
        self, *, page: int, size: int
    ) -> PaginatedPipelineRunsResponse:
        sorted_items = self._repository.list_pipeline_runs_grouped()
        total = len(sorted_items)
        offset = (page - 1) * size
        window = sorted_items[offset : offset + size]
        items = [
            PipelineRunResponse(
                request_id=request_id,
                ingestion_run_count=len(runs),
                latest_status=runs[0].status.value,
                latest_started_at=runs[0].started_at,
                latest_finished_at=runs[0].finished_at,
            )
            for request_id, runs in window
        ]
        return PaginatedPipelineRunsResponse(
            items=items, page=pagination_meta(page=page, size=size, total=total)
        )

    def list_admin_errors(
        self, *, page: int, size: int
    ) -> PaginatedAdminErrorsResponse:
        job_errors = [
            AdminErrorResponse(
                source="job_event",
                id=str(item.id),
                status=item.status.value,
                error_message=item.error_message or "Unknown job error",
                created_at=item.created_at,
            )
            for item in self._repository.list_job_error_events()
        ]
        ingestion_errors = [
            AdminErrorResponse(
                source="ingestion_run",
                id=str(item.id),
                status=item.status.value,
                error_message=item.error_message or "Unknown ingestion error",
                created_at=item.created_at,
            )
            for item in self._repository.list_ingestion_error_runs()
        ]
        audit_error_events = [
            AdminErrorResponse(
                source="audit_event",
                id=str(item.id),
                status="recorded",
                error_message=item.event_type,
                created_at=item.created_at,
            )
            for item in self._repository.list_audit_error_events()
        ]
        combined = sorted(
            [*job_errors, *ingestion_errors, *audit_error_events],
            key=lambda item: item.created_at or 0,
            reverse=True,
        )
        total = len(combined)
        offset = (page - 1) * size
        window = combined[offset : offset + size]
        return PaginatedAdminErrorsResponse(
            items=window, page=pagination_meta(page=page, size=size, total=total)
        )
