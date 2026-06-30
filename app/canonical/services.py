"""Application service for canonical profile building and persistence."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Sequence

from sqlalchemy.orm import Session

from app.canonical.builder import CanonicalProfileBuilder
from app.canonical.exceptions import CanonicalProfileNotFoundError
from app.canonical.models import CanonicalBuildResult
from app.canonical.repository import CanonicalProfileRepository
from app.database.db import SessionLocal, get_engine
from app.database.models import ExternalProfile

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], Session]


class CanonicalProfileService:
    """Coordinates canonical profile building after MATCH decisions."""

    def __init__(
        self,
        *,
        builder: CanonicalProfileBuilder | None = None,
        repository: CanonicalProfileRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self.builder = builder or CanonicalProfileBuilder()
        self.repository = repository or CanonicalProfileRepository()
        self._uses_default_session_factory = session_factory is None
        self.session_factory = session_factory or SessionLocal

    def build_from_profile_ids(
        self,
        profile_ids: Sequence[uuid.UUID],
        *,
        entity_resolution_run_id: uuid.UUID | None = None,
        entity_resolution_candidate_id: uuid.UUID | None = None,
    ) -> CanonicalBuildResult:
        """Build and persist canonical data from matched profile ids."""

        requested = list(dict.fromkeys(profile_ids))
        with self._new_session() as session:
            with session.begin():
                profiles = self.repository.load_external_profiles(session, requested)
                self._validate_profiles(requested=requested, loaded=profiles)
                draft = self.builder.build(profiles)
                canonical_person, version = self.repository.persist_canonical_profile(
                    session,
                    draft=draft,
                    external_profiles=profiles,
                    entity_resolution_run_id=entity_resolution_run_id,
                    entity_resolution_candidate_id=entity_resolution_candidate_id,
                )

        result = CanonicalBuildResult(
            canonical_person_id=str(canonical_person.id),
            display_name=draft.display_name,
            confidence=round(draft.overall_confidence),
            merged_from=draft.merged_from,
            version_number=version.version_number,
        )
        logger.info(
            "canonical_profile_built",
            extra={
                "canonical_person_id": str(canonical_person.id),
                "profile_count": len(requested),
                "providers": draft.merged_from,
                "version_number": version.version_number,
                "confidence": result.confidence,
            },
        )
        return result

    def build_from_profiles(
        self,
        profiles: Sequence[ExternalProfile],
        *,
        session: Session,
        entity_resolution_run_id: uuid.UUID | None = None,
        entity_resolution_candidate_id: uuid.UUID | None = None,
    ) -> CanonicalBuildResult:
        """Build and persist canonical data from in-memory profile objects."""

        draft = self.builder.build(list(profiles))
        canonical_person, version = self.repository.persist_canonical_profile(
            session,
            draft=draft,
            external_profiles=list(profiles),
            entity_resolution_run_id=entity_resolution_run_id,
            entity_resolution_candidate_id=entity_resolution_candidate_id,
        )
        return CanonicalBuildResult(
            canonical_person_id=str(canonical_person.id),
            display_name=draft.display_name,
            confidence=round(draft.overall_confidence),
            merged_from=draft.merged_from,
            version_number=version.version_number,
        )

    def _validate_profiles(
        self, *, requested: list[uuid.UUID], loaded: list[ExternalProfile]
    ) -> None:
        loaded_ids = {profile.id for profile in loaded}
        missing = [
            profile_id for profile_id in requested if profile_id not in loaded_ids
        ]
        if missing:
            raise CanonicalProfileNotFoundError(
                "One or more external profiles do not exist: "
                + ", ".join(str(profile_id) for profile_id in missing)
            )

    def _new_session(self) -> Session:
        if self._uses_default_session_factory:
            get_engine()
        return self.session_factory()
