"""Shared API dependencies and helpers."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.api.repository import AdminReadRepository, ProfilesReadRepository
from app.api.service import AdminApiService, ProfilesApiService
from app.pipeline.orchestrator import IdentityPipelineOrchestrator


def get_pipeline_orchestrator() -> IdentityPipelineOrchestrator:
    return IdentityPipelineOrchestrator()


def get_profiles_repository(db: Session = Depends(get_db)) -> ProfilesReadRepository:
    return ProfilesReadRepository(db)


def get_admin_repository(db: Session = Depends(get_db)) -> AdminReadRepository:
    return AdminReadRepository(db)


def get_profiles_api_service(
    repository: ProfilesReadRepository = Depends(get_profiles_repository),
) -> ProfilesApiService:
    return ProfilesApiService(repository)


def get_admin_api_service(
    repository: AdminReadRepository = Depends(get_admin_repository),
) -> AdminApiService:
    return AdminApiService(repository)


def get_session(db: Session = Depends(get_db)) -> Session:
    return db
