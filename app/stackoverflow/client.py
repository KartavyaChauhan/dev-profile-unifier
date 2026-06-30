"""Reusable Stack Exchange API client for Stack Overflow ingestion."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

import httpx

from app.ingestion.providers import ProviderClient, ProviderInfo
from app.stackoverflow.constants import STACKOVERFLOW_PROVIDER
from app.stackoverflow.exceptions import (
    StackOverflowAPIError,
    StackOverflowConfigurationError,
    StackOverflowRateLimitError,
    StackOverflowRequestError,
    StackOverflowUserNotFoundError,
)
from app.stackoverflow.schemas import StackOverflowAPIResponse
from app.utils.config import settings

logger = logging.getLogger(__name__)


class StackOverflowClient(ProviderClient):
    """HTTP-only Stack Exchange API client.

    The public Stack Exchange API identifies users by numeric user ID. For
    convenience, this client accepts either a numeric ID or a display-name search
    string and resolves it before fetching activity payloads.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        site: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        backoff_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = (
            api_key if api_key is not None else settings.stackoverflow_api_key
        )
        self.base_url = (base_url or settings.stackoverflow_base_url).rstrip("/")
        self.site = site or settings.stackoverflow_site
        self.timeout_seconds = (
            timeout_seconds or settings.stackoverflow_api_timeout_seconds
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else settings.stackoverflow_api_max_retries
        )
        self.backoff_seconds = (
            backoff_seconds or settings.stackoverflow_api_backoff_seconds
        )
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=self.timeout_seconds)

        if not self.base_url:
            raise StackOverflowConfigurationError(
                "Stack Overflow API base URL is required."
            )
        if not self.site:
            raise StackOverflowConfigurationError(
                "Stack Overflow API site is required."
            )

    @property
    def provider(self) -> ProviderInfo:
        return STACKOVERFLOW_PROVIDER

    def close(self) -> None:
        """Close the underlying HTTP client when this instance owns it."""

        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "StackOverflowClient":
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def fetch_all(self, username: str) -> list[StackOverflowAPIResponse]:
        """Fetch profile, activity, and metadata for one Stack Overflow user."""

        profile_responses = self.fetch_profile(username)
        user_id = self._user_id_from_profile_response(profile_responses[-1])
        return [
            *profile_responses,
            *self.fetch_activity(str(user_id)),
            *self.fetch_metadata(str(user_id)),
        ]

    def fetch_profile(self, username: str) -> list[StackOverflowAPIResponse]:
        if username.strip().isdigit():
            return [self.get_user(int(username.strip()))]
        search_response = self.search_users_by_display_name(username)
        user_id = self._user_id_from_profile_response(search_response)
        return [search_response, self.get_user(user_id)]

    def fetch_activity(self, username: str) -> list[StackOverflowAPIResponse]:
        user_id = self._resolve_user_id(username)
        page_size = settings.stackoverflow_activity_page_size
        return [
            self.get_top_questions(user_id, page_size=page_size),
            self.get_top_answers(user_id, page_size=page_size),
        ]

    def fetch_metadata(self, username: str) -> list[StackOverflowAPIResponse]:
        user_id = self._resolve_user_id(username)
        page_size = settings.stackoverflow_activity_page_size
        return [
            self.get_top_tags(user_id, page_size=page_size),
            self.get_badges(user_id, page_size=page_size),
            self.get_reputation_history(user_id, page_size=page_size),
        ]

    def get_user(self, user_id: int) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            f"/users/{user_id}",
            endpoint="user_profile",
            params={"filter": "withbody"},
        )

    def search_users_by_display_name(
        self, display_name: str
    ) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            "/users",
            endpoint="user_search",
            params={
                "inname": display_name.strip(),
                "pagesize": 1,
                "sort": "reputation",
                "order": "desc",
                "filter": "withbody",
            },
        )

    def get_top_tags(self, user_id: int, *, page_size: int) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            f"/users/{user_id}/top-tags",
            endpoint="top_tags",
            params={"pagesize": page_size},
        )

    def get_top_questions(
        self, user_id: int, *, page_size: int
    ) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            f"/users/{user_id}/questions",
            endpoint="top_questions",
            params={
                "pagesize": page_size,
                "order": "desc",
                "sort": "votes",
                "filter": "withbody",
            },
        )

    def get_top_answers(
        self, user_id: int, *, page_size: int
    ) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            f"/users/{user_id}/answers",
            endpoint="top_answers",
            params={
                "pagesize": page_size,
                "order": "desc",
                "sort": "votes",
                "filter": "withbody",
            },
        )

    def get_badges(self, user_id: int, *, page_size: int) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            f"/users/{user_id}/badges",
            endpoint="badges",
            params={"pagesize": page_size, "order": "desc", "sort": "rank"},
        )

    def get_reputation_history(
        self, user_id: int, *, page_size: int
    ) -> StackOverflowAPIResponse:
        return self._request(
            "GET",
            f"/users/{user_id}/reputation-history",
            endpoint="reputation_history",
            params={"pagesize": page_size},
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> StackOverflowAPIResponse:
        url = f"{self.base_url}{path}"
        request_params = self._params(params)
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 2):
            start = time.perf_counter()
            try:
                response = self._client.request(method, url, params=request_params)
                latency_ms = (time.perf_counter() - start) * 1000
                body = self._parse_body(response)
                self._log_response(endpoint, response, body, latency_ms, attempt)
                self._raise_for_response(response, body)
                self._raise_for_api_errors(body)
                self._respect_backoff(body)
                return StackOverflowAPIResponse(
                    endpoint=endpoint,
                    request_url=str(response.url),
                    request_params=request_params,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    body=body,
                    latency_ms=latency_ms,
                    fetched_at=datetime.now(UTC),
                )
            except StackOverflowUserNotFoundError:
                raise
            except StackOverflowRateLimitError:
                raise
            except StackOverflowAPIError as exc:
                last_error = exc
                if (
                    not self._is_retryable_status(exc.status_code)
                    or attempt > self.max_retries
                ):
                    raise
            except httpx.TimeoutException as exc:
                last_error = exc
                logger.warning(
                    "stackoverflow_request_timeout",
                    extra={"endpoint": endpoint, "url": url, "attempt": attempt},
                )
                if attempt > self.max_retries:
                    raise StackOverflowRequestError(
                        f"Stack Overflow request timed out for {endpoint}"
                    ) from exc
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "stackoverflow_request_failed",
                    extra={
                        "endpoint": endpoint,
                        "url": url,
                        "attempt": attempt,
                        "error": str(exc),
                    },
                )
                if attempt > self.max_retries:
                    raise StackOverflowRequestError(
                        f"Stack Overflow request failed for {endpoint}"
                    ) from exc

            self._sleep_before_retry(attempt)

        raise StackOverflowRequestError(
            f"Stack Overflow request failed for {endpoint}"
        ) from last_error

    def _params(self, params: dict[str, Any] | None) -> dict[str, Any]:
        request_params = {"site": self.site, **(params or {})}
        if self.api_key:
            request_params["key"] = self.api_key
        return request_params

    def _raise_for_response(self, response: httpx.Response, body: object) -> None:
        if response.status_code in {400, 404} and self._error_name(body) == "no_method":
            raise StackOverflowAPIError(
                "Stack Exchange API method was not found.",
                status_code=response.status_code,
                response_body=body,
            )
        if response.status_code in {402, 403, 429}:
            raise StackOverflowRateLimitError(
                "Stack Exchange API quota or throttle limit was reached.",
                status_code=response.status_code,
                backoff_seconds=self._backoff(body),
                response_body=body,
            )
        if response.status_code >= 400:
            raise StackOverflowAPIError(
                f"Stack Exchange API returned HTTP {response.status_code}.",
                status_code=response.status_code,
                response_body=body,
            )

    def _raise_for_api_errors(self, body: dict[str, Any] | list[Any]) -> None:
        if not isinstance(body, dict) or "error_id" not in body:
            return
        error_name = str(body.get("error_name", "api_error"))
        error_message = str(body.get("error_message", "Stack Exchange API error."))
        if error_name in {
            "throttle_violation",
            "access_token_required",
            "key_required",
        }:
            raise StackOverflowRateLimitError(
                error_message,
                status_code=None,
                backoff_seconds=self._backoff(body),
                response_body=body,
            )
        raise StackOverflowAPIError(error_message, response_body=body)

    def _respect_backoff(self, body: dict[str, Any] | list[Any]) -> None:
        backoff = self._backoff(body)
        if backoff is not None:
            logger.warning(
                "stackoverflow_backoff_requested", extra={"backoff_seconds": backoff}
            )
            time.sleep(backoff)

    def _parse_body(self, response: httpx.Response) -> dict[str, Any] | list[Any]:
        if not response.content:
            return {}
        parsed = response.json()
        if isinstance(parsed, (dict, list)):
            return parsed
        return {"value": parsed}

    def _resolve_user_id(self, username: str) -> int:
        if username.strip().isdigit():
            return int(username.strip())
        return self._user_id_from_profile_response(
            self.search_users_by_display_name(username)
        )

    def _user_id_from_profile_response(self, response: StackOverflowAPIResponse) -> int:
        if not isinstance(response.body, dict):
            raise StackOverflowUserNotFoundError(
                "Stack Overflow user response was not an object."
            )
        items = response.body.get("items", [])
        if not items:
            raise StackOverflowUserNotFoundError(
                "Stack Overflow user was not found.", response_body=response.body
            )
        user_id = items[0].get("user_id")
        if not isinstance(user_id, int):
            raise StackOverflowUserNotFoundError(
                "Stack Overflow user response did not contain a user_id.",
                response_body=response.body,
            )
        return user_id

    def _is_retryable_status(self, status_code: int | None) -> bool:
        return status_code in {408, 429, 500, 502, 503, 504}

    def _sleep_before_retry(self, attempt: int) -> None:
        time.sleep(self.backoff_seconds * (2 ** (attempt - 1)))

    def _error_name(self, body: object) -> str | None:
        if isinstance(body, dict) and body.get("error_name"):
            return str(body["error_name"])
        return None

    def _backoff(self, body: object) -> int | None:
        if isinstance(body, dict) and isinstance(body.get("backoff"), int):
            return int(body["backoff"])
        return None

    def _log_response(
        self,
        endpoint: str,
        response: httpx.Response,
        body: object,
        latency_ms: float,
        attempt: int,
    ) -> None:
        quota_remaining = (
            body.get("quota_remaining") if isinstance(body, dict) else None
        )
        backoff = body.get("backoff") if isinstance(body, dict) else None
        logger.info(
            "stackoverflow_api_response",
            extra={
                "endpoint": endpoint,
                "status_code": response.status_code,
                "latency_ms": round(latency_ms, 2),
                "attempt": attempt,
                "quota_remaining": quota_remaining,
                "backoff_seconds": backoff,
            },
        )
