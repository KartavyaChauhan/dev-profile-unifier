from __future__ import annotations


def test_list_profiles(client):
    response = client.get("/profiles")
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["id"] == "profile-1"
    assert payload["items"][0]["provider"] == "github"


def test_get_profile(client):
    response = client.get("/profiles/profile-1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == "profile-1"
    assert payload["normalized_payload"]["login"] == "octocat"


def test_get_canonical(client):
    response = client.get("/canonical/canonical-1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == "canonical-1"
    assert payload["linked_profiles"] == 1


def test_get_providers(client):
    response = client.get("/providers")
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["slug"] == "github"


def test_get_job(client):
    response = client.get("/jobs/job-1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == "job-1"
    assert payload["status"] == "succeeded"
