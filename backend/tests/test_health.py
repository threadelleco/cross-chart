def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["app"] == "Threadelle Crochet Pattern Studio"


def test_root_points_to_health(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["health"] == "/api/health"


def test_cors_allows_frontend_origin(client):
    r = client.get("/api/health", headers={"Origin": "http://localhost:3000"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_system_status_never_exposes_secrets(client):
    r = client.get("/api/system/status")
    assert r.status_code == 200
    assert "test-secret-should-never-leak" not in r.text
    image = r.json()["providers"]["image"]
    assert image["api_key_present"] is True
    assert image["adapter_available"] is False
    assert image["verified"] is False
