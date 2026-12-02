from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_analysis_options_for_categories() -> None:
    for cat in (
        "Population and Demographics",
        "Urban and Regional Development",
        "Climate and Environment",
    ):
        res = client.get("/api/v1/analysis/options", params={"category": cat})
        assert res.status_code == 200
        payload = res.json()
        assert payload["category"] == cat
        assert len(payload["indicators"]) >= 1
        assert payload["min_year"] is not None


def test_analysis_different_locations_produce_different_results() -> None:
    res_ncr = client.post(
        "/api/v1/analysis/run",
        json={
            "psgc_code": "1300000000",
            "category": "Population and Demographics",
            "indicator_name": "Population",
        },
    )
    res_nir = client.post(
        "/api/v1/analysis/run",
        json={
            "psgc_code": "1800000000",
            "category": "Population and Demographics",
            "indicator_name": "Population",
        },
    )
    assert res_ncr.status_code == 200
    assert res_nir.status_code == 200
    ncr = res_ncr.json()
    nir = res_nir.json()
    assert ncr["has_data"] is True
    assert nir["has_data"] is True
    assert ncr["location"]["psgc_code"] == "1300000000"
    assert nir["location"]["psgc_code"] == "1800000000"
    assert ncr["historical_series"] != nir["historical_series"]
    assert ncr["summary"] != nir["summary"]
    assert len(ncr["regional_comparisons"]) == 18


def test_analysis_climate_category_and_date_filter() -> None:
    res = client.post(
        "/api/v1/analysis/run",
        json={
            "psgc_code": "1600000000",
            "category": "Climate and Environment",
            "indicator_name": "Annual Rainfall",
            "start_year": 2020,
            "end_year": 2024,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["has_data"] is True
    assert body["indicator_name"] == "Annual Rainfall"
    assert body["unit"] == "mm"
    assert len(body["historical_series"]) == 5
    assert "Caraga" in body["summary"]
