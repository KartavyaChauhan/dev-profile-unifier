"""Run Stack Overflow ingestion directly without FastAPI."""

from __future__ import annotations

from app.stackoverflow.service import StackOverflowIngestionService


def main() -> None:
	service = StackOverflowIngestionService()
	result = service.ingest_username("22656")
	print(result.model_dump_json(indent=2))


if __name__ == "__main__":
	main()
