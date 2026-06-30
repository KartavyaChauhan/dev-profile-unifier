"""Application service for entity resolution workflows."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.database.db import SessionLocal, get_engine
from app.entity_resolution.candidate_discovery import CandidateDiscoveryService
from app.entity_resolution.exceptions import ProfileNotFoundError
from app.entity_resolution.models import ResolutionResult
from app.entity_resolution.profile_adapter import to_resolvable_profile
from app.entity_resolution.repository import EntityResolutionRepository
from app.entity_resolution.resolver import EntityResolver

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], Session]


class EntityResolutionService:
    """Coordinates candidate discovery, pairwise resolution, and persistence."""

    def __init__(
        self,
        *,
        resolver: EntityResolver | None = None,
        repository: EntityResolutionRepository | None = None,
        candidate_discovery: CandidateDiscoveryService | None = None,
        session_factory: SessionFactory | None = None,
        resolver_version: str = "entity-resolution-v1",
    ) -> None:
        self.resolver = resolver or EntityResolver()
        self.repository = repository or EntityResolutionRepository()
        self.candidate_discovery = candidate_discovery or CandidateDiscoveryService()
        self._uses_default_session_factory = session_factory is None
        self.session_factory = session_factory or SessionLocal
        self.resolver_version = resolver_version

    def resolve_profile(self, profile_id: uuid.UUID) -> list[ResolutionResult]:
        """Discover candidates for one profile, resolve each pair, and persist evidence."""

        with self._new_session() as session:
            with session.begin():
                source = self.repository.get_profile(session, profile_id)
                if source is None:
                    raise ProfileNotFoundError(
                        f"External profile does not exist: {profile_id}"
                    )
                candidates = self.candidate_discovery.discover(session, profile_id)
                run = self.repository.create_run(
                    session,
                    resolver_version=self.resolver_version,
                    parameters={
                        "source_profile_id": str(profile_id),
                        "candidate_count": len(candidates),
                    },
                )
                results: list[ResolutionResult] = []
                try:
                    left_profile = to_resolvable_profile(source)
                    for candidate in candidates:
                        right_profile = to_resolvable_profile(candidate)
                        result = self.resolver.resolve_pair(left_profile, right_profile)
                        results.append(
                            self.repository.persist_result(
                                session, run=run, result=result
                            )
                        )
                    self.repository.mark_run_succeeded(session, run)
                except Exception as exc:
                    self.repository.mark_run_failed(session, run, str(exc))
                    raise
        logger.info(
            "entity_resolution_profile_completed",
            extra={"profile_id": str(profile_id), "candidate_count": len(results)},
        )
        return results

    def resolve_pair(
        self, left_profile_id: uuid.UUID, right_profile_id: uuid.UUID
    ) -> ResolutionResult:
        """Resolve and persist one explicit pairwise comparison."""

        with self._new_session() as session:
            with session.begin():
                left = self.repository.get_profile(session, left_profile_id)
                right = self.repository.get_profile(session, right_profile_id)
                if left is None:
                    raise ProfileNotFoundError(
                        f"External profile does not exist: {left_profile_id}"
                    )
                if right is None:
                    raise ProfileNotFoundError(
                        f"External profile does not exist: {right_profile_id}"
                    )
                run = self.repository.create_run(
                    session,
                    resolver_version=self.resolver_version,
                    parameters={
                        "left_profile_id": str(left_profile_id),
                        "right_profile_id": str(right_profile_id),
                    },
                )
                try:
                    result = self.resolver.resolve_pair(
                        to_resolvable_profile(left), to_resolvable_profile(right)
                    )
                    persisted = self.repository.persist_result(
                        session, run=run, result=result
                    )
                    self.repository.mark_run_succeeded(session, run)
                except Exception as exc:
                    self.repository.mark_run_failed(session, run, str(exc))
                    raise
        return persisted

    def _new_session(self) -> Session:
        if self._uses_default_session_factory:
            get_engine()
        return self.session_factory()
