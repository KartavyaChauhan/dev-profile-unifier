"""Gemini HTTP client with retries, timeout, and strict JSON validation."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx
from pydantic import ValidationError

from app.llm.exceptions import (
    GeminiAPIError,
    GeminiConfigurationError,
    GeminiRequestError,
    GeminiResponseValidationError,
)
from app.llm.schemas import GeminiClientResult, GeminiUsage, GeminiVerificationPayload
from app.llm.utils import extract_json_object
from app.utils.config import settings

logger = logging.getLogger(__name__)


class GeminiClient:
    """Typed wrapper around Gemini generateContent API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model_name: str | None = None,
        fallback_models: list[str] | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        backoff_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.gemini_api_key
        self.base_url = (base_url or settings.gemini_api_base_url).rstrip("/")
        self.model_name = model_name or settings.gemini_model_name
        self.timeout_seconds = timeout_seconds or settings.gemini_api_timeout_seconds
        self.max_retries = (
            max_retries if max_retries is not None else settings.gemini_api_max_retries
        )
        self.backoff_seconds = backoff_seconds or settings.gemini_api_backoff_seconds
        self.fallback_models = fallback_models or _fallback_models_from_settings()
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=self.timeout_seconds)

        if not self.api_key:
            raise GeminiConfigurationError("Gemini API key is required.")
        if not self.base_url:
            raise GeminiConfigurationError("Gemini API base URL is required.")
        if not self.model_name:
            raise GeminiConfigurationError("Gemini model name is required.")

    @property
    def provider(self) -> str:
        return "google"

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "GeminiClient":
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def verify(self, *, prompt: str) -> GeminiClientResult:
        """Submit verification prompt and return validated JSON output."""

        params = {"key": self.api_key}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.1,
            },
        }

        model_chain = [
            self.model_name,
            *[model for model in self.fallback_models if model != self.model_name],
        ]
        last_error: Exception | None = None
        for model in model_chain:
            result, error = self._verify_with_model(
                model=model, params=params, payload=payload
            )
            if result is not None:
                if model != self.model_name:
                    logger.info(
                        "gemini_fallback_model_used",
                        extra={
                            "primary_model": self.model_name,
                            "fallback_model": model,
                        },
                    )
                return result
            last_error = error
            if error is not None and not _is_fallback_worthy_error(error):
                raise error

        raise GeminiRequestError(
            "Gemini request failed after retries and fallback chain."
        ) from last_error

    def _verify_with_model(
        self,
        *,
        model: str,
        params: dict[str, str],
        payload: dict[str, Any],
    ) -> tuple[GeminiClientResult | None, Exception | None]:
        url = f"{self.base_url}/models/{model}:generateContent"
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 2):
            try:
                return self._run_single_attempt(
                    url=url,
                    params=params,
                    payload=payload,
                    attempt=attempt,
                    model=model,
                ), None
            except GeminiResponseValidationError as exc:
                return None, exc
            except (GeminiAPIError, httpx.TimeoutException, httpx.HTTPError) as exc:
                last_error, should_retry = self._normalize_attempt_error(
                    exc=exc, model=model, attempt=attempt
                )
                if not should_retry:
                    return None, last_error

            if attempt <= self.max_retries:
                time.sleep(self.backoff_seconds * (2 ** (attempt - 1)))

        return None, last_error

    def _run_single_attempt(
        self,
        *,
        url: str,
        params: dict[str, str],
        payload: dict[str, Any],
        attempt: int,
        model: str,
    ) -> GeminiClientResult:
        started = time.perf_counter()
        response = self._client.post(url, params=params, json=payload)
        latency_ms = (time.perf_counter() - started) * 1000
        body = self._parse_body(response)
        self._log_response(response.status_code, latency_ms, attempt, model)
        self._raise_for_response(response.status_code, body)
        return self._to_client_result(body=body, latency_ms=latency_ms, model=model)

    def _normalize_attempt_error(
        self,
        *,
        exc: Exception,
        model: str,
        attempt: int,
    ) -> tuple[Exception, bool]:
        if isinstance(exc, GeminiAPIError):
            if not _is_retryable_status(exc.status_code) or attempt > self.max_retries:
                return exc, False
            return exc, True

        if isinstance(exc, httpx.TimeoutException):
            logger.warning("gemini_timeout", extra={"attempt": attempt, "model": model})
            if attempt > self.max_retries:
                return GeminiRequestError(f"Gemini timeout for model {model}"), False
            return exc, True

        logger.warning(
            "gemini_request_failed",
            extra={"attempt": attempt, "model": model, "error": str(exc)},
        )
        if attempt > self.max_retries:
            return GeminiRequestError(f"Gemini request failed for model {model}"), False
        return exc, True

    def _to_client_result(
        self, *, body: dict[str, Any], latency_ms: float, model: str
    ) -> GeminiClientResult:
        text = self._extract_text(body)
        try:
            parsed = extract_json_object(text)
            payload = GeminiVerificationPayload.model_validate(parsed)
        except (ValueError, ValidationError) as exc:
            raise GeminiResponseValidationError(
                f"Gemini output failed validation: {exc}"
            ) from exc

        usage_metadata = body.get("usageMetadata") if isinstance(body, dict) else None
        usage = GeminiUsage(
            prompt_tokens=_int_or_none(usage_metadata, "promptTokenCount"),
            completion_tokens=_int_or_none(usage_metadata, "candidatesTokenCount"),
            total_tokens=_int_or_none(usage_metadata, "totalTokenCount"),
        )
        return GeminiClientResult(
            payload=payload,
            raw_response=body,
            latency_ms=latency_ms,
            usage=usage,
            provider=self.provider,
            model=model,
        )

    def _extract_text(self, body: dict[str, Any]) -> str:
        candidates = body.get("candidates", []) if isinstance(body, dict) else []
        if not isinstance(candidates, list) or not candidates:
            raise GeminiResponseValidationError(
                "Gemini response contained no candidates."
            )

        candidate = candidates[0]
        if not isinstance(candidate, dict):
            raise GeminiResponseValidationError(
                "Gemini candidate payload is malformed."
            )

        content = candidate.get("content", {})
        parts = content.get("parts", []) if isinstance(content, dict) else []
        if not isinstance(parts, list) or not parts:
            raise GeminiResponseValidationError("Gemini response has no text parts.")

        first_part = parts[0]
        if not isinstance(first_part, dict) or not isinstance(
            first_part.get("text"), str
        ):
            raise GeminiResponseValidationError("Gemini response text is missing.")
        return first_part["text"]

    def _parse_body(self, response: httpx.Response) -> dict[str, Any]:
        if not response.content:
            return {}
        parsed = response.json()
        if isinstance(parsed, dict):
            return parsed
        return {"value": parsed}

    def _raise_for_response(self, status_code: int, body: dict[str, Any]) -> None:
        if status_code >= 400:
            raise GeminiAPIError(
                f"Gemini API returned HTTP {status_code}.",
                status_code=status_code,
                response_body=body,
            )

    def _log_response(
        self, status_code: int, latency_ms: float, attempt: int, model: str
    ) -> None:
        logger.info(
            "gemini_api_response",
            extra={
                "provider": self.provider,
                "model": model,
                "status_code": status_code,
                "latency_ms": round(latency_ms, 2),
                "attempt": attempt,
            },
        )


def _int_or_none(payload: object, key: str) -> int | None:
    if not isinstance(payload, dict):
        return None
    value = payload.get(key)
    if isinstance(value, int):
        return value
    return None


def _fallback_models_from_settings() -> list[str]:
    value = settings.gemini_fallback_models.strip()
    if not value:
        return []
    return [model.strip() for model in value.split(",") if model.strip()]


def _is_retryable_status(status_code: int | None) -> bool:
    return status_code in {408, 429, 500, 502, 503, 504}


def _is_fallback_worthy_error(error: Exception | None) -> bool:
    if isinstance(error, GeminiAPIError):
        return _is_retryable_status(error.status_code)
    if isinstance(error, GeminiRequestError):
        return True
    return False
