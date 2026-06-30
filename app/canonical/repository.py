"""Repository layer for canonical person persistence and versioning."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.canonical.exceptions import CanonicalLinkConflictError
from app.canonical.models import CanonicalProfileDraft
from app.database.enums import CanonicalPersonStatus, LinkActorType, LinkStatus
from app.database.models import (
    CanonicalPerson,
    CanonicalPersonProfile,
    CanonicalPersonVersion,
    EntityResolutionCandidate,
    ExternalProfile,
)


class CanonicalProfileRepository:
    """Encapsulates all canonical profile database writes and reads."""

    def load_external_profiles(
        self, session: Session, profile_ids: list[uuid.UUID]
    ) -> list[ExternalProfile]:
        if not profile_ids:
            return []
        query = (
            select(ExternalProfile)
            .where(ExternalProfile.id.in_(profile_ids))
            .options(
                selectinload(ExternalProfile.data_source),
                selectinload(ExternalProfile.attributes),
                selectinload(ExternalProfile.canonical_link),
            )
        )
        return list(session.scalars(query))

    def persist_canonical_profile(
        self,
        session: Session,
        *,
        draft: CanonicalProfileDraft,
        external_profiles: list[ExternalProfile],
        entity_resolution_run_id: uuid.UUID | None = None,
        entity_resolution_candidate_id: uuid.UUID | None = None,
    ) -> tuple[CanonicalPerson, CanonicalPersonVersion]:
        canonical_person = self._get_or_create_canonical_person(
            session, draft=draft, profiles=external_profiles
        )
        self._apply_draft(canonical_person, draft)
        session.flush()

        self._link_profiles(
            session,
            canonical_person_id=canonical_person.id,
            external_profiles=external_profiles,
            entity_resolution_candidate_id=entity_resolution_candidate_id,
        )
        self._attach_candidate_if_present(
            session,
            canonical_person_id=canonical_person.id,
            candidate_id=entity_resolution_candidate_id,
        )

        version = self._create_version(
            session,
            canonical_person_id=canonical_person.id,
            draft=draft,
            entity_resolution_run_id=entity_resolution_run_id,
        )
        session.flush()
        return canonical_person, version

    def _get_or_create_canonical_person(
        self,
        session: Session,
        *,
        draft: CanonicalProfileDraft,
        profiles: list[ExternalProfile],
    ) -> CanonicalPerson:
        existing_ids = {
            profile.canonical_link.canonical_person_id
            for profile in profiles
            if profile.canonical_link is not None
            and profile.canonical_link.canonical_person_id is not None
        }

        if len(existing_ids) > 1:
            raise CanonicalLinkConflictError(
                "Matched profiles are linked to different canonical people; manual reconciliation required."
            )

        if existing_ids:
            existing_id = existing_ids.pop()
            person = session.get(CanonicalPerson, existing_id)
            if person is not None:
                return person

        person = CanonicalPerson(
            canonical_display_name=draft.display_name,
            canonical_username=draft.username,
            canonical_bio=draft.bio,
            canonical_location=draft.location,
            canonical_website_url=draft.website_url,
            primary_avatar_url=draft.avatar_url,
            status=CanonicalPersonStatus.ACTIVE,
        )
        session.add(person)
        session.flush()
        return person

    def _apply_draft(
        self, person: CanonicalPerson, draft: CanonicalProfileDraft
    ) -> None:
        person.canonical_display_name = draft.display_name
        person.canonical_username = draft.username
        person.canonical_bio = draft.bio
        person.canonical_location = draft.location
        person.canonical_website_url = draft.website_url
        person.primary_avatar_url = draft.avatar_url
        person.status = CanonicalPersonStatus.ACTIVE

    def _link_profiles(
        self,
        session: Session,
        *,
        canonical_person_id: uuid.UUID,
        external_profiles: list[ExternalProfile],
        entity_resolution_candidate_id: uuid.UUID | None,
    ) -> None:
        for profile in external_profiles:
            link = profile.canonical_link
            if link is None:
                session.add(
                    CanonicalPersonProfile(
                        canonical_person_id=canonical_person_id,
                        external_profile_id=profile.id,
                        link_status=LinkStatus.ACTIVE,
                        linked_by=LinkActorType.SYSTEM,
                        entity_resolution_decision_id=entity_resolution_candidate_id,
                        notes="Auto-linked by canonical profile builder",
                    )
                )
                continue

            if link.canonical_person_id != canonical_person_id:
                raise CanonicalLinkConflictError(
                    f"External profile {profile.id} is already linked to another canonical person."
                )

            link.link_status = LinkStatus.ACTIVE
            link.linked_by = LinkActorType.SYSTEM
            if entity_resolution_candidate_id is not None:
                link.entity_resolution_decision_id = entity_resolution_candidate_id

    def _attach_candidate_if_present(
        self,
        session: Session,
        *,
        canonical_person_id: uuid.UUID,
        candidate_id: uuid.UUID | None,
    ) -> None:
        if candidate_id is None:
            return
        candidate = session.get(EntityResolutionCandidate, candidate_id)
        if candidate is not None:
            candidate.canonical_person_id = canonical_person_id

    def _create_version(
        self,
        session: Session,
        *,
        canonical_person_id: uuid.UUID,
        draft: CanonicalProfileDraft,
        entity_resolution_run_id: uuid.UUID | None,
    ) -> CanonicalPersonVersion:
        last_version = session.scalar(
            select(func.max(CanonicalPersonVersion.version_number)).where(
                CanonicalPersonVersion.canonical_person_id == canonical_person_id
            )
        )
        next_version = (last_version or 0) + 1
        version = CanonicalPersonVersion(
            canonical_person_id=canonical_person_id,
            version_number=next_version,
            snapshot=draft.snapshot_payload(),
            created_by_run_id=entity_resolution_run_id,
        )
        session.add(version)
        return version
