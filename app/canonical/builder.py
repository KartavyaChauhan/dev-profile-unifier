"""Canonical profile builder orchestration."""

from __future__ import annotations

from collections.abc import Sequence

from app.canonical.exceptions import EmptyProfilesError
from app.canonical.models import CanonicalProfileDraft, MergeResult, ProfileEnvelope
from app.canonical.strategies import MergeStrategy, default_strategies
from app.canonical.utils import clamp_confidence
from app.database.models import ExternalProfile


class CanonicalProfileBuilder:
    """Builds canonical profile drafts from already-matched external profiles."""

    def __init__(self, *, strategies: Sequence[MergeStrategy] | None = None) -> None:
        self._strategies: tuple[MergeStrategy, ...] = tuple(
            strategies or default_strategies()
        )

    def build(self, profiles: Sequence[ExternalProfile]) -> CanonicalProfileDraft:
        """Build a canonical profile draft.

        This method assumes all input profiles were already resolved as belonging
        to the same real person.
        """

        if not profiles:
            raise EmptyProfilesError(
                "CanonicalProfileBuilder requires at least one external profile."
            )

        envelopes = [
            ProfileEnvelope.from_external_profile(profile) for profile in profiles
        ]
        field_results = self._merge_fields(envelopes)

        merged_from = sorted({envelope.provider for envelope in envelopes})
        overall_confidence = self._overall_confidence(field_results)

        return CanonicalProfileDraft(
            profile_ids=[envelope.profile_id for envelope in envelopes],
            merged_from=merged_from,
            display_name=self._result_value(field_results, "display_name"),
            username=self._result_value(field_results, "username"),
            bio=self._result_value(field_results, "bio"),
            location=self._result_value(field_results, "location"),
            website_url=self._result_value(field_results, "website_url"),
            avatar_url=self._result_value(field_results, "avatar_url"),
            company=self._result_value(field_results, "company"),
            skills=self._result_value(field_results, "skills") or [],
            languages=self._result_value(field_results, "languages") or [],
            tags=self._result_value(field_results, "tags") or [],
            repositories=self._result_value(field_results, "repositories") or [],
            articles=self._result_value(field_results, "articles") or [],
            metadata=self._result_value(field_results, "metadata") or {},
            field_results=field_results,
            overall_confidence=overall_confidence,
        )

    def _merge_fields(self, envelopes: list[ProfileEnvelope]) -> dict[str, MergeResult]:
        results: dict[str, MergeResult] = {}
        for strategy in self._strategies:
            results[strategy.field_name] = strategy.merge(envelopes)
        return results

    def _overall_confidence(self, field_results: dict[str, MergeResult]) -> float:
        non_empty_confidences = [
            result.confidence
            for result in field_results.values()
            if result.value not in (None, "", [], {})
        ]
        if not non_empty_confidences:
            return 0.0
        return clamp_confidence(sum(non_empty_confidences) / len(non_empty_confidences))

    def _result_value(self, field_results: dict[str, MergeResult], field_name: str):
        result = field_results.get(field_name)
        if result is None:
            return None
        return result.value
