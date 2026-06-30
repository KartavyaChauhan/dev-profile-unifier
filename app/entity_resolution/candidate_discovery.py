"""Lightweight candidate discovery for entity resolution."""

from __future__ import annotations

import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.database.models import ExternalProfile
from app.entity_resolution.profile_adapter import to_resolvable_profile


class CandidateDiscoveryService:
    """Find plausible candidates without scanning every profile."""

    def __init__(self, *, max_candidates: int = 25) -> None:
        self.max_candidates = max_candidates

    def discover(
        self, session: Session, profile_id: uuid.UUID
    ) -> list[ExternalProfile]:
        source = session.get(
            ExternalProfile,
            profile_id,
            options=[selectinload(ExternalProfile.attributes)],
        )
        if source is None:
            return []

        profile = to_resolvable_profile(source)
        conditions = [ExternalProfile.id != profile_id]
        signals = []
        if profile.username:
            signals.append(ExternalProfile.username == profile.username)
        if profile.website:
            signals.append(ExternalProfile.website_url == profile.website)
        if profile.display_name:
            signals.append(ExternalProfile.display_name == profile.display_name)
        if profile.location:
            signals.append(ExternalProfile.location == profile.location)
        if profile.github_url:
            signals.append(ExternalProfile.profile_url == profile.github_url)

        if not signals:
            return []

        statement = (
            select(ExternalProfile)
            .options(selectinload(ExternalProfile.attributes))
            .where(*conditions)
            .where(or_(*signals))
            .limit(self.max_candidates)
        )
        return list(session.scalars(statement).unique())
