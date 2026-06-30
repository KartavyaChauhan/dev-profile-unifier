"""Reusable Algolia Hacker News Search API client."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

import httpx

from app.hackernews.constants import HACKERNEWS_PROVIDER
from app.hackernews.exceptions import (
    HackerNewsAPIError,
    HackerNewsConfigurationError,
    HackerNewsRateLimitError,
    HackerNewsRequestError,
    HackerNewsUserNotFoundError,
)
from app.hackernews.schemas import HackerNewsAPIResponse
from app.ingestion.providers import ProviderClient, ProviderInfo
from app.utils.config import settings

logger = logging.getLogger(__name__)


class HackerNewsClient(ProviderClient):
    """HTTP-only client for Algolia's public Hacker News Search API."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        backoff_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = (base_url or settings.hackernews_base_url).rstrip("/")
        self.timeout_seconds = (
            timeout_seconds or settings.hackernews_api_timeout_seconds
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else settings.hackernews_api_max_retries
        )
        self.backoff_seconds = (
            backoff_seconds or settings.hackernews_api_backoff_seconds
        )
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=self.timeout_seconds)

        if not self.base_url:
            raise HackerNewsConfigurationError("Hacker News API base URL is required.")

    @property
    def provider(self) -> ProviderInfo:
        return HACKERNEWS_PROVIDER

    def close(self) -> None:
        """Close the underlying HTTP client when this instance owns it."""

        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "HackerNewsClient":
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def fetch_profile(self, username: str) -> list[HackerNewsAPIResponse]:
        return [self.get_user(username)]

    def fetch_activity(self, username: str) -> list[HackerNewsAPIResponse]:
        page_size = settings.hackernews_activity_page_size
        return [
            self.get_submissions(username, page_size=page_size),
            self.get_comments(username, page_size=page_size),
        ]

    def fetch_metadata(self, username: str) -> list[HackerNewsAPIResponse]:
        return []

    def get_user(self, username: str) -> HackerNewsAPIResponse:
        return self._request(
            "GET", f"/users/{username.strip()}", endpoint="user_profile"
        )

    def get_submissions(
        self, username: str, *, page_size: int
    ) -> HackerNewsAPIResponse:
        return self._request(
            "GET",
            "/search_by_date",
            endpoint="submissions",
            params={
                "tags": f"story,author_{username.strip()}",
                "hitsPerPage": page_size,
                "page": 0,
            },
        )

    def get_comments(self, username: str, *, page_size: int) -> HackerNewsAPIResponse:
        return self._request(
            "GET",
            "/search_by_date",
            endpoint="comments",
            params={
                "tags": f"comment,author_{username.strip()}",
                "hitsPerPage": page_size,
                "page": 0,
            },
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> HackerNewsAPIResponse:
        url = f"{self.base_url}{path}"
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 2):
            start = time.perf_counter()
            try:
                response = self._client.request(
                    method, url, params=params, headers=self._headers()
                )
                latency_ms = (time.perf_counter() - start) * 1000
                body = self._parse_body(response)
                self._log_response(endpoint, response, latency_ms, attempt)
                self._raise_for_response(response, body)
                self._raise_if_user_not_found(endpoint, body)
                return HackerNewsAPIResponse(
                    endpoint=endpoint,
                    request_url=str(response.url),
                    request_params=params or {},
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    body=body,
                    latency_ms=latency_ms,
                    fetched_at=datetime.now(UTC),
                )
            except HackerNewsUserNotFoundError:
                raise
            except HackerNewsRateLimitError:
                raise
            except HackerNewsAPIError as exc:
                last_error = exc
                if (
                    not self._is_retryable_status(exc.status_code)
                    or attempt > self.max_retries
                ):
                    raise
            except httpx.TimeoutException as exc:
                last_error = exc
                logger.warning(
                    "hackernews_request_timeout",
                    extra={"endpoint": endpoint, "url": url, "attempt": attempt},
                )
                if attempt > self.max_retries:
                    raise HackerNewsRequestError(
                        f"Hacker News request timed out for {endpoint}"
                    ) from exc
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "hackernews_request_failed",
                    extra={
                        "endpoint": endpoint,
                        "url": url,
                        "attempt": attempt,
                        "error": str(exc),
                    },
                )
                if attempt > self.max_retries:
                    raise HackerNewsRequestError(
                        f"Hacker News request failed for {endpoint}"
                    ) from exc

            self._sleep_before_retry(attempt)

        raise HackerNewsRequestError(
            f"Hacker News request failed for {endpoint}"
        ) from last_error

    def _headers(self) -> dict[str, str]:
        return {
            "Accept": "application/json",
            "User-Agent": "dev-profile-unifier",
        }

    def _raise_for_response(self, response: httpx.Response, body: object) -> None:
        if response.status_code == 404:
            raise HackerNewsUserNotFoundError(
                "Hacker News user was not found.", status_code=404, response_body=body
            )
        if response.status_code == 429:
            raise HackerNewsRateLimitError(
                "Hacker News API rate limit exceeded.",
                status_code=429,
                response_body=body,
            )
        if response.status_code >= 400:
            raise HackerNewsAPIError(
                f"Hacker News API returned HTTP {response.status_code}.",
                status_code=response.status_code,
                response_body=body,
            )

    def _raise_if_user_not_found(self, endpoint: str, body: object) -> None:
        if endpoint != "user_profile" or not isinstance(body, dict):
            return
        if not self._profile_username(body):
            raise HackerNewsUserNotFoundError(
                "Hacker News user was not found.", response_body=body
            )

    def _profile_username(self, body: dict[str, Any]) -> str | None:
        username = body.get("username") or body.get("id")
        if isinstance(username, str) and username.strip():
            return username
        return None

    def _parse_body(self, response: httpx.Response) -> dict[str, Any] | list[Any]:
        if not response.content:
            return {}

        content_type = response.headers.get("content-type", "")
        if not self._is_json_content_type(content_type):
            raise HackerNewsAPIError(
                "Hacker News returned a non-JSON response.",
                status_code=response.status_code,
                response_body={
                    "content_type": content_type,
                    "body_preview": response.text[:500],
                },
            )

        try:
            parsed = response.json()
        except ValueError as exc:
            raise HackerNewsAPIError(
                "Hacker News returned invalid JSON.",
                status_code=response.status_code,
                response_body={
                    "content_type": content_type,
                    "body_preview": response.text[:500],
                },
            ) from exc

        if isinstance(parsed, (dict, list)):
            return parsed
        return {"value": parsed}

    def _is_json_content_type(self, content_type: str) -> bool:
        normalized = content_type.lower()
        return "application/json" in normalized or "+json" in normalized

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
            "hackernews_api_response",
            extra={
                "endpoint": endpoint,
                "status_code": response.status_code,
                "latency_ms": round(latency_ms, 2),
                "attempt": attempt,
            },
        )
