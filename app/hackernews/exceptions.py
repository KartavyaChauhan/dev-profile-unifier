"""Hacker News provider exception hierarchy."""

from __future__ import annotations


class HackerNewsError(Exception):
    """Base class for Hacker News ingestion errors."""


class HackerNewsConfigurationError(HackerNewsError):
    """Raised when Hacker News client configuration is invalid."""


class HackerNewsRequestError(HackerNewsError):
    """Raised when an HTTP request fails before a response is available."""


class HackerNewsAPIError(HackerNewsError):
    """Raised for non-successful Hacker News API responses."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        response_body: object | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class HackerNewsRateLimitError(HackerNewsAPIError):
    """Raised when the HN search API throttles requests."""


class HackerNewsUserNotFoundError(HackerNewsAPIError):
    """Raised when the requested Hacker News user does not exist."""
