"""Run Stack Overflow ingestion directly without FastAPI."""

from __future__ import annotations

import logging

from app.stackoverflow.service import StackOverflowIngestionService

logger = logging.getLogger(__name__)


def main() -> None:
    service = StackOverflowIngestionService()
    result = service.ingest_username("22656")
    logger.info("stackoverflow_ingestion_result\n%s", result.model_dump_json(indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
