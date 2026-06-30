"""GitHub ingestion exception hierarchy."""

from __future__ import annotations


class GitHubError(Exception):
    """Base class for GitHub ingestion errors."""


class GitHubConfigurationError(GitHubError):
    """Raised when GitHub client configuration is invalid."""


class GitHubRequestError(GitHubError):
    """Raised when an HTTP request fails before a response is available."""


class GitHubAPIError(GitHubError):
    """Raised for non-successful GitHub API responses."""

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


class GitHubRateLimitError(GitHubAPIError):
    """Raised when GitHub rate limits prevent a request from completing."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        reset_epoch_seconds: int | None = None,
        response_body: object | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code, response_body=response_body)
        self.reset_epoch_seconds = reset_epoch_seconds


class GitHubUserNotFoundError(GitHubAPIError):
    """Raised when the requested GitHub user does not exist."""


class GitHubIngestionError(GitHubError):
    """Raised when persistence or normalization fails during ingestion."""
