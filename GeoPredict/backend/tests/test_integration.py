from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_canonical_geography_endpoints() -> None:
    r1 = client.get("/api/v1/geography/regions")
    assert r1.status_code == 200
    assert r1.json()["count"] == 18

    r2 = client.get("/api/v1/geography/provinces", params={"region_code": "1800000000"})
    assert r2.status_code == 200
    assert r2.json()["count"] == 3

    r3 = client.get("/api/v1/geography/cities", params={"province_code": "0102800000"})
    assert r3.status_code == 200
    assert r3.json()["count"] > 0


def test_dashboard_includes_real_regional_population_metrics() -> None:
    res = client.get("/api/v1/dashboard/summary", params={"region_code": "1300000000"})
    assert res.status_code == 200
    overview = res.json()["regional_overview"]
    assert overview["has_population_data"] is True
    assert overview["population"] > 0
    assert overview["population_density"] > 0
    assert overview["population_growth"] is not None


def test_analysis_and_prediction_history_endpoints() -> None:
    a_hist = client.get("/api/v1/analysis/history")
    assert a_hist.status_code == 200
    assert a_hist.json()["count"] >= 1

    p_hist = client.get("/api/v1/prediction/history")
    assert p_hist.status_code == 200
    assert p_hist.json()["count"] >= 1
