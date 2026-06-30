from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_pipeline_orchestrator
from app.database.db import get_db
from app.database.enums import (
    IngestionRunStatus,
    JobStatus,
    ResolutionRunStatus,
    TriggerType,
    CanonicalPersonStatus,
)
from app.main import app
from app.pipeline.schemas import PipelineErrorInfo, PipelineResult


class FakeQuery:
    def __init__(self, items: list) -> None:
        self._items = list(items)

    def join(self, *_args, **_kwargs):
        return self

    def order_by(self, *_args, **_kwargs):
        return self

    def filter(self, *_args, **_kwargs):
        return self

    def count(self) -> int:
        return len(self._items)

    def offset(self, n: int):
        return FakeQuery(self._items[n:])

    def limit(self, n: int):
        return FakeQuery(self._items[:n])

    def all(self):
        return list(self._items)

    def one_or_none(self):
        return self._items[0] if self._items else None


class FakeSession:
    def __init__(self):
        now = datetime.now(timezone.utc)
        self._source = SimpleNamespace(
            id="source-1",
            slug="github",
            name="GitHub",
            base_url="https://api.github.com",
        )
        self._profile = SimpleNamespace(
            id="profile-1",
            data_source_id="source-1",
            external_id="octocat",
            username="octocat",
            display_name="The Octocat",
            profile_url="https://github.com/octocat",
            location="Internet",
            website_url="https://github.blog",
            last_seen_at=now,
            bio="hello",
            avatar_url="https://example.com/avatar.png",
            normalized_payload={"login": "octocat"},
            canonical_link=None,
            created_at=now,
        )
        self._canonical = SimpleNamespace(
            id="canonical-1",
            canonical_display_name="The Octocat",
            canonical_username="octocat",
            canonical_bio="hello",
            canonical_location="Internet",
            canonical_website_url="https://github.blog",
            primary_avatar_url="https://example.com/avatar.png",
            status=CanonicalPersonStatus.ACTIVE,
        )
        self._job = SimpleNamespace(
            id="job-1",
            job_type="pipeline",
            job_id="req-1",
            status=JobStatus.SUCCEEDED,
            started_at=now,
            finished_at=now,
            duration_ms=120,
            error_message=None,
            job_metadata={"request_id": "req-1"},
            created_at=now,
        )
        self._ingestion = SimpleNamespace(
            id="ing-1",
            request_id="req-1",
            status=IngestionRunStatus.SUCCEEDED,
            trigger_type=TriggerType.API_REQUEST,
            started_at=now,
            finished_at=now,
            error_message=None,
            run_metadata={},
            created_at=now,
        )
        self._resolution = SimpleNamespace(
            id="res-1",
            ingestion_run_id="ing-1",
            status=ResolutionRunStatus.SUCCEEDED,
            resolver_version="1.0",
            started_at=now,
            finished_at=now,
            parameters={},
            notes=None,
            created_at=now,
        )
        self._llm = SimpleNamespace(
            id="llm-1",
            canonical_person_id="canonical-1",
            entity_resolution_run_id="res-1",
            summary_text="Summary",
            model_provider="google",
            model_name="gemini-2.5-flash",
            prompt_version="v1",
            created_at=now,
        )

    def query(self, model):
        name = getattr(model, "__name__", "")
        if name == "ExternalProfile":
            return FakeQuery([self._profile])
        if name == "DataSource":
            return FakeQuery([self._source])
        if name == "CanonicalPerson":
            return FakeQuery([self._canonical])
        if name == "CanonicalPersonProfile":
            return FakeQuery([SimpleNamespace()])
        if name == "CanonicalPersonVersion":
            return FakeQuery([SimpleNamespace()])
        if name == "LLMSummary":
            return FakeQuery([self._llm])
        if name == "JobEvent":
            return FakeQuery([self._job])
        if name == "IngestionRun":
            return FakeQuery([self._ingestion])
        if name == "EntityResolutionRun":
            return FakeQuery([self._resolution])
        if name == "AuditEvent":
            return FakeQuery([])
        return FakeQuery([])


class FakeOrchestrator:
    def resolve(self, identifier: str) -> PipelineResult:
        return PipelineResult(
            request_id="req-1",
            duration_ms=12.4,
            providers_attempted=["github", "stackoverflow"],
            providers_succeeded=["github"],
            providers_failed=["stackoverflow"],
            entity_resolution_run_id="res-1",
            canonical_person_id="canonical-1",
            gemini_invoked=True,
            final_confidence=0.88,
            final_decision="match",
            summary_generated=True,
            errors=[
                PipelineErrorInfo(
                    provider="stackoverflow",
                    stage="ingestion",
                    type="temporary",
                    retryable=True,
                    reason="rate limited",
                )
            ],
        )


@pytest.fixture
def client() -> TestClient:
    app.dependency_overrides[get_db] = lambda: FakeSession()
    app.dependency_overrides[get_pipeline_orchestrator] = lambda: FakeOrchestrator()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
