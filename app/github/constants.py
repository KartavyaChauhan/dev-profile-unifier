"""Constants for GitHub ingestion."""

from __future__ import annotations

from app.ingestion.providers import ProviderInfo

GITHUB_SOURCE_NAME = "GitHub"
GITHUB_SOURCE_SLUG = "github"
GITHUB_SOURCE_BASE_URL = "https://github.com"
GITHUB_PROVIDER = ProviderInfo(
    name=GITHUB_SOURCE_NAME,
    slug=GITHUB_SOURCE_SLUG,
    base_url=GITHUB_SOURCE_BASE_URL,
)

GITHUB_API_VERSION = "2022-11-28"

ATTR_PROFILE_METRICS = "profile_metric"
ATTR_REPOSITORY = "repository"
ATTR_LANGUAGE = "language"
ATTR_ORGANIZATION = "organization"
ATTR_TOPIC = "topic"
ATTR_SOCIAL_LINK = "social_link"

DEFAULT_CONFIDENCE = "1.0000"
