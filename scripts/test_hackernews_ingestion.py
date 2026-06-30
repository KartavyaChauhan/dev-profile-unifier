"""Run Hacker News ingestion directly without FastAPI."""

from __future__ import annotations

import logging

from app.hackernews.service import HackerNewsIngestionService

logger = logging.getLogger(__name__)


def main() -> None:
    service = HackerNewsIngestionService()
    result = service.ingest_username("pg")
    logger.info("hackernews_ingestion_result\n%s", result.model_dump_json(indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
