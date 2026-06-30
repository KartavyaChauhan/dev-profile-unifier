from __future__ import annotations


def test_admin_pipeline_runs(client):
    response = client.get("/admin/pipeline-runs")
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["request_id"] == "req-1"
    assert payload["items"][0]["ingestion_run_count"] == 1


def test_admin_ingestions(client):
    response = client.get("/admin/ingestions")
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["id"] == "ing-1"


def test_admin_entity_resolution(client):
    response = client.get("/admin/entity-resolution")
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["id"] == "res-1"


def test_admin_llm_summaries(client):
    response = client.get("/admin/llm-summaries")
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["id"] == "llm-1"


def test_admin_errors_empty(client):
    response = client.get("/admin/errors")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload["items"], list)
