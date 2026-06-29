"""Default provider registration for ingestion orchestration."""

from __future__ import annotations

from app.github.client import GitHubClient
from app.github.mapper import GitHubMapper
from app.ingestion.orchestrator import IngestionOrchestrator, SessionFactory
from app.ingestion.providers import ProviderPipeline
from app.ingestion.repository import IngestionRepository
from app.stackoverflow.client import StackOverflowClient
from app.stackoverflow.mapper import StackOverflowMapper


def default_provider_pipelines() -> list[ProviderPipeline]:
	"""Return all provider pipelines available in this application."""

	return [
		ProviderPipeline(client=GitHubClient(), mapper=GitHubMapper()),
		ProviderPipeline(client=StackOverflowClient(), mapper=StackOverflowMapper()),
	]


def build_default_ingestion_orchestrator(
	*,
	repository: IngestionRepository | None = None,
	session_factory: SessionFactory | None = None,
) -> IngestionOrchestrator:
	"""Build an orchestrator registered with every implemented provider."""

	return IngestionOrchestrator(
		providers=default_provider_pipelines(),
		repository=repository,
		session_factory=session_factory,
	)
