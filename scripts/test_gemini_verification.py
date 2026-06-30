"""Smoke test for Gemini verification using existing Supabase profiles."""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import asdict, dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database.db import SessionLocal, get_engine
from app.database.models import CanonicalPersonProfile, ExternalProfile, LLMSummary
from app.entity_resolution.models import (
    ResolutionDecisionValue,
    ResolutionResult,
    SignalResult,
)
from app.llm.exceptions import LLMVerificationError
from app.llm.service import GeminiVerificationService

MIN_PROFILES = 2
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SelectedPair:
    left_profile_id: str
    right_profile_id: str
    left_provider: str
    right_provider: str
    left_username: str | None
    right_username: str | None
    selection_strategy: str


def main() -> None:
    logging.getLogger("app.llm.service").setLevel(logging.CRITICAL)
    logging.getLogger("app.llm.client").setLevel(logging.CRITICAL)

    get_engine()
    service = GeminiVerificationService()

    with SessionLocal() as session:
        left, right, strategy = _select_profile_pair(session)
        before_count = _llm_summary_count(session)
        left_provider = (
            left.data_source.slug if left.data_source is not None else "unknown"
        )
        right_provider = (
            right.data_source.slug if right.data_source is not None else "unknown"
        )

    resolver_result = _review_resolution_result(left.id, right.id)
    verification_error: str | None = None
    verification_payload: dict[str, object] | None = None
    try:
        verification = service.verify(resolver_result)
        verification_payload = verification.model_dump(mode="json")
    except LLMVerificationError as exc:
        verification = None
        verification_error = f"{type(exc).__name__}: {exc}"

    with SessionLocal() as session:
        after_count = _llm_summary_count(session)
        if verification is not None:
            persistence_check = _verify_persistence(
                session=session,
                verification=verification,
                before_count=before_count,
                after_count=after_count,
            )
        else:
            persistence_check = {
                "llm_summaries_before": before_count,
                "llm_summaries_after": after_count,
                "expected_increase": 0,
                "actual_increase": after_count - before_count,
                "checks_passed": ["gemini_service_invocation_failed"],
            }

    output = {
        "selected_pair": asdict(
            SelectedPair(
                left_profile_id=str(left.id),
                right_profile_id=str(right.id),
                left_provider=left_provider,
                right_provider=right_provider,
                left_username=left.username,
                right_username=right.username,
                selection_strategy=strategy,
            )
        ),
        "resolver_result_input": {
            "decision": resolver_result.decision.value,
            "confidence": resolver_result.confidence,
            "left_profile_id": str(resolver_result.left_profile_id),
            "right_profile_id": str(resolver_result.right_profile_id),
            "signals": [
                {
                    "type": signal.type,
                    "matched": signal.matched,
                    "score": signal.score,
                    "reason": signal.reason,
                    "metadata": signal.metadata,
                }
                for signal in resolver_result.signals
            ],
        },
        "verification_result": verification_payload,
        "verification_error": verification_error,
        "persistence_check": persistence_check,
    }
    logger.info(
        "gemini_verification_result\n%s", json.dumps(output, indent=2, sort_keys=True)
    )


def _review_resolution_result(
    left_profile_id: uuid.UUID, right_profile_id: uuid.UUID
) -> ResolutionResult:
    """Build a REVIEW-band resolver result for Gemini verification."""

    signals = [
        SignalResult(
            type="display_name_similarity",
            matched=True,
            score=35.0,
            reason="Display names are similar with minor variations.",
            metadata={"match_type": "fuzzy"},
        ),
        SignalResult(
            type="website_similarity",
            matched=False,
            score=-8.0,
            reason="Website fields differ across sources.",
            metadata={"left": "present", "right": "missing_or_different"},
        ),
        SignalResult(
            type="location_similarity",
            matched=True,
            score=20.0,
            reason="Location appears consistent at city/country level.",
            metadata={"granularity": "city_country"},
        ),
        SignalResult(
            type="tech_stack_overlap",
            matched=True,
            score=26.0,
            reason="Strong overlap in languages and tags.",
            metadata={"overlap_count": 6},
        ),
    ]
    return ResolutionResult(
        left_profile_id=left_profile_id,
        right_profile_id=right_profile_id,
        confidence=73.0,
        decision=ResolutionDecisionValue.REVIEW,
        signals=signals,
        reason="Borderline match in review band, requires secondary verification.",
        deterministic=False,
    )


def _select_profile_pair(
    session: Session,
) -> tuple[ExternalProfile, ExternalProfile, str]:
    """Select two usable profiles, preferring same-canonical pairs."""

    pair = _pair_from_existing_canonical(session)
    if pair is not None:
        return pair[0], pair[1], "existing_canonical_pair"

    pair = _pair_from_shared_username(session)
    if pair is not None:
        return pair[0], pair[1], "shared_username"

    pair = _pair_from_recent_profiles(session)
    if pair is not None:
        return pair[0], pair[1], "recent_profiles"

    raise RuntimeError(
        "Could not find two external profiles for Gemini verification smoke test."
    )


def _pair_from_existing_canonical(
    session: Session,
) -> tuple[ExternalProfile, ExternalProfile] | None:
    rows = session.execute(
        select(
            CanonicalPersonProfile.canonical_person_id,
            func.count(CanonicalPersonProfile.id).label("cnt"),
        )
        .group_by(CanonicalPersonProfile.canonical_person_id)
        .having(func.count(CanonicalPersonProfile.id) >= MIN_PROFILES)
        .order_by(func.count(CanonicalPersonProfile.id).desc())
    )
    for canonical_person_id, _count in rows:
        profile_ids = list(
            session.scalars(
                select(CanonicalPersonProfile.external_profile_id)
                .where(
                    CanonicalPersonProfile.canonical_person_id == canonical_person_id
                )
                .limit(2)
            )
        )
        profiles = _load_profiles_by_ids(session, profile_ids)
        if len(profiles) >= 2:
            return profiles[0], profiles[1]
    return None


def _pair_from_shared_username(
    session: Session,
) -> tuple[ExternalProfile, ExternalProfile] | None:
    rows = session.execute(
        select(
            func.lower(ExternalProfile.username).label("username_key"),
            func.count(ExternalProfile.id).label("cnt"),
        )
        .where(ExternalProfile.username.is_not(None), ExternalProfile.username != "")
        .group_by(func.lower(ExternalProfile.username))
        .having(func.count(ExternalProfile.id) >= MIN_PROFILES)
        .order_by(func.count(ExternalProfile.id).desc())
    )
    for row in rows:
        profiles = list(
            session.scalars(
                select(ExternalProfile)
                .where(func.lower(ExternalProfile.username) == row.username_key)
                .options(
                    selectinload(ExternalProfile.data_source),
                    selectinload(ExternalProfile.canonical_link),
                )
                .order_by(ExternalProfile.last_seen_at.desc())
                .limit(2)
            )
        )
        if len(profiles) >= 2:
            return profiles[0], profiles[1]
    return None


def _pair_from_recent_profiles(
    session: Session,
) -> tuple[ExternalProfile, ExternalProfile] | None:
    profiles = list(
        session.scalars(
            select(ExternalProfile)
            .options(
                selectinload(ExternalProfile.data_source),
                selectinload(ExternalProfile.canonical_link),
            )
            .order_by(ExternalProfile.last_seen_at.desc())
            .limit(2)
        )
    )
    if len(profiles) >= 2:
        return profiles[0], profiles[1]
    return None


def _load_profiles_by_ids(
    session: Session, profile_ids: list[uuid.UUID]
) -> list[ExternalProfile]:
    if not profile_ids:
        return []
    return list(
        session.scalars(
            select(ExternalProfile)
            .where(ExternalProfile.id.in_(profile_ids))
            .options(
                selectinload(ExternalProfile.data_source),
                selectinload(ExternalProfile.canonical_link),
            )
            .order_by(ExternalProfile.last_seen_at.desc())
        )
    )


def _llm_summary_count(session: Session) -> int:
    return int(session.scalar(select(func.count(LLMSummary.id))) or 0)


def _verify_persistence(
    *,
    session: Session,
    verification,
    before_count: int,
    after_count: int,
) -> dict[str, object]:
    if verification.persisted:
        expected_increase = 1
    else:
        expected_increase = 0
    actual_increase = after_count - before_count
    if actual_increase != expected_increase:
        raise AssertionError(
            "llm_summaries verification failed: expected increase "
            f"{expected_increase}, got {actual_increase}"
        )

    llm_summary_exists = False
    if verification.llm_summary_id:
        llm_summary_exists = (
            session.get(LLMSummary, uuid.UUID(verification.llm_summary_id)) is not None
        )
        if not llm_summary_exists:
            raise AssertionError(
                "llm_summaries verification failed: returned llm_summary_id does not exist"
            )

    return {
        "llm_summaries_before": before_count,
        "llm_summaries_after": after_count,
        "expected_increase": expected_increase,
        "actual_increase": actual_increase,
        "llm_summary_id_exists": llm_summary_exists,
        "checks_passed": ["gemini_service_invocation", "llm_summaries_persistence"],
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
