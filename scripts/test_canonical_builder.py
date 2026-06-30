"""Smoke test for canonical profile building against existing Supabase data."""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import asdict, dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.canonical.services import CanonicalProfileService
from app.database.db import SessionLocal, get_engine
from app.database.models import (
    CanonicalPerson,
    CanonicalPersonProfile,
    CanonicalPersonVersion,
    ExternalProfile,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SelectedProfile:
    id: str
    provider: str
    username: str | None
    display_name: str | None
    website_url: str | None


@dataclass(frozen=True)
class CanonicalRunSummary:
    canonical_person_id: str
    display_name: str | None
    merged_from: list[str]
    confidence: int
    version_number: int


MIN_PROFILES = 2
MAX_PROFILES = 4


def main() -> None:
    get_engine()
    service = CanonicalProfileService()

    with SessionLocal() as session:
        profiles = _select_profiles(session)
        if len(profiles) < MIN_PROFILES:
            raise RuntimeError(
                "Need at least 2 external profiles with a shared username in Supabase to run this smoke test."
            )

        profile_ids = [profile.id for profile in profiles]
        selected_profile_json = [_to_selected_profile(profile) for profile in profiles]
        before_counts = _global_counts(session)
        before_versions_by_person = _versions_by_person(session)

    run1 = service.build_from_profile_ids(profile_ids)
    run2 = service.build_from_profile_ids(profile_ids)

    with SessionLocal() as session:
        after_counts = _global_counts(session)
        verification = _verify_persistence(
            session=session,
            profile_ids=profile_ids,
            run1=run1,
            run2=run2,
            before_counts=before_counts,
            after_counts=after_counts,
            before_versions_by_person=before_versions_by_person,
        )

    output = {
        "selected_profiles": selected_profile_json,
        "run_1": _run_json(run1),
        "run_2": _run_json(run2),
        "verification": verification,
    }
    logger.info(
        "canonical_builder_result\n%s", json.dumps(output, indent=2, sort_keys=True)
    )


def _select_profiles(session: Session) -> list[ExternalProfile]:
    profiles_from_existing_canonical = _select_from_existing_canonical(session)
    if profiles_from_existing_canonical:
        return profiles_from_existing_canonical

    profiles_by_username = _select_by_text_group(
        session,
        key_expr=func.lower(ExternalProfile.username),
        not_empty_filter=(
            ExternalProfile.username.is_not(None),
            ExternalProfile.username != "",
        ),
    )
    if profiles_by_username:
        return profiles_by_username

    profiles_by_website = _select_by_text_group(
        session,
        key_expr=func.lower(ExternalProfile.website_url),
        not_empty_filter=(
            ExternalProfile.website_url.is_not(None),
            ExternalProfile.website_url != "",
        ),
    )
    if profiles_by_website:
        return profiles_by_website

    profiles_by_display_name = _select_by_text_group(
        session,
        key_expr=func.lower(ExternalProfile.display_name),
        not_empty_filter=(
            ExternalProfile.display_name.is_not(None),
            ExternalProfile.display_name != "",
        ),
    )
    if profiles_by_display_name:
        return profiles_by_display_name

    recent_unlinked = _select_recent_unlinked_profiles(session)
    if recent_unlinked:
        return recent_unlinked

    raise RuntimeError(
        "Could not find a 2-4 profile set suitable for canonical smoke testing. "
        "Tried existing canonical links, shared username, shared website, shared display name, and recent unlinked profiles."
    )


def _select_from_existing_canonical(session: Session) -> list[ExternalProfile] | None:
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
                .limit(MAX_PROFILES)
            )
        )
        profiles = _load_profiles_by_ids(session, profile_ids)
        if len(profiles) >= MIN_PROFILES and _has_no_conflicting_links(profiles):
            return profiles
    return None


def _select_by_text_group(
    session: Session,
    *,
    key_expr,
    not_empty_filter: tuple,
) -> list[ExternalProfile] | None:
    username_groups = list(
        session.execute(
            select(
                key_expr.label("group_key"), func.count(ExternalProfile.id).label("cnt")
            )
            .where(*not_empty_filter)
            .group_by(key_expr)
            .having(func.count(ExternalProfile.id) >= MIN_PROFILES)
            .order_by(func.count(ExternalProfile.id).desc())
        )
    )

    for row in username_groups:
        group_key = row.group_key
        profiles = list(
            session.scalars(
                select(ExternalProfile)
                .where(key_expr == group_key)
                .options(
                    selectinload(ExternalProfile.data_source),
                    selectinload(ExternalProfile.canonical_link),
                )
                .order_by(ExternalProfile.last_seen_at.desc())
                .limit(MAX_PROFILES)
            )
        )
        if len(profiles) < MIN_PROFILES:
            continue
        if _has_no_conflicting_links(profiles):
            return profiles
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


def _has_no_conflicting_links(profiles: list[ExternalProfile]) -> bool:
    existing_canonical_ids = {
        profile.canonical_link.canonical_person_id
        for profile in profiles
        if profile.canonical_link is not None
        and profile.canonical_link.canonical_person_id is not None
    }
    return len(existing_canonical_ids) <= 1


def _select_recent_unlinked_profiles(session: Session) -> list[ExternalProfile] | None:
    profiles = list(
        session.scalars(
            select(ExternalProfile)
            .where(~ExternalProfile.canonical_link.has())
            .options(
                selectinload(ExternalProfile.data_source),
                selectinload(ExternalProfile.canonical_link),
            )
            .order_by(ExternalProfile.last_seen_at.desc())
            .limit(MAX_PROFILES)
        )
    )
    if len(profiles) >= MIN_PROFILES and _has_no_conflicting_links(profiles):
        return profiles
    return None


def _to_selected_profile(profile: ExternalProfile) -> dict[str, str | None]:
    provider = (
        profile.data_source.slug if profile.data_source is not None else "unknown"
    )
    return asdict(
        SelectedProfile(
            id=str(profile.id),
            provider=provider,
            username=profile.username,
            display_name=profile.display_name,
            website_url=profile.website_url,
        )
    )


def _run_json(result) -> dict[str, str | int | list[str] | None]:
    summary = CanonicalRunSummary(
        canonical_person_id=result.canonical_person_id,
        display_name=result.display_name,
        merged_from=result.merged_from,
        confidence=result.confidence,
        version_number=result.version_number,
    )
    return asdict(summary)


def _global_counts(session: Session) -> dict[str, int]:
    return {
        "canonical_people": session.scalar(select(func.count(CanonicalPerson.id))) or 0,
        "canonical_person_profiles": session.scalar(
            select(func.count(CanonicalPersonProfile.id))
        )
        or 0,
        "canonical_person_versions": session.scalar(
            select(func.count(CanonicalPersonVersion.id))
        )
        or 0,
    }


def _versions_by_person(session: Session) -> dict[str, int]:
    rows = session.execute(
        select(
            CanonicalPersonVersion.canonical_person_id,
            func.max(CanonicalPersonVersion.version_number),
        ).group_by(CanonicalPersonVersion.canonical_person_id)
    )
    return {
        str(person_id): int(max_version)
        for person_id, max_version in rows
        if person_id is not None and max_version is not None
    }


def _verify_persistence(
    *,
    session: Session,
    profile_ids: list[uuid.UUID],
    run1,
    run2,
    before_counts: dict[str, int],
    after_counts: dict[str, int],
    before_versions_by_person: dict[str, int],
) -> dict[str, object]:
    canonical_person_id = uuid.UUID(run2.canonical_person_id)
    person = session.get(CanonicalPerson, canonical_person_id)
    if person is None:
        raise AssertionError(
            "canonical_people verification failed: canonical person not found"
        )

    profile_link_count = session.scalar(
        select(func.count(CanonicalPersonProfile.id)).where(
            CanonicalPersonProfile.canonical_person_id == canonical_person_id,
            CanonicalPersonProfile.external_profile_id.in_(profile_ids),
        )
    )
    if profile_link_count != len(profile_ids):
        raise AssertionError(
            "canonical_person_profiles verification failed: expected "
            f"{len(profile_ids)} links, got {profile_link_count}"
        )

    versions_for_person = list(
        session.scalars(
            select(CanonicalPersonVersion.version_number)
            .where(CanonicalPersonVersion.canonical_person_id == canonical_person_id)
            .order_by(CanonicalPersonVersion.version_number.asc())
        )
    )
    if not versions_for_person:
        raise AssertionError(
            "canonical_person_versions verification failed: no versions found"
        )

    if run1.canonical_person_id != run2.canonical_person_id:
        raise AssertionError(
            "Expected canonical person reuse across repeated runs, but IDs differ"
        )

    expected_people_increase = (
        0 if run1.canonical_person_id in before_versions_by_person else 1
    )
    actual_people_increase = (
        after_counts["canonical_people"] - before_counts["canonical_people"]
    )
    if actual_people_increase != expected_people_increase:
        raise AssertionError(
            "canonical_people verification failed: expected increase "
            f"{expected_people_increase}, got {actual_people_increase}"
        )

    version_policy = _determine_version_policy(run1.version_number, run2.version_number)
    if version_policy == "unexpected":
        raise AssertionError(
            "Versioning policy verification failed: second run produced an invalid version transition "
            f"({run1.version_number} -> {run2.version_number})"
        )

    return {
        "table_counts_before": before_counts,
        "table_counts_after": after_counts,
        "canonical_person_reused": True,
        "canonical_person_profiles_linked": int(profile_link_count),
        "versions_for_person": versions_for_person,
        "version_policy_observed": version_policy,
        "checks_passed": [
            "canonical_people",
            "canonical_person_profiles",
            "canonical_person_versions",
        ],
    }


def _determine_version_policy(first_version: int, second_version: int) -> str:
    if second_version == first_version:
        return "change_only"
    if second_version == first_version + 1:
        return "always_append"
    return "unexpected"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
