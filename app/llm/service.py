"""Service layer for Gemini verification on REVIEW decisions."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.database.db import SessionLocal, get_engine
from app.entity_resolution.models import ResolutionDecisionValue, ResolutionResult
from app.llm.client import GeminiClient
from app.llm.exceptions import LLMVerificationError
from app.llm.prompts import PROMPT_VERSION, build_gemini_verification_prompt
from app.llm.repository import LLMVerificationRepository
from app.llm.schemas import (
    ResolverResultSnapshot,
    SummaryPersistRequest,
    VerificationContext,
    VerificationResult,
)
from app.llm.utils import clamp_confidence, compact_profile_snapshot

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], Session]

REVIEW_MIN = 70.0
REVIEW_MAX = 89.9999


class GeminiVerificationService:
    """Runs Gemini verification only for REVIEW confidence band results."""

    def __init__(
        self,
        *,
        client: GeminiClient | None = None,
        repository: LLMVerificationRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self._client = client
        self.repository = repository or LLMVerificationRepository()
        self._uses_default_session_factory = session_factory is None
        self.session_factory = session_factory or SessionLocal

    def verify(self, resolver_result: ResolutionResult) -> VerificationResult:
        """Verify REVIEW result with Gemini and return final decision payload."""

        if resolver_result.decision != ResolutionDecisionValue.REVIEW:
            return self._skip_result(resolver_result, reason="non_review_decision")
        if not (REVIEW_MIN <= resolver_result.confidence <= REVIEW_MAX):
            return self._skip_result(
                resolver_result, reason="outside_review_confidence_band"
            )

        with self._new_session() as session:
            left_profile, right_profile = self.repository.get_profiles(
                session,
                left_profile_id=resolver_result.left_profile_id,
                right_profile_id=resolver_result.right_profile_id,
            )
            if left_profile is None or right_profile is None:
                return self._skip_result(
                    resolver_result, reason="external_profiles_not_found"
                )

            context = VerificationContext(
                resolver_result=ResolverResultSnapshot.from_resolution_result(
                    resolver_result
                ),
                profile_a=_profile_payload(left_profile),
                profile_b=_profile_payload(right_profile),
                existing_confidence=resolver_result.confidence,
            )
            prompt = build_gemini_verification_prompt(context)

            try:
                client_result = self._get_client().verify(prompt=prompt)
            except LLMVerificationError:
                logger.exception(
                    "gemini_verification_failed",
                    extra={
                        "left_profile_id": str(resolver_result.left_profile_id),
                        "right_profile_id": str(resolver_result.right_profile_id),
                    },
                )
                raise

            final_decision = _to_resolution_decision(
                client_result.payload.decision.value
            )
            final_confidence = clamp_confidence(float(client_result.payload.confidence))
            persisted, llm_summary_id = self._persist_if_possible(
                session=session,
                left_profile=left_profile,
                right_profile=right_profile,
                resolver_result=resolver_result,
                prompt=prompt,
                client_result=client_result.model_dump(mode="json"),
            )

            return VerificationResult(
                input_decision=resolver_result.decision,
                input_confidence=resolver_result.confidence,
                performed=True,
                final_decision=final_decision,
                final_confidence=final_confidence,
                reasoning=client_result.payload.reasoning,
                model_provider=client_result.provider,
                model_name=client_result.model,
                latency_ms=client_result.latency_ms,
                persisted=persisted,
                llm_summary_id=llm_summary_id,
            )

    def _persist_if_possible(
        self,
        *,
        session: Session,
        left_profile,
        right_profile,
        resolver_result: ResolutionResult,
        prompt: str,
        client_result: dict[str, Any],
    ) -> tuple[bool, str | None]:
        canonical_person_id = self.repository.infer_canonical_person_id(
            left_profile=left_profile,
            right_profile=right_profile,
        )
        if canonical_person_id is None:
            logger.info(
                "gemini_summary_not_persisted",
                extra={
                    "reason": "canonical_person_id_unavailable",
                    "left_profile_id": str(left_profile.id),
                    "right_profile_id": str(right_profile.id),
                },
            )
            return False, None

        summary_text = " ".join(client_result.get("payload", {}).get("reasoning", []))[
            :8000
        ]
        request = SummaryPersistRequest(
            canonical_person_id=canonical_person_id,
            entity_resolution_run_id=resolver_result.entity_resolution_run_id,
            summary_text=summary_text or "Gemini verification result",
            model_provider=client_result.get("provider", "google"),
            model_name=client_result.get("model", ""),
            prompt_version=PROMPT_VERSION,
            input_snapshot={
                "prompt": prompt,
                "response": client_result.get("payload"),
                "raw_response": client_result.get("raw_response"),
                "token_usage": client_result.get("usage"),
                "latency_ms": client_result.get("latency_ms"),
                "provider": client_result.get("provider"),
                "model": client_result.get("model"),
                "decision": client_result.get("payload", {}).get("decision"),
                "confidence": client_result.get("payload", {}).get("confidence"),
                "reasoning": client_result.get("payload", {}).get("reasoning", []),
                "resolver_result": ResolverResultSnapshot.from_resolution_result(
                    resolver_result
                ).model_dump(mode="json"),
            },
        )
        summary = self.repository.create_llm_summary(session, request=request)
        session.commit()
        return True, str(summary.id)

    def _skip_result(
        self, resolver_result: ResolutionResult, *, reason: str
    ) -> VerificationResult:
        return VerificationResult(
            input_decision=resolver_result.decision,
            input_confidence=resolver_result.confidence,
            performed=False,
            final_decision=resolver_result.decision,
            final_confidence=resolver_result.confidence,
            skipped_reason=reason,
        )

    def _new_session(self) -> Session:
        if self._uses_default_session_factory:
            get_engine()
        return self.session_factory()

    def _get_client(self) -> GeminiClient:
        if self._client is None:
            self._client = GeminiClient()
        return self._client


def _profile_payload(profile) -> dict[str, Any]:
    provider = (
        profile.data_source.slug if profile.data_source is not None else "unknown"
    )
    payload = {
        "id": str(profile.id),
        "provider": provider,
        "external_id": profile.external_id,
        "username": profile.username,
        "display_name": profile.display_name,
        "bio": profile.bio,
        "location": profile.location,
        "website_url": profile.website_url,
        "profile_url": profile.profile_url,
        "company": profile.normalized_payload.get("company")
        if isinstance(profile.normalized_payload, dict)
        else None,
        "skills": profile.normalized_payload.get("skills", [])
        if isinstance(profile.normalized_payload, dict)
        else [],
        "languages": (
            profile.normalized_payload.get("languages", [])
            if isinstance(profile.normalized_payload, dict)
            else []
        ),
        "tags": profile.normalized_payload.get("tags", [])
        if isinstance(profile.normalized_payload, dict)
        else [],
        "repositories": (
            profile.normalized_payload.get("repositories", [])
            if isinstance(profile.normalized_payload, dict)
            else []
        ),
    }
    return compact_profile_snapshot(payload)


def _to_resolution_decision(decision: str) -> ResolutionDecisionValue:
    if decision == "MATCH":
        return ResolutionDecisionValue.MATCH
    return ResolutionDecisionValue.NO_MATCH
