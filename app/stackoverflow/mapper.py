"""Map Stack Overflow API payloads into provider-neutral normalized profiles."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime
from typing import Any

from app.ingestion.providers import ProviderInfo, ProviderMapper
from app.ingestion.schemas import NormalizedAttribute, NormalizedProfile
from app.stackoverflow.constants import (
    ATTR_ANSWER,
    ATTR_BADGE,
    ATTR_PROFILE_METRICS,
    ATTR_QUESTION,
    ATTR_REPUTATION,
    ATTR_TAG,
    STACKOVERFLOW_PROVIDER,
)
from app.stackoverflow.schemas import (
    StackOverflowAPIResponse,
    StackOverflowAnswer,
    StackOverflowBadge,
    StackOverflowPayload,
    StackOverflowQuestion,
    StackOverflowReputationEvent,
    StackOverflowTag,
    StackOverflowUser,
)


class StackOverflowMapper(ProviderMapper):
    """Converts Stack Overflow payloads to the shared NormalizedProfile DTO."""

    @property
    def provider(self) -> ProviderInfo:
        return STACKOVERFLOW_PROVIDER

    def to_normalized_profile(
        self,
        username: str,
        raw_responses: list[StackOverflowAPIResponse],
    ) -> NormalizedProfile:
        payload = self.build_payload(username, raw_responses)
        tag_names = [tag.tag_name for tag in payload.top_tags]
        now = datetime.now(UTC)
        return NormalizedProfile(
            source=STACKOVERFLOW_PROVIDER.slug,
            external_id=str(payload.user.user_id),
            username=payload.user.display_name,
            profile_url=payload.user.link,
            display_name=payload.user.display_name,
            bio=self._clean_html(payload.user.about_me),
            location=self._clean_text(payload.user.location),
            website=self._normalize_url(payload.user.website_url),
            avatar_url=payload.user.profile_image,
            skills=tag_names,
            languages=tag_names,
            tags=tag_names,
            first_seen_at=now,
            last_seen_at=now,
            metadata={
                "input_identifier": username,
                "account_id": payload.user.account_id,
                "reputation": payload.user.reputation,
                "accept_rate": payload.user.accept_rate,
                "user_type": payload.user.user_type,
                "creation_date": self._iso_from_epoch(payload.user.creation_date),
                "last_access_date": self._iso_from_epoch(payload.user.last_access_date),
                "top_question_count_ingested": len(payload.questions),
                "top_answer_count_ingested": len(payload.answers),
                "badge_count_ingested": len(payload.badges),
                "reputation_event_count_ingested": len(payload.reputation_events),
            },
            attributes=self.to_attributes(payload),
            primary_raw_endpoint="user_profile",
        )

    def build_payload(
        self,
        username: str,
        raw_responses: list[StackOverflowAPIResponse],
    ) -> StackOverflowPayload:
        user_body = self._single_item(raw_responses, "user_profile")
        return StackOverflowPayload(
            username=username,
            user=StackOverflowUser.model_validate(user_body),
            top_tags=[
                StackOverflowTag.model_validate(item)
                for item in self._items(raw_responses, "top_tags")
            ],
            questions=[
                StackOverflowQuestion.model_validate(item)
                for item in self._items(raw_responses, "top_questions")
            ],
            answers=[
                StackOverflowAnswer.model_validate(item)
                for item in self._items(raw_responses, "top_answers")
            ],
            badges=[
                StackOverflowBadge.model_validate(item)
                for item in self._items(raw_responses, "badges")
            ],
            reputation_events=[
                StackOverflowReputationEvent.model_validate(item)
                for item in self._items(raw_responses, "reputation_history")
            ],
            raw_responses=raw_responses,
        )

    def to_attributes(self, payload: StackOverflowPayload) -> list[NormalizedAttribute]:
        attributes: list[NormalizedAttribute] = []
        attributes.extend(self._profile_metric_attributes(payload.user))
        attributes.extend(self._tag_attributes(payload.top_tags))
        attributes.extend(self._question_attributes(payload.questions))
        attributes.extend(self._answer_attributes(payload.answers))
        attributes.extend(self._badge_attributes(payload.badges))
        attributes.extend(self._reputation_attributes(payload.reputation_events))
        return attributes

    def _profile_metric_attributes(
        self, user: StackOverflowUser
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="reputation",
                attribute_value=user.reputation,
                source_endpoint="user_profile",
            ),
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="accept_rate",
                attribute_value=user.accept_rate,
                source_endpoint="user_profile",
            ),
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="account_id",
                attribute_value=user.account_id,
                source_endpoint="user_profile",
            ),
        ]

    def _tag_attributes(
        self, tags: list[StackOverflowTag]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_TAG,
                attribute_key=tag.tag_name,
                source_endpoint="top_tags",
                attribute_value={
                    "tag": tag.tag_name,
                    "answer_count": tag.answer_count,
                    "answer_score": tag.answer_score,
                    "question_count": tag.question_count,
                    "question_score": tag.question_score,
                },
            )
            for tag in tags
        ]

    def _question_attributes(
        self, questions: list[StackOverflowQuestion]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_QUESTION,
                attribute_key=str(question.question_id),
                source_endpoint="top_questions",
                attribute_value={
                    "id": question.question_id,
                    "title": self._clean_html(question.title),
                    "url": question.link,
                    "tags": question.tags,
                    "score": question.score,
                    "answer_count": question.answer_count,
                    "view_count": question.view_count,
                    "is_answered": question.is_answered,
                    "creation_date": self._iso_from_epoch(question.creation_date),
                    "last_activity_date": self._iso_from_epoch(
                        question.last_activity_date
                    ),
                },
            )
            for question in questions
        ]

    def _answer_attributes(
        self, answers: list[StackOverflowAnswer]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_ANSWER,
                attribute_key=str(answer.answer_id),
                source_endpoint="top_answers",
                attribute_value={
                    "id": answer.answer_id,
                    "question_id": answer.question_id,
                    "url": answer.link,
                    "score": answer.score,
                    "is_accepted": answer.is_accepted,
                    "creation_date": self._iso_from_epoch(answer.creation_date),
                    "last_activity_date": self._iso_from_epoch(
                        answer.last_activity_date
                    ),
                },
            )
            for answer in answers
        ]

    def _badge_attributes(
        self, badges: list[StackOverflowBadge]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_BADGE,
                attribute_key=f"{badge.rank or 'unknown'}:{badge.name}",
                source_endpoint="badges",
                attribute_value={
                    "id": badge.badge_id,
                    "name": badge.name,
                    "rank": badge.rank,
                    "award_count": badge.award_count,
                    "url": badge.link,
                },
            )
            for badge in badges
        ]

    def _reputation_attributes(
        self,
        events: list[StackOverflowReputationEvent],
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_REPUTATION,
                attribute_key=f"{event.post_type or 'unknown'}:{event.post_id or index}",
                source_endpoint="reputation_history",
                attribute_value={
                    "reputation_change": event.reputation_change,
                    "post_id": event.post_id,
                    "post_type": event.post_type,
                    "creation_date": self._iso_from_epoch(event.creation_date),
                },
            )
            for index, event in enumerate(events)
        ]

    def _single_item(
        self, responses: list[StackOverflowAPIResponse], endpoint: str
    ) -> dict[str, Any]:
        items = self._items(responses, endpoint)
        if not items:
            raise ValueError(
                f"Missing Stack Overflow response endpoint item: {endpoint}"
            )
        return items[0]

    def _items(
        self, responses: list[StackOverflowAPIResponse], endpoint: str
    ) -> list[dict[str, Any]]:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, dict):
                items = response.body.get("items", [])
                return [item for item in items if isinstance(item, dict)]
        return []

    def _clean_html(self, value: str | None) -> str | None:
        cleaned = self._clean_text(value)
        if not cleaned:
            return None
        without_tags = re.sub(r"<[^>]+>", " ", cleaned)
        return self._clean_text(html.unescape(without_tags))

    def _clean_text(self, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = re.sub(r"\s+", " ", value).strip()
        return cleaned or None

    def _normalize_url(self, value: str | None) -> str | None:
        cleaned = self._clean_text(value)
        if not cleaned:
            return None
        if cleaned.startswith(("http://", "https://")):
            return cleaned
        return f"https://{cleaned}"

    def _iso_from_epoch(self, value: int | None) -> str | None:
        if value is None:
            return None
        return datetime.fromtimestamp(value, tz=UTC).isoformat()
