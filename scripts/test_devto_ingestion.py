"""Run Dev.to ingestion directly without FastAPI."""

from __future__ import annotations

from app.devto.service import DevToIngestionService


def main() -> None:
	service = DevToIngestionService()
	result = service.ingest_username("ben")
	print(result.model_dump_json(indent=2))


if __name__ == "__main__":
	main()
