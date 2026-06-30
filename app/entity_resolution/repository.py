"""Persistence layer for entity resolution evidence."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.orm import Session, selectinload

from app.database.enums import CandidateType, ResolutionDecision, ResolutionRunStatus
from app.database.models import (
    EntityResolutionCandidate,
    EntityResolutionRun,
    EntityResolutionSignal,
    ExternalProfile,
)
from app.entity_resolution.models import (
    ResolutionDecisionValue,
    ResolutionResult,
    SignalResult,
)


class EntityResolutionRepository:
    """DB-only operations for resolution runs, decisions, and signals."""

    def get_profile(
        self, session: Session, profile_id: uuid.UUID
    ) -> ExternalProfile | None:
        return session.get(
            ExternalProfile,
            profile_id,
            options=[selectinload(ExternalProfile.attributes)],
        )

    def create_run(
        self,
        session: Session,
        *,
        resolver_version: str,
        ingestion_run_id: uuid.UUID | None = None,
        parameters: dict | None = None,
    ) -> EntityResolutionRun:
        run = EntityResolutionRun(
            ingestion_run_id=ingestion_run_id,
            resolver_version=resolver_version,
            status=ResolutionRunStatus.RUNNING,
            started_at=datetime.now(UTC),
            parameters=parameters or {},
        )
        session.add(run)
        session.flush()
        return run

    def mark_run_succeeded(self, session: Session, run: EntityResolutionRun) -> None:
        run.status = ResolutionRunStatus.SUCCEEDED
        run.finished_at = datetime.now(UTC)

    def mark_run_failed(
        self, session: Session, run: EntityResolutionRun, error: str
    ) -> None:
        run.status = ResolutionRunStatus.FAILED
        run.finished_at = datetime.now(UTC)
        run.notes = error[:2000]

    def persist_result(
        self,
        session: Session,
        *,
        run: EntityResolutionRun,
        result: ResolutionResult,
    ) -> ResolutionResult:
        candidate = EntityResolutionCandidate(
            entity_resolution_run_id=run.id,
            candidate_type=CandidateType.PROFILE_TO_PROFILE,
            left_external_profile_id=result.left_profile_id,
            right_external_profile_id=result.right_profile_id,
            overall_score=self._score_to_decimal(result.confidence),
            decision=self._decision_to_db(result.decision),
            explanation=result.reason,
            decision_metadata={
                "confidence": result.confidence,
                "decision": result.decision.value,
                "deterministic": result.deterministic,
            },
        )
        session.add(candidate)
        session.flush()

        for signal in result.signals:
            session.add(
                EntityResolutionSignal(
                    candidate_id=candidate.id,
                    signal_type=signal.type,
                    signal_value=signal.metadata,
                    signal_score=self._signal_score(signal),
                    weight=Decimal(str(signal.score)),
                    explanation=signal.reason,
                    signal_metadata={
                        "matched": signal.matched,
                        "signed_score": signal.score,
                        "score_domain": "0_to_100_signed",
                    },
                )
            )
        session.flush()
        return ResolutionResult(
            left_profile_id=result.left_profile_id,
            right_profile_id=result.right_profile_id,
            confidence=result.confidence,
            decision=result.decision,
            signals=result.signals,
            reason=result.reason,
            deterministic=result.deterministic,
            entity_resolution_run_id=run.id,
            entity_resolution_candidate_id=candidate.id,
        )

    def _decision_to_db(self, decision: ResolutionDecisionValue) -> ResolutionDecision:
        if decision == ResolutionDecisionValue.MATCH:
            return ResolutionDecision.MATCH
        if decision == ResolutionDecisionValue.REVIEW:
            return ResolutionDecision.NEEDS_REVIEW
        return ResolutionDecision.NO_MATCH

    def _score_to_decimal(self, score: float) -> Decimal:
        return Decimal(str(max(0.0, min(100.0, score)) / 100)).quantize(
            Decimal("0.0001")
        )

    def _signal_score(self, signal: SignalResult) -> Decimal:
        return Decimal(str(min(100.0, abs(signal.score)) / 100)).quantize(
            Decimal("0.0001")
        )
