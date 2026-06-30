"""Map Hacker News API payloads into provider-neutral normalized profiles."""

from __future__ import annotations

import html
import hashlib
import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from app.hackernews.constants import (
    ATTR_COMMENT,
    ATTR_PROFILE_METRICS,
    ATTR_STORY,
    ATTR_TOPIC,
    ATTR_URL,
    HACKERNEWS_PROVIDER,
)
from app.hackernews.schemas import (
    HackerNewsAPIResponse,
    HackerNewsHit,
    HackerNewsPayload,
    HackerNewsUser,
)
from app.ingestion.providers import ProviderInfo, ProviderMapper
from app.ingestion.schemas import NormalizedAttribute, NormalizedProfile


class HackerNewsMapper(ProviderMapper):
    """Converts Hacker News payloads to the shared NormalizedProfile DTO."""

    TECH_KEYWORDS = {
        "ai",
        "api",
        "aws",
        "database",
        "docker",
        "go",
        "java",
        "javascript",
        "kubernetes",
        "linux",
        "llm",
        "postgres",
        "python",
        "react",
        "rust",
        "security",
        "sql",
        "typescript",
    }

    @property
    def provider(self) -> ProviderInfo:
        return HACKERNEWS_PROVIDER

    def to_normalized_profile(
        self,
        username: str,
        raw_responses: list[HackerNewsAPIResponse],
    ) -> NormalizedProfile:
        payload = self.build_payload(username, raw_responses)
        topics = self._topic_names(payload)
        now = datetime.now(UTC)
        return NormalizedProfile(
            source=HACKERNEWS_PROVIDER.slug,
            external_id=payload.user.username,
            username=payload.user.username,
            profile_url=f"https://news.ycombinator.com/user?id={payload.user.username}",
            display_name=payload.user.username,
            bio=self._clean_html(payload.user.about),
            website=self._website_from_about(payload.user.about),
            skills=topics,
            languages=topics,
            tags=topics,
            first_seen_at=now,
            last_seen_at=now,
            metadata={
                "input_identifier": username,
                "karma": payload.user.karma,
                "created_at": payload.user.created_at,
                "created_at_i": payload.user.created_at_i,
                "submission_count_ingested": len(payload.submissions),
                "comment_count_ingested": len(payload.comments),
                "total_story_points": sum(
                    hit.points or 0 for hit in payload.submissions
                ),
                "total_story_comments": sum(
                    hit.num_comments or 0 for hit in payload.submissions
                ),
                "shared_domains": self._shared_domains(payload.submissions),
            },
            attributes=self.to_attributes(payload),
            primary_raw_endpoint="user_profile",
        )

    def build_payload(
        self,
        username: str,
        raw_responses: list[HackerNewsAPIResponse],
    ) -> HackerNewsPayload:
        return HackerNewsPayload(
            username=username,
            user=HackerNewsUser.model_validate(
                self._single_dict(raw_responses, "user_profile")
            ),
            submissions=[
                HackerNewsHit.model_validate(item)
                for item in self._hits(raw_responses, "submissions")
            ],
            comments=[
                HackerNewsHit.model_validate(item)
                for item in self._hits(raw_responses, "comments")
            ],
            raw_responses=raw_responses,
        )

    def to_attributes(self, payload: HackerNewsPayload) -> list[NormalizedAttribute]:
        attributes: list[NormalizedAttribute] = []
        attributes.extend(self._profile_metric_attributes(payload))
        attributes.extend(self._story_attributes(payload.submissions))
        attributes.extend(self._comment_attributes(payload.comments))
        attributes.extend(self._url_attributes(payload.submissions))
        attributes.extend(self._topic_attributes(payload))
        return attributes

    def _profile_metric_attributes(
        self, payload: HackerNewsPayload
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="karma",
                attribute_value=payload.user.karma,
                source_endpoint="user_profile",
            ),
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="submission_count",
                attribute_value=len(payload.submissions),
                source_endpoint="submissions",
            ),
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="comment_count",
                attribute_value=len(payload.comments),
                source_endpoint="comments",
            ),
        ]

    def _story_attributes(
        self, submissions: list[HackerNewsHit]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_STORY,
                attribute_key=hit.objectID,
                source_endpoint="submissions",
                attribute_value={
                    "id": hit.objectID,
                    "title": self._clean_html(hit.title),
                    "url": hit.url,
                    "points": hit.points,
                    "num_comments": hit.num_comments,
                    "created_at": hit.created_at,
                    "created_at_i": hit.created_at_i,
                    "tags": hit.tags,
                },
            )
            for hit in submissions
        ]

    def _comment_attributes(
        self, comments: list[HackerNewsHit]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_COMMENT,
                attribute_key=hit.objectID,
                source_endpoint="comments",
                attribute_value={
                    "id": hit.objectID,
                    "story_id": hit.story_id,
                    "story_title": self._clean_html(hit.story_title),
                    "story_url": hit.story_url,
                    "parent_id": hit.parent_id,
                    "comment_text": self._clean_html(hit.comment_text),
                    "created_at": hit.created_at,
                    "created_at_i": hit.created_at_i,
                    "tags": hit.tags,
                },
            )
            for hit in comments
        ]

    def _url_attributes(
        self, submissions: list[HackerNewsHit]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_URL,
                attribute_key=self._url_attribute_key(hit),
                source_endpoint="submissions",
                attribute_value={
                    "url": hit.url,
                    "domain": self._domain(hit.url),
                    "story_id": hit.objectID,
                    "title": self._clean_html(hit.title),
                },
            )
            for hit in submissions
            if hit.url
        ]

    def _url_attribute_key(self, hit: HackerNewsHit) -> str:
        value = hit.url or hit.objectID
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
        return f"{hit.objectID}:{digest}"

    def _topic_attributes(
        self, payload: HackerNewsPayload
    ) -> list[NormalizedAttribute]:
        counts = self._topic_counts(payload)
        return [
            NormalizedAttribute(
                attribute_type=ATTR_TOPIC,
                attribute_key=topic,
                source_endpoint="submissions",
                attribute_value={"topic": topic, "mention_count": count},
            )
            for topic, count in counts.most_common()
        ]

    def _single_dict(
        self, responses: list[HackerNewsAPIResponse], endpoint: str
    ) -> dict[str, Any]:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, dict):
                return response.body
        raise ValueError(f"Missing Hacker News response endpoint: {endpoint}")

    def _hits(
        self, responses: list[HackerNewsAPIResponse], endpoint: str
    ) -> list[dict[str, Any]]:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, dict):
                hits = response.body.get("hits", [])
                return [hit for hit in hits if isinstance(hit, dict)]
        return []

    def _topic_names(self, payload: HackerNewsPayload) -> list[str]:
        return [topic for topic, _count in self._topic_counts(payload).most_common()]

    def _topic_counts(self, payload: HackerNewsPayload) -> Counter[str]:
        counter: Counter[str] = Counter()
        for hit in [*payload.submissions, *payload.comments]:
            text = " ".join(
                value or ""
                for value in [
                    hit.title,
                    hit.story_title,
                    hit.comment_text,
                    hit.story_text,
                ]
            )
            tokens = {
                token.lower()
                for token in re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{1,30}", text)
            }
            for token in tokens:
                normalized = token.rstrip(".,:;!?").lower()
                if normalized in self.TECH_KEYWORDS:
                    counter[normalized] += 1
        return counter

    def _shared_domains(self, submissions: list[HackerNewsHit]) -> list[str]:
        return sorted(
            {
                domain
                for hit in submissions
                if hit.url and (domain := self._domain(hit.url))
            }
        )

    def _domain(self, value: str | None) -> str | None:
        if not value:
            return None
        parsed = urlparse(value)
        return parsed.netloc.lower() or None

    def _website_from_about(self, value: str | None) -> str | None:
        if not value:
            return None
        match = re.search(r"https?://[^\s<>\"]+", value)
        return match.group(0).rstrip(").,") if match else None

    def _clean_html(self, value: str | None) -> str | None:
        if value is None:
            return None
        without_tags = re.sub(r"<[^>]+>", " ", value)
        cleaned = re.sub(r"\s+", " ", html.unescape(without_tags)).strip()
        return cleaned or None
