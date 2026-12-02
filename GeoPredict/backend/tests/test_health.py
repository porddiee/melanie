from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "GeoPredict API"
    assert payload["status"] == "running"


def test_health_check() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "GeoPredict API"
    assert "timestamp" in payload


def test_readiness_check() -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["checks"]["ml_stack"]["status"] == "ok"
    assert "pandas" in payload["checks"]["ml_stack"]
    assert "numpy" in payload["checks"]["ml_stack"]
    assert "scikit_learn" in payload["checks"]["ml_stack"]


def test_not_found_error_format() -> None:
    response = client.get("/api/v1/nonexistent-endpoint")
    assert response.status_code == 404
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "HTTP_404"
    assert "timestamp" in payload
