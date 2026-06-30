"""Constants for Dev.to ingestion."""

from __future__ import annotations

from app.ingestion.providers import ProviderInfo

DEVTO_SOURCE_NAME = "Dev.to"
DEVTO_SOURCE_SLUG = "devto"
DEVTO_SOURCE_BASE_URL = "https://dev.to"
DEVTO_PROVIDER = ProviderInfo(
    name=DEVTO_SOURCE_NAME,
    slug=DEVTO_SOURCE_SLUG,
    base_url=DEVTO_SOURCE_BASE_URL,
)

ATTR_PROFILE_METRICS = "profile_metric"
ATTR_ARTICLE = "article"
ATTR_TAG = "tag"
ATTR_REACTION = "reaction"
ATTR_SOCIAL_LINK = "social_link"
