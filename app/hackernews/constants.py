"""Constants for Hacker News ingestion."""

from __future__ import annotations

from app.ingestion.providers import ProviderInfo

HACKERNEWS_SOURCE_NAME = "Hacker News"
HACKERNEWS_SOURCE_SLUG = "hackernews"
HACKERNEWS_SOURCE_BASE_URL = "https://news.ycombinator.com"
HACKERNEWS_PROVIDER = ProviderInfo(
    name=HACKERNEWS_SOURCE_NAME,
    slug=HACKERNEWS_SOURCE_SLUG,
    base_url=HACKERNEWS_SOURCE_BASE_URL,
)

ATTR_PROFILE_METRICS = "profile_metric"
ATTR_STORY = "story"
ATTR_COMMENT = "comment"
ATTR_URL = "url"
ATTR_TOPIC = "topic"
