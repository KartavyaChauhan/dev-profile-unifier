"""Compatibility imports for the Hacker News ingestion layer."""

from app.hackernews.client import HackerNewsClient
from app.hackernews.service import HackerNewsIngestionService

__all__ = ["HackerNewsClient", "HackerNewsIngestionService"]
