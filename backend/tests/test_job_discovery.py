from __future__ import annotations

from conftest import login


def test_local_session_is_persistent_and_creates_empty_workspace(client):
    response = client.post("/api/v1/auth/local-session")
    assert response.status_code == 204
    cookie = response.headers.get("set-cookie", "")
    assert "career_session=" in cookie
    assert "Max-Age=315360000" in cookie
    assert "HttpOnly" in cookie
    profile = client.get("/api/v1/me")
    assert profile.status_code == 200
    assert profile.json()["user"]["email"] == "local@example.com"
    assert profile.json()["profile"]["target_role"] is None


def test_official_snapshot_sync_is_idempotent(client):
    login(client)
    first = client.post("/api/v1/job-discovery/sync", json={"source_ids": []})
    assert first.status_code == 200, first.text
    assert first.json()["inserted"] == 34
    assert first.json()["mode"] == "official_snapshot"

    second = client.post("/api/v1/job-discovery/sync", json={"source_ids": []})
    assert second.status_code == 200
    assert second.json()["inserted"] == 0
    assert second.json()["skipped"] == 34

    sources = client.get("/api/v1/job-discovery/sources")
    assert sources.status_code == 200
    assert {item["source_id"] for item in sources.json()["items"]} == {
        "SRC-TENCENT-CAREERS-PUBLIC",
        "SRC-NETEASE-CAREERS-PUBLIC",
    }


def test_discovery_matching_save_and_no_probability_language(client):
    login(client)
    client.post("/api/v1/job-discovery/sync", json={"source_ids": []})
    response = client.get(
        "/api/v1/job-discovery",
        params={
            "role_family": "product",
            "breadth": "expanded",
            "limit": 20,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source_notice"].startswith("仅使用项目内已验证")
    assert body["items"]
    assert body["companies"]
    assert all(item["source_url"].startswith("https://") for item in body["items"])
    assert "录用概率" not in response.text
    assert "通过率" not in response.text
    assert all(item["mode"] == "local_rule" for item in body["items"])

    listing_id = body["items"][0]["id"]
    saved = client.post(f"/api/v1/job-discovery/{listing_id}/save")
    assert saved.status_code == 201, saved.text
    assert saved.json()["company"]
    duplicate = client.post(f"/api/v1/job-discovery/{listing_id}/save")
    assert duplicate.status_code == 201
    assert duplicate.json()["id"] == saved.json()["id"]
