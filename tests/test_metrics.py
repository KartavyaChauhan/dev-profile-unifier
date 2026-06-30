from __future__ import annotations


def test_metrics(client):
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    payload = response.json()
    assert payload["app"] == "dev-profile-unifier"
    assert "metrics" in payload
    assert payload["metrics"]["requests_total"] >= 1
