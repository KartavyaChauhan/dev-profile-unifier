"""Run GitHub ingestion directly without FastAPI."""

from __future__ import annotations

import logging

from app.github.service import GitHubIngestionService

logger = logging.getLogger(__name__)


def main() -> None:
    service = GitHubIngestionService()
    result = service.ingest_username("this-user-definitely-does-not-exist-987654321")
    logger.info("github_ingestion_result\n%s", result.model_dump_json(indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
