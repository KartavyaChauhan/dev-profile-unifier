"""Pipeline orchestration exception hierarchy."""

from __future__ import annotations


class PipelineError(Exception):
    """Base error for the production orchestration pipeline."""


class PipelineConfigurationError(PipelineError):
    """Raised when pipeline dependencies are misconfigured."""


class PipelineExecutionError(PipelineError):
    """Raised when a fatal pipeline stage cannot continue."""
