from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_summary_national() -> None:
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["database_connected"] is True
    assert payload["stats"]["total_regions"] == 18
    assert payload["stats"]["total_provinces"] == 82
    assert payload["stats"]["available_datasets"] >= 3
    assert payload["stats"]["completed_analyses"] >= 0
    assert payload["regional_overview"]["psgc_code"] == "0000000000"
    assert payload["regional_overview"]["name"] == "Philippines"
    assert isinstance(payload["recent_activities"], list)


def test_dashboard_summary_by_region_nir() -> None:
    response = client.get(
        "/api/v1/dashboard/summary",
        params={"region_code": "1800000000"},
    )
    assert response.status_code == 200
    payload = response.json()
    overview = payload["regional_overview"]
    assert overview["psgc_code"] == "1800000000"
    assert "Negros Island Region" in overview["name"]
    assert overview["province_count"] == 3
    assert overview["municipality_count"] > 0


def test_dashboard_summary_unknown_region_returns_404() -> None:
    response = client.get(
        "/api/v1/dashboard/summary",
        params={"region_code": "9999999999"},
    )
    assert response.status_code == 404
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "REGION_NOT_FOUND"
