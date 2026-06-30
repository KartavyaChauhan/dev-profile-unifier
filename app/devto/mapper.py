"""Map Dev.to API payloads into provider-neutral normalized profiles."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.devto.constants import (
    ATTR_ARTICLE,
    ATTR_PROFILE_METRICS,
    ATTR_REACTION,
    ATTR_SOCIAL_LINK,
    ATTR_TAG,
    DEVTO_PROVIDER,
)
from app.devto.schemas import (
    DevToAPIResponse,
    DevToArticle,
    DevToPayload,
    DevToProfileImage,
    DevToUser,
)
from app.ingestion.providers import ProviderInfo, ProviderMapper
from app.ingestion.schemas import NormalizedAttribute, NormalizedProfile


class DevToMapper(ProviderMapper):
    """Converts Dev.to payloads to the shared NormalizedProfile DTO."""

    @property
    def provider(self) -> ProviderInfo:
        return DEVTO_PROVIDER

    def to_normalized_profile(
        self,
        username: str,
        raw_responses: list[DevToAPIResponse],
    ) -> NormalizedProfile:
        payload = self.build_payload(username, raw_responses)
        tag_names = self._tag_names(payload.articles)
        article_user = self._first_article_user(payload.articles)
        now = datetime.now(UTC)
        return NormalizedProfile(
            source=DEVTO_PROVIDER.slug,
            external_id=str(payload.user.id),
            username=payload.user.username,
            profile_url=f"https://dev.to/{payload.user.username}",
            display_name=self._clean_text(payload.user.name) or payload.user.username,
            bio=self._clean_text(payload.user.summary),
            location=self._clean_text(payload.user.location),
            website=self._normalize_url(
                payload.user.website_url
                or (article_user.website_url if article_user else None)
            ),
            avatar_url=self._avatar_url(payload),
            skills=tag_names,
            languages=tag_names,
            tags=tag_names,
            first_seen_at=now,
            last_seen_at=now,
            metadata={
                "input_identifier": username,
                "github_username": payload.user.github_username
                or (article_user.github_username if article_user else None),
                "twitter_username": payload.user.twitter_username
                or (article_user.twitter_username if article_user else None),
                "joined_at": payload.user.joined_at,
                "article_count_ingested": len(payload.articles),
                "total_positive_reactions": sum(
                    article.positive_reactions_count for article in payload.articles
                ),
                "total_public_reactions": sum(
                    article.public_reactions_count or 0 for article in payload.articles
                ),
                "total_comments": sum(
                    article.comments_count for article in payload.articles
                ),
                "estimated_reading_time_minutes": sum(
                    article.reading_time_minutes or 0 for article in payload.articles
                ),
            },
            attributes=self.to_attributes(payload),
            primary_raw_endpoint="user_profile",
        )

    def build_payload(
        self, username: str, raw_responses: list[DevToAPIResponse]
    ) -> DevToPayload:
        user_body = self._single_dict(raw_responses, "user_profile")
        profile_image_body = self._optional_dict(raw_responses, "profile_image")
        return DevToPayload(
            username=username,
            user=DevToUser.model_validate(user_body),
            articles=[
                DevToArticle.model_validate(item)
                for item in self._list_items(raw_responses, "articles")
            ],
            profile_image=DevToProfileImage.model_validate(profile_image_body)
            if profile_image_body
            else None,
            raw_responses=raw_responses,
        )

    def to_attributes(self, payload: DevToPayload) -> list[NormalizedAttribute]:
        attributes: list[NormalizedAttribute] = []
        attributes.extend(self._profile_metric_attributes(payload))
        attributes.extend(self._social_link_attributes(payload))
        attributes.extend(self._article_attributes(payload.articles))
        attributes.extend(self._tag_attributes(payload.articles))
        attributes.extend(self._reaction_attributes(payload.articles))
        return attributes

    def _profile_metric_attributes(
        self, payload: DevToPayload
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="article_count",
                attribute_value=len(payload.articles),
                source_endpoint="articles",
            ),
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="total_comments",
                attribute_value=sum(
                    article.comments_count for article in payload.articles
                ),
                source_endpoint="articles",
            ),
            NormalizedAttribute(
                attribute_type=ATTR_PROFILE_METRICS,
                attribute_key="estimated_reading_time_minutes",
                attribute_value=sum(
                    article.reading_time_minutes or 0 for article in payload.articles
                ),
                source_endpoint="articles",
            ),
        ]

    def _social_link_attributes(
        self, payload: DevToPayload
    ) -> list[NormalizedAttribute]:
        article_user = self._first_article_user(payload.articles)
        github_username = payload.user.github_username or (
            article_user.github_username if article_user else None
        )
        twitter_username = payload.user.twitter_username or (
            article_user.twitter_username if article_user else None
        )
        attributes: list[NormalizedAttribute] = []
        if github_username:
            attributes.append(
                NormalizedAttribute(
                    attribute_type=ATTR_SOCIAL_LINK,
                    attribute_key="github",
                    attribute_value={
                        "username": github_username,
                        "url": f"https://github.com/{github_username}",
                    },
                    source_endpoint="user_profile",
                )
            )
        if twitter_username:
            attributes.append(
                NormalizedAttribute(
                    attribute_type=ATTR_SOCIAL_LINK,
                    attribute_key="twitter",
                    attribute_value={
                        "username": twitter_username,
                        "url": f"https://twitter.com/{twitter_username}",
                    },
                    source_endpoint="user_profile",
                )
            )
        return attributes

    def _article_attributes(
        self, articles: list[DevToArticle]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_ARTICLE,
                attribute_key=str(article.id),
                source_endpoint="articles",
                attribute_value={
                    "id": article.id,
                    "title": article.title,
                    "description": self._clean_text(article.description),
                    "url": article.url,
                    "canonical_url": article.canonical_url,
                    "tags": self._article_tags(article),
                    "comments_count": article.comments_count,
                    "positive_reactions_count": article.positive_reactions_count,
                    "public_reactions_count": article.public_reactions_count,
                    "reading_time_minutes": article.reading_time_minutes,
                    "page_views_count": article.page_views_count,
                    "published_at": article.published_at or article.published_timestamp,
                    "created_at": article.created_at,
                    "edited_at": article.edited_at,
                    "slug": article.slug,
                    "path": article.path,
                },
            )
            for article in articles
        ]

    def _tag_attributes(
        self, articles: list[DevToArticle]
    ) -> list[NormalizedAttribute]:
        tag_counts: dict[str, int] = {}
        for article in articles:
            for tag in self._article_tags(article):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        return [
            NormalizedAttribute(
                attribute_type=ATTR_TAG,
                attribute_key=tag,
                source_endpoint="articles",
                attribute_value={"tag": tag, "article_count": count},
            )
            for tag, count in sorted(tag_counts.items())
        ]

    def _reaction_attributes(
        self, articles: list[DevToArticle]
    ) -> list[NormalizedAttribute]:
        return [
            NormalizedAttribute(
                attribute_type=ATTR_REACTION,
                attribute_key=str(article.id),
                source_endpoint="articles",
                attribute_value={
                    "article_id": article.id,
                    "positive_reactions_count": article.positive_reactions_count,
                    "public_reactions_count": article.public_reactions_count,
                    "comments_count": article.comments_count,
                },
            )
            for article in articles
        ]

    def _single_dict(
        self, responses: list[DevToAPIResponse], endpoint: str
    ) -> dict[str, Any]:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, dict):
                return response.body
        raise ValueError(f"Missing Dev.to response endpoint: {endpoint}")

    def _optional_dict(
        self, responses: list[DevToAPIResponse], endpoint: str
    ) -> dict[str, Any] | None:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, dict):
                return response.body
        return None

    def _list_items(
        self, responses: list[DevToAPIResponse], endpoint: str
    ) -> list[dict[str, Any]]:
        for response in responses:
            if response.endpoint == endpoint and isinstance(response.body, list):
                return [item for item in response.body if isinstance(item, dict)]
        return []

    def _article_tags(self, article: DevToArticle) -> list[str]:
        if article.tag_list:
            return [tag for tag in article.tag_list if tag]
        if article.tags:
            return [tag.strip() for tag in article.tags.split(",") if tag.strip()]
        return []

    def _tag_names(self, articles: list[DevToArticle]) -> list[str]:
        return sorted(
            {tag for article in articles for tag in self._article_tags(article)}
        )

    def _first_article_user(self, articles: list[DevToArticle]):
        for article in articles:
            if article.user:
                return article.user
        return None

    def _avatar_url(self, payload: DevToPayload) -> str | None:
        if payload.profile_image and payload.profile_image.profile_image:
            return payload.profile_image.profile_image
        if payload.user.profile_image:
            return payload.user.profile_image
        article_user = self._first_article_user(payload.articles)
        if article_user:
            return article_user.profile_image or article_user.profile_image_90
        return None

    def _clean_text(self, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split()).strip()
        return cleaned or None

    def _normalize_url(self, value: str | None) -> str | None:
        cleaned = self._clean_text(value)
        if not cleaned:
            return None
        if cleaned.startswith(("http://", "https://")):
            return cleaned
        return f"https://{cleaned}"
