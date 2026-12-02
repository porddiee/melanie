import math

from fastapi.testclient import TestClient
import pytest

from app.main import app
from models.ml_forecaster import train_and_forecast

client = TestClient(app)


def test_ml_forecaster_rejects_non_finite_and_duplicate_years() -> None:
    with pytest.raises(ValueError, match="non-finite"):
        train_and_forecast([2010, 2015, 2020], [100.0, math.nan, 200.0], horizon_years=3)

    with pytest.raises(ValueError, match="Duplicate years"):
        train_and_forecast([2010, 2020, 2020], [100.0, 150.0, 200.0], horizon_years=3)


def test_ml_forecaster_linear_exact_and_order_invariant() -> None:
    res_sorted = train_and_forecast(
        [2010, 2015, 2020, 2025],
        [100.0, 150.0, 200.0, 250.0],
        horizon_years=1,
    )
    res_unsorted = train_and_forecast(
        [2020, 2010, 2025, 2015],
        [200.0, 100.0, 250.0, 150.0],
        horizon_years=1,
    )
    assert res_sorted.mae == 0.0
    assert res_sorted.rmse == 0.0
    assert res_sorted.r2 == 1.0
    assert res_sorted.predictions[0].year == 2026
    assert res_sorted.predictions[0].predicted_value == 260.0
    assert res_sorted.predictions == res_unsorted.predictions


def test_ml_forecaster_respects_percentage_bounds() -> None:
    res = train_and_forecast(
        [2015, 2020, 2024],
        [95.0, 98.0, 99.5],
        horizon_years=5,
        min_non_negative=True,
        max_pct_bound=100.0,
    )
    assert all(0.0 <= p.predicted_value <= 100.0 for p in res.predictions)


def test_ml_forecaster_selects_poly2_on_quadratic_series() -> None:
    # y = 10 + 2 * (x - 2010)^2
    years = [2010, 2012, 2014, 2016, 2018, 2020]
    values = [10.0 + 2.0 * ((y - 2010) ** 2) for y in years]
    res = train_and_forecast(years, values, horizon_years=1)
    assert "Polynomial Regression" in res.model_name
    assert res.predictions[0].predicted_value > 210.0


def test_api_validation_and_unknown_location_errors() -> None:
    # Invalid horizon (not in 1, 3, 5, 10)
    bad_horizon = client.post(
        "/api/v1/prediction/run",
        json={
            "psgc_code": "1300000000",
            "category": "Population and Demographics",
            "horizon_years": 25,
        },
    )
    assert bad_horizon.status_code == 422
    assert bad_horizon.json()["error"]["code"] == "VALIDATION_ERROR"

    # Unknown PSGC code
    bad_loc = client.post(
        "/api/v1/analysis/run",
        json={
            "psgc_code": "9999999999",
            "category": "Population and Demographics",
        },
    )
    assert bad_loc.status_code == 404
    assert bad_loc.json()["error"]["code"] == "LOCATION_NOT_FOUND"
