from __future__ import annotations


def test_resolve_profile(client):
    response = client.post("/profiles/resolve", json={"identifier": "octocat"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["result"]["request_id"] == "req-1"
    assert payload["result"]["canonical_person_id"] == "canonical-1"
    assert payload["result"]["errors"][0]["provider"] == "stackoverflow"
