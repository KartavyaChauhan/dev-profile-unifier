"""Stack Overflow provider exception hierarchy."""

from __future__ import annotations


class StackOverflowError(Exception):
    """Base class for Stack Overflow ingestion errors."""


class StackOverflowConfigurationError(StackOverflowError):
    """Raised when Stack Overflow client configuration is invalid."""


class StackOverflowRequestError(StackOverflowError):
    """Raised when an HTTP request fails before a response is available."""


class StackOverflowAPIError(StackOverflowError):
    """Raised for non-successful Stack Exchange API responses."""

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


class StackOverflowRateLimitError(StackOverflowAPIError):
    """Raised when Stack Exchange throttling prevents a request."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        backoff_seconds: int | None = None,
        response_body: object | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code, response_body=response_body)
        self.backoff_seconds = backoff_seconds


class StackOverflowUserNotFoundError(StackOverflowAPIError):
    """Raised when no Stack Overflow user matches the provided identifier."""
