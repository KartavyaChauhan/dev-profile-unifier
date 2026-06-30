"""Shared API exception classes."""

from __future__ import annotations


class APIException(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(APIException):
    def __init__(self, *, resource: str, value: str) -> None:
        super().__init__(
            code="not_found",
            message=f"{resource} '{value}' was not found.",
            status_code=404,
            details={"resource": resource, "value": value},
        )
