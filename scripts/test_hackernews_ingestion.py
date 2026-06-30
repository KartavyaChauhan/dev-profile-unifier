"""Run Hacker News ingestion directly without FastAPI."""

from __future__ import annotations

from app.hackernews.service import HackerNewsIngestionService


def main() -> None:
	service = HackerNewsIngestionService()
	result = service.ingest_username("pg")
	print(result.model_dump_json(indent=2))


if __name__ == "__main__":
	main()
