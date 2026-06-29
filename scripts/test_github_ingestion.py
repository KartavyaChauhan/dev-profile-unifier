"""Run GitHub ingestion directly without FastAPI."""

from __future__ import annotations

from app.github.service import GitHubIngestionService


def main() -> None:
	service = GitHubIngestionService()
	result = service.ingest_username("this-user-definitely-does-not-exist-987654321")
	print(result.model_dump_json(indent=2))


if __name__ == "__main__":
	main()
