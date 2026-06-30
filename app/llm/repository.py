"""Repository layer for Gemini verification persistence and profile loading."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models import LLMSummary, ExternalProfile
from app.llm.schemas import SummaryPersistRequest


class LLMVerificationRepository:
    """DB-only operations used by Gemini verification service."""

    def get_profiles(
        self,
        session: Session,
        *,
        left_profile_id: uuid.UUID,
        right_profile_id: uuid.UUID,
    ) -> tuple[ExternalProfile | None, ExternalProfile | None]:
        query = (
            select(ExternalProfile)
            .where(ExternalProfile.id.in_([left_profile_id, right_profile_id]))
            .options(
                selectinload(ExternalProfile.data_source),
                selectinload(ExternalProfile.attributes),
                selectinload(ExternalProfile.canonical_link),
            )
        )
        profiles = {profile.id: profile for profile in session.scalars(query)}
        return profiles.get(left_profile_id), profiles.get(right_profile_id)

    def infer_canonical_person_id(
        self,
        *,
        left_profile: ExternalProfile,
        right_profile: ExternalProfile,
    ) -> uuid.UUID | None:
        left_id = (
            left_profile.canonical_link.canonical_person_id
            if left_profile.canonical_link
            else None
        )
        right_id = (
            right_profile.canonical_link.canonical_person_id
            if right_profile.canonical_link
            else None
        )
        if left_id and right_id and left_id != right_id:
            return None
        return left_id or right_id

    def create_llm_summary(
        self, session: Session, *, request: SummaryPersistRequest
    ) -> LLMSummary:
        summary = LLMSummary(
            canonical_person_id=request.canonical_person_id,
            entity_resolution_run_id=request.entity_resolution_run_id,
            summary_text=request.summary_text,
            model_provider=request.model_provider,
            model_name=request.model_name,
            prompt_version=request.prompt_version,
            input_snapshot=request.input_snapshot,
        )
        session.add(summary)
        session.flush()
        return summary
