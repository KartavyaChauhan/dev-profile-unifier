"""Reusable GitHub REST API v3 client."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

import httpx

from app.github.constants import GITHUB_API_VERSION, GITHUB_PROVIDER
from app.github.exceptions import (
    GitHubAPIError,
    GitHubConfigurationError,
    GitHubRateLimitError,
    GitHubRequestError,
    GitHubUserNotFoundError,
)
from app.github.schemas import GitHubAPIResponse
from app.ingestion.providers import ProviderClient, ProviderInfo
from app.utils.config import settings

logger = logging.getLogger(__name__)


class GitHubClient(ProviderClient):
    """Small typed wrapper around GitHub REST API v3.

    The client returns response envelopes instead of ORM objects so it remains
    reusable and easy to unit test without a database.
    """

    def __init__(
        self,
        *,
        token: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        backoff_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.token = token if token is not None else settings.github_token
        self.base_url = (base_url or settings.github_api_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds or settings.github_api_timeout_seconds
        self.max_retries = (
            max_retries if max_retries is not None else settings.github_api_max_retries
        )
        self.backoff_seconds = backoff_seconds or settings.github_api_backoff_seconds
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=self.timeout_seconds)

        if not self.base_url:
            raise GitHubConfigurationError("GitHub API base URL is required.")

    @property
    def provider(self) -> ProviderInfo:
        return GITHUB_PROVIDER

    def close(self) -> None:
        """Close the underlying HTTP client when this instance owns it."""

        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def fetch_user_bundle(
        self,
        username: str,
        *,
        repo_page_limit: int | None = None,
        org_page_limit: int | None = None,
    ) -> list[GitHubAPIResponse]:
        """Fetch profile, repositories, organizations, and repository languages."""

        repo_limit = repo_page_limit or settings.github_repo_page_limit
        org_limit = org_page_limit or settings.github_org_page_limit

        responses: list[GitHubAPIResponse] = []
        user_response = self.get_user(username)
        responses.append(user_response)

        repository_responses = self.list_user_repositories(
            username, page_limit=repo_limit
        )
        responses.extend(repository_responses)

        organization_responses = self.list_user_organizations(
            username, page_limit=org_limit
        )
        responses.extend(organization_responses)

        repositories = [
            repository
            for response in repository_responses
            if isinstance(response.body, list)
            for repository in response.body
            if isinstance(repository, dict) and repository.get("languages_url")
        ]
        for repository in repositories:
            responses.append(
                self.get_repository_languages(
                    full_name=str(repository["full_name"]),
                    languages_url=str(repository["languages_url"]),
                )
            )

        return responses

    def fetch_all(self, username: str) -> list[GitHubAPIResponse]:
        """Fetch every GitHub payload needed by the generic orchestrator."""

        return self.fetch_user_bundle(username)

    def fetch_profile(self, username: str) -> list[GitHubAPIResponse]:
        return [self.get_user(username)]

    def fetch_activity(self, username: str) -> list[GitHubAPIResponse]:
        repository_responses = self.list_user_repositories(
            username, page_limit=settings.github_repo_page_limit
        )
        responses = list(repository_responses)
        repositories = [
            repository
            for response in repository_responses
            if isinstance(response.body, list)
            for repository in response.body
            if isinstance(repository, dict) and repository.get("languages_url")
        ]
        for repository in repositories:
            responses.append(
                self.get_repository_languages(
                    full_name=str(repository["full_name"]),
                    languages_url=str(repository["languages_url"]),
                )
            )
        return responses

    def fetch_metadata(self, username: str) -> list[GitHubAPIResponse]:
        return self.list_user_organizations(
            username, page_limit=settings.github_org_page_limit
        )

    def get_user(self, username: str) -> GitHubAPIResponse:
        return self._request("GET", f"/users/{username}", endpoint="user_profile")

    def list_user_repositories(
        self, username: str, *, page_limit: int
    ) -> list[GitHubAPIResponse]:
        return self._get_paginated(
            f"/users/{username}/repos",
            endpoint="repositories",
            params={"type": "owner", "sort": "updated", "per_page": 100},
            page_limit=page_limit,
        )

    def list_user_organizations(
        self, username: str, *, page_limit: int
    ) -> list[GitHubAPIResponse]:
        return self._get_paginated(
            f"/users/{username}/orgs",
            endpoint="organizations",
            params={"per_page": 100},
            page_limit=page_limit,
        )

    def get_repository_languages(
        self, *, full_name: str, languages_url: str
    ) -> GitHubAPIResponse:
        return self._request(
            "GET",
            languages_url,
            endpoint=f"repository_languages:{full_name}",
            absolute_url=True,
        )

    def _get_paginated(
        self,
        path: str,
        *,
        endpoint: str,
        params: dict[str, Any],
        page_limit: int,
    ) -> list[GitHubAPIResponse]:
        responses: list[GitHubAPIResponse] = []
        for page in range(1, page_limit + 1):
            page_params = {**params, "page": page}
            response = self._request(
                "GET", path, endpoint=f"{endpoint}:page:{page}", params=page_params
            )
            responses.append(response)
            if not isinstance(response.body, list) or len(response.body) < int(
                page_params["per_page"]
            ):
                break
        return responses

    def _request(
        self,
        method: str,
        path_or_url: str,
        *,
        endpoint: str,
        params: dict[str, Any] | None = None,
        absolute_url: bool = False,
    ) -> GitHubAPIResponse:
        url = path_or_url if absolute_url else f"{self.base_url}{path_or_url}"
        headers = self._headers()
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 2):
            start = time.perf_counter()
            try:
                response = self._client.request(
                    method, url, params=params, headers=headers
                )
                latency_ms = (time.perf_counter() - start) * 1000
                body = self._parse_body(response)
                self._log_response(endpoint, response, latency_ms, attempt)
                self._raise_for_response(response, body)
                return GitHubAPIResponse(
                    endpoint=endpoint,
                    request_url=str(response.url),
                    request_params=params or {},
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    body=body,
                    latency_ms=latency_ms,
                    fetched_at=datetime.now(UTC),
                )
            except GitHubUserNotFoundError:
                raise
            except GitHubRateLimitError:
                raise
            except GitHubAPIError as exc:
                last_error = exc
                if (
                    not self._is_retryable_status(exc.status_code)
                    or attempt > self.max_retries
                ):
                    raise
            except httpx.TimeoutException as exc:
                last_error = exc
                logger.warning(
                    "github_request_timeout",
                    extra={"endpoint": endpoint, "url": url, "attempt": attempt},
                )
                if attempt > self.max_retries:
                    raise GitHubRequestError(
                        f"GitHub request timed out for {endpoint}"
                    ) from exc
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "github_request_failed",
                    extra={
                        "endpoint": endpoint,
                        "url": url,
                        "attempt": attempt,
                        "error": str(exc),
                    },
                )
                if attempt > self.max_retries:
                    raise GitHubRequestError(
                        f"GitHub request failed for {endpoint}"
                    ) from exc

            self._sleep_before_retry(attempt)

        raise GitHubRequestError(
            f"GitHub request failed for {endpoint}"
        ) from last_error

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": GITHUB_API_VERSION,
            "User-Agent": "dev-profile-unifier",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _raise_for_response(self, response: httpx.Response, body: object) -> None:
        if response.status_code == 404:
            raise GitHubUserNotFoundError(
                "GitHub user was not found.", status_code=404, response_body=body
            )

        remaining = response.headers.get("x-ratelimit-remaining")
        reset = response.headers.get("x-ratelimit-reset")
        if response.status_code in {403, 429} and remaining == "0":
            raise GitHubRateLimitError(
                "GitHub rate limit exceeded.",
                status_code=response.status_code,
                reset_epoch_seconds=int(reset) if reset and reset.isdigit() else None,
                response_body=body,
            )

        if response.status_code >= 400:
            raise GitHubAPIError(
                f"GitHub API returned HTTP {response.status_code}.",
                status_code=response.status_code,
                response_body=body,
            )

    def _parse_body(self, response: httpx.Response) -> dict[str, Any] | list[Any]:
        if not response.content:
            return {}
        parsed = response.json()
        if isinstance(parsed, (dict, list)):
            return parsed
        return {"value": parsed}

    def _is_retryable_status(self, status_code: int | None) -> bool:
        return status_code in {408, 429, 500, 502, 503, 504}

    def _sleep_before_retry(self, attempt: int) -> None:
        time.sleep(self.backoff_seconds * (2 ** (attempt - 1)))

    def _log_response(
        self,
        endpoint: str,
        response: httpx.Response,
        latency_ms: float,
        attempt: int,
    ) -> None:
        logger.info(
            "github_api_response",
            extra={
                "endpoint": endpoint,
                "status_code": response.status_code,
                "latency_ms": round(latency_ms, 2),
                "attempt": attempt,
                "rate_limit_remaining": response.headers.get("x-ratelimit-remaining"),
                "rate_limit_reset": response.headers.get("x-ratelimit-reset"),
            },
        )
