"""Compatibility imports for the Stack Overflow ingestion layer."""

from app.stackoverflow.client import StackOverflowClient
from app.stackoverflow.service import StackOverflowIngestionService

__all__ = ["StackOverflowClient", "StackOverflowIngestionService"]
