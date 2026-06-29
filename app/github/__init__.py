"""GitHub ingestion package."""

from app.github.client import GitHubClient
from app.github.service import GitHubIngestionService

__all__ = ["GitHubClient", "GitHubIngestionService"]
