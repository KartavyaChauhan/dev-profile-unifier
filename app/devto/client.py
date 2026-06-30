"""Reusable Dev.to REST API client."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

import httpx

from app.devto.constants import DEVTO_PROVIDER
from app.devto.exceptions import (
    DevToAPIError,
    DevToConfigurationError,
    DevToRateLimitError,
    DevToRequestError,
    DevToUserNotFoundError,
)
from app.devto.schemas import DevToAPIResponse
from app.ingestion.providers import ProviderClient, ProviderInfo
from app.utils.config import settings

logger = logging.getLogger(__name__)


class DevToClient(ProviderClient):
    """HTTP-only client for public Dev.to API endpoints."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        backoff_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = (base_url or settings.devto_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds or settings.devto_api_timeout_seconds
        self.max_retries = (
            max_retries if max_retries is not None else settings.devto_api_max_retries
        )
        self.backoff_seconds = backoff_seconds or settings.devto_api_backoff_seconds
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=self.timeout_seconds)

        if not self.base_url:
            raise DevToConfigurationError("Dev.to API base URL is required.")

    @property
    def provider(self) -> ProviderInfo:
        return DEVTO_PROVIDER

    def close(self) -> None:
        """Close the underlying HTTP client when this instance owns it."""

        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "DevToClient":
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def fetch_profile(self, username: str) -> list[DevToAPIResponse]:
        return [self.get_user(username)]

    def fetch_activity(self, username: str) -> list[DevToAPIResponse]:
        return [
            self.list_articles(username, page_size=settings.devto_articles_page_size)
        ]

    def fetch_metadata(self, username: str) -> list[DevToAPIResponse]:
        return [self.get_profile_image(username)]

    def get_user(self, username: str) -> DevToAPIResponse:
        return self._request(
            "GET",
            "/users/by_username",
            endpoint="user_profile",
            params={"url": username.strip()},
        )

    def list_articles(self, username: str, *, page_size: int) -> DevToAPIResponse:
        return self._request(
            "GET",
            "/articles",
            endpoint="articles",
            params={"username": username.strip(), "per_page": page_size, "page": 1},
        )

    def get_profile_image(self, username: str) -> DevToAPIResponse:
        return self._request(
            "GET",
            f"/profile_images/{username.strip()}",
            endpoint="profile_image",
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> DevToAPIResponse:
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
                return DevToAPIResponse(
                    endpoint=endpoint,
                    request_url=str(response.url),
                    request_params=params or {},
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    body=body,
                    latency_ms=latency_ms,
                    fetched_at=datetime.now(UTC),
                )
            except DevToUserNotFoundError:
                raise
            except DevToRateLimitError:
                raise
            except DevToAPIError as exc:
                last_error = exc
                if (
                    not self._is_retryable_status(exc.status_code)
                    or attempt > self.max_retries
                ):
                    raise
            except httpx.TimeoutException as exc:
                last_error = exc
                logger.warning(
                    "devto_request_timeout",
                    extra={"endpoint": endpoint, "url": url, "attempt": attempt},
                )
                if attempt > self.max_retries:
                    raise DevToRequestError(
                        f"Dev.to request timed out for {endpoint}"
                    ) from exc
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "devto_request_failed",
                    extra={
                        "endpoint": endpoint,
                        "url": url,
                        "attempt": attempt,
                        "error": str(exc),
                    },
                )
                if attempt > self.max_retries:
                    raise DevToRequestError(
                        f"Dev.to request failed for {endpoint}"
                    ) from exc

            self._sleep_before_retry(attempt)

        raise DevToRequestError(f"Dev.to request failed for {endpoint}") from last_error

    def _headers(self) -> dict[str, str]:
        return {
            "Accept": "application/json",
            "User-Agent": "dev-profile-unifier",
        }

    def _raise_for_response(self, response: httpx.Response, body: object) -> None:
        if response.status_code == 404:
            raise DevToUserNotFoundError(
                "Dev.to user was not found.", status_code=404, response_body=body
            )
        if response.status_code == 429:
            raise DevToRateLimitError(
                "Dev.to rate limit exceeded.", status_code=429, response_body=body
            )
        if response.status_code >= 400:
            raise DevToAPIError(
                f"Dev.to API returned HTTP {response.status_code}.",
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
            "devto_api_response",
            extra={
                "endpoint": endpoint,
                "status_code": response.status_code,
                "latency_ms": round(latency_ms, 2),
                "attempt": attempt,
                "rate_limit_remaining": response.headers.get("ratelimit-remaining"),
                "rate_limit_reset": response.headers.get("ratelimit-reset"),
            },
        )
