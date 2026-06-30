"""Run Dev.to ingestion directly without FastAPI."""

from __future__ import annotations

import logging

from app.devto.service import DevToIngestionService

logger = logging.getLogger(__name__)


def main() -> None:
    service = DevToIngestionService()
    result = service.ingest_username("ben")
    logger.info("devto_ingestion_result\n%s", result.model_dump_json(indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
