"""Dev.to provider exception hierarchy."""

from __future__ import annotations


class DevToError(Exception):
    """Base class for Dev.to ingestion errors."""


class DevToConfigurationError(DevToError):
    """Raised when Dev.to client configuration is invalid."""


class DevToRequestError(DevToError):
    """Raised when an HTTP request fails before a response is available."""


class DevToAPIError(DevToError):
    """Raised for non-successful Dev.to API responses."""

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


class DevToRateLimitError(DevToAPIError):
    """Raised when Dev.to throttles requests."""


class DevToUserNotFoundError(DevToAPIError):
    """Raised when the requested Dev.to user does not exist."""
