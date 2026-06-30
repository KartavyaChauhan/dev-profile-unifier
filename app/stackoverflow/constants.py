"""Constants for Stack Overflow ingestion."""

from __future__ import annotations

from app.ingestion.providers import ProviderInfo

STACKOVERFLOW_SOURCE_NAME = "Stack Overflow"
STACKOVERFLOW_SOURCE_SLUG = "stackoverflow"
STACKOVERFLOW_SOURCE_BASE_URL = "https://stackoverflow.com"
STACKOVERFLOW_PROVIDER = ProviderInfo(
    name=STACKOVERFLOW_SOURCE_NAME,
    slug=STACKOVERFLOW_SOURCE_SLUG,
    base_url=STACKOVERFLOW_SOURCE_BASE_URL,
)

ATTR_PROFILE_METRICS = "profile_metric"
ATTR_TAG = "tag"
ATTR_QUESTION = "question"
ATTR_ANSWER = "answer"
ATTR_BADGE = "badge"
ATTR_REPUTATION = "reputation"
