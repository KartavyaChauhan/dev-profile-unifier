"""LLM verification exception hierarchy."""

from __future__ import annotations


class LLMVerificationError(Exception):
    """Base class for LLM verification failures."""


class GeminiConfigurationError(LLMVerificationError):
    """Raised when Gemini client configuration is invalid."""


class GeminiRequestError(LLMVerificationError):
    """Raised when Gemini HTTP request fails before a usable response is returned."""


class GeminiAPIError(LLMVerificationError):
    """Raised for non-successful Gemini API responses."""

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


class GeminiResponseValidationError(LLMVerificationError):
    """Raised when Gemini output is malformed or does not match schema."""
