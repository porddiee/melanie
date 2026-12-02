from fastapi.testclient import TestClient
import pytest

from app.main import app
from models.ml_forecaster import train_and_forecast

client = TestClient(app)


def test_ml_forecaster_rejects_insufficient_points() -> None:
    with pytest.raises(ValueError):
        train_and_forecast([2015, 2020], [100.0, 110.0], horizon_years=3)


def test_population_prediction_multiple_locations() -> None:
    res_ncr = client.post(
        "/api/v1/prediction/run",
        json={
            "psgc_code": "1300000000",
            "category": "Population and Demographics",
            "indicator_name": "Population",
            "horizon_years": 5,
        },
    )
    res_nir = client.post(
        "/api/v1/prediction/run",
        json={
            "psgc_code": "1800000000",
            "category": "Population and Demographics",
            "indicator_name": "Population",
            "horizon_years": 5,
        },
    )
    assert res_ncr.status_code == 200
    assert res_nir.status_code == 200
    ncr = res_ncr.json()
    nir = res_nir.json()

    assert ncr["can_predict"] is True
    assert nir["can_predict"] is True
    assert len(ncr["predicted_series"]) == 5
    assert len(nir["predicted_series"]) == 5
    assert ncr["predicted_series"] != nir["predicted_series"]
    assert ncr["metrics"]["mae"] >= 0
    assert ncr["metrics"]["rmse"] >= 0
    assert "not guaranteed" in ncr["summary"].lower()
    assert all(p["is_estimate"] is True for p in ncr["predicted_series"])


def test_urban_prediction_includes_land_expansion_caveat() -> None:
    res = client.post(
        "/api/v1/prediction/run",
        json={
            "psgc_code": "0400000000",
            "category": "Urban and Regional Development",
            "indicator_name": "Urban Population Share",
            "horizon_years": 3,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["can_predict"] is True
    assert len(body["predicted_series"]) == 3
    assert any("physical urban land expansion" in lim.lower() for lim in body["limitations"])


def test_climate_prediction_succeeds_with_11_years_openmeteo() -> None:
    res = client.post(
        "/api/v1/prediction/run",
        json={
            "psgc_code": "0200000000",
            "category": "Climate and Environment",
            "indicator_name": "Annual Rainfall",
            "horizon_years": 3,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["can_predict"] is True
    assert len(body["historical_series"]) == 11
    assert len(body["predicted_series"]) == 3
    assert any("trend extrapolation" in lim.lower() for lim in body["limitations"])


def test_climate_prediction_disabled_when_insufficient_years() -> None:
    import uuid

    unique_name = f"Short Climate Test {uuid.uuid4().hex[:8]}"
    short_csv = (
        "psgc_code,indicator_name,year,value,unit\n"
        "0102800000,Short Climate Metric,2022,2000,mm\n"
        "0102800000,Short Climate Metric,2023,2100,mm\n"
        "0102800000,Short Climate Metric,2024,2050,mm\n"
    ).encode("utf-8")

    imp = client.post(
        "/api/v1/datasets/import",
        files={"file": ("short_climate.csv", short_csv, "text/csv")},
        data={
            "name": unique_name,
            "category": "Climate and Environment",
            "source": "Test",
            "coverage": "Ilocos Norte",
        },
    )
    assert imp.status_code == 201
    dataset_id = imp.json()["id"]

    try:
        res = client.post(
            "/api/v1/prediction/run",
            json={
                "psgc_code": "0102800000",
                "category": "Climate and Environment",
                "indicator_name": "Short Climate Metric",
                "horizon_years": 3,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["can_predict"] is False
        assert body["predicted_series"] == []
        assert "at least 4" in body["summary"].lower()
    finally:
        client.delete(f"/api/v1/datasets/{dataset_id}")
