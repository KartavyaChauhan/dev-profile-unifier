"""Convert ORM profiles into resolver-friendly domain snapshots."""

from __future__ import annotations

from typing import Any

from app.database.models import ExternalProfile
from app.entity_resolution.models import ResolvableProfile


def to_resolvable_profile(profile: ExternalProfile) -> ResolvableProfile:
    """Build a provider-neutral profile snapshot from an ORM object."""

    payload = profile.normalized_payload or {}
    metadata = _dict(payload.get("metadata"))
    attributes = _attributes_by_type(profile)
    github_username = _first_value(
        payload.get("github_username"), metadata.get("github_username")
    )
    twitter_username = _first_value(
        payload.get("twitter_username"), metadata.get("twitter_username")
    )

    return ResolvableProfile(
        id=profile.id,
        source=_string(payload.get("source")),
        external_id=profile.external_id,
        username=_string(profile.username),
        profile_url=_string(profile.profile_url),
        display_name=_string(profile.display_name),
        bio=_string(profile.bio),
        location=_string(profile.location),
        website=_string(profile.website_url),
        company=_string(payload.get("company")),
        email=_string(payload.get("email")),
        github_username=_string(github_username),
        twitter_username=_string(twitter_username),
        linkedin_url=_social_url(attributes, "linkedin"),
        github_url=_github_url(profile, attributes, github_username),
        skills=_string_set(payload.get("skills")),
        languages=_string_set(payload.get("languages")),
        tags=_string_set(payload.get("tags")),
        repositories=_repository_terms(payload.get("repositories")),
        metadata=metadata,
        attributes=attributes,
    )


def _attributes_by_type(profile: ExternalProfile) -> dict[str, list[Any]]:
    grouped: dict[str, list[Any]] = {}
    for attribute in profile.attributes:
        grouped.setdefault(attribute.attribute_type, []).append(
            {
                "key": attribute.attribute_key,
                "value": attribute.attribute_value,
            }
        )
    return grouped


def _github_url(
    profile: ExternalProfile, attributes: dict[str, list[Any]], github_username: object
) -> str | None:
    if profile.profile_url and "github.com/" in profile.profile_url.lower():
        return profile.profile_url
    social_url = _social_url(attributes, "github")
    if social_url:
        return social_url
    if isinstance(github_username, str) and github_username.strip():
        return f"https://github.com/{github_username.strip()}"
    return None


def _social_url(attributes: dict[str, list[Any]], key: str) -> str | None:
    for attribute in attributes.get("social_link", []):
        if str(attribute.get("key", "")).lower() != key:
            continue
        value = attribute.get("value")
        if isinstance(value, dict) and isinstance(value.get("url"), str):
            return value["url"]
        if isinstance(value, str):
            return value
    return None


def _repository_terms(value: object) -> set[str]:
    terms: set[str] = set()
    if not isinstance(value, list):
        return terms
    for item in value:
        if isinstance(item, dict):
            for key in ("name", "full_name", "primary_language"):
                if item.get(key):
                    terms.add(str(item[key]).lower())
            for topic in item.get("topics", []) or []:
                terms.add(str(topic).lower())
    return terms


def _string_set(value: object) -> set[str]:
    if not isinstance(value, list):
        return set()
    return {str(item).strip().lower() for item in value if str(item).strip()}


def _dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _string(value: object) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _first_value(*values: object) -> object | None:
    for value in values:
        if value:
            return value
    return None
