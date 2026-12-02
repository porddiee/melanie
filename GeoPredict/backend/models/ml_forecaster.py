"""Scikit-learn chronological forecasting module for GeoPredict.

Keeps ML training, chronological validation, and extrapolation separate from API routes.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures


@dataclass
class ForecastPoint:
    year: int
    predicted_value: float
    estimated_growth_pct: Optional[float]


@dataclass
class ForecastResult:
    model_name: str
    validation_method: str
    training_points: int
    mae: float
    rmse: float
    r2: Optional[float]
    predictions: List[ForecastPoint]


def _fit_and_predict_linear(
    years_train: np.ndarray,
    values_train: np.ndarray,
    years_eval: np.ndarray,
) -> np.ndarray:
    model = LinearRegression()
    model.fit(years_train.reshape(-1, 1), values_train)
    return model.predict(years_eval.reshape(-1, 1))


def _fit_and_predict_poly2(
    years_train: np.ndarray,
    values_train: np.ndarray,
    years_eval: np.ndarray,
) -> np.ndarray:
    # Center years to improve numerical conditioning for polynomial terms
    offset = float(years_train[0])
    pipe = Pipeline(
        [
            ("poly", PolynomialFeatures(degree=2, include_bias=False)),
            ("reg", LinearRegression()),
        ]
    )
    pipe.fit((years_train - offset).reshape(-1, 1), values_train)
    return pipe.predict((years_eval - offset).reshape(-1, 1))


def _chronological_walk_forward_rmse(
    years: np.ndarray,
    values: np.ndarray,
    use_poly2: bool,
) -> Tuple[float, float]:
    """Evaluate 1-step-ahead chronological predictions without future leakage."""
    y_true: List[float] = []
    y_pred: List[float] = []

    min_train = 3 if use_poly2 else 2
    for split_idx in range(min_train, len(years)):
        x_tr = years[:split_idx]
        y_tr = values[:split_idx]
        x_te = years[split_idx : split_idx + 1]
        y_te = float(values[split_idx])

        if use_poly2:
            pred = float(_fit_and_predict_poly2(x_tr, y_tr, x_te)[0])
        else:
            pred = float(_fit_and_predict_linear(x_tr, y_tr, x_te)[0])

        y_true.append(y_te)
        y_pred.append(pred)

    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    return mae, rmse


def train_and_forecast(
    years: List[int],
    values: List[float],
    horizon_years: int,
    min_non_negative: bool = True,
    max_pct_bound: Optional[float] = None,
) -> ForecastResult:
    """Validate chronological series, select model without data leakage, and forecast."""
    if len(years) != len(values):
        raise ValueError("Years and values must have equal length.")
    if len(years) < 3:
        raise ValueError("At least 3 historical observations are required for regression.")

    # Sort chronologically and validate finite numbers
    paired = sorted(zip(years, values), key=lambda p: p[0])
    yr_arr = np.array([p[0] for p in paired], dtype=float)
    val_arr = np.array([p[1] for p in paired], dtype=float)

    if not (np.all(np.isfinite(yr_arr)) and np.all(np.isfinite(val_arr))):
        raise ValueError("Historical series contains non-finite values.")
    if len(np.unique(yr_arr)) != len(yr_arr):
        raise ValueError("Duplicate years found in historical series.")

    # Chronological walk-forward validation (no random split / no data leakage)
    lin_mae, lin_rmse = _chronological_walk_forward_rmse(yr_arr, val_arr, use_poly2=False)
    selected_model = "Linear Regression (Scikit-learn)"
    use_poly2 = False
    mae, rmse = lin_mae, lin_rmse

    # Only adopt Polynomial (deg=2) when n >= 5 and it improves walk-forward RMSE by > 10%
    if len(yr_arr) >= 5:
        poly_mae, poly_rmse = _chronological_walk_forward_rmse(yr_arr, val_arr, use_poly2=True)
        if lin_rmse > 0 and poly_rmse < lin_rmse * 0.90:
            selected_model = "Polynomial Regression (Degree 2, Scikit-learn)"
            use_poly2 = True
            mae, rmse = poly_mae, poly_rmse

    last_year = int(yr_arr[-1])
    last_actual = float(val_arr[-1])
    future_years = np.arange(last_year + 1, last_year + horizon_years + 1, dtype=float)

    if use_poly2:
        in_sample_pred = _fit_and_predict_poly2(yr_arr, val_arr, yr_arr)
        future_pred = _fit_and_predict_poly2(yr_arr, val_arr, future_years)
    else:
        in_sample_pred = _fit_and_predict_linear(yr_arr, val_arr, yr_arr)
        future_pred = _fit_and_predict_linear(yr_arr, val_arr, future_years)

    r2: Optional[float] = None
    if float(np.var(val_arr)) > 0:
        r2 = round(float(r2_score(val_arr, in_sample_pred)), 4)

    forecast_points: List[ForecastPoint] = []
    for fy, raw_pred in zip(future_years, future_pred):
        est = float(raw_pred)
        if min_non_negative:
            est = max(0.0, est)
        if max_pct_bound is not None:
            est = min(max_pct_bound, est)

        growth_pct: Optional[float] = None
        if last_actual > 0:
            growth_pct = round(((est - last_actual) / last_actual) * 100.0, 2)

        forecast_points.append(
            ForecastPoint(
                year=int(fy),
                predicted_value=round(est, 2),
                estimated_growth_pct=growth_pct,
            )
        )

    return ForecastResult(
        model_name=selected_model,
        validation_method="Chronological Walk-Forward (Expanding Window, No Future Leakage)",
        training_points=len(yr_arr),
        mae=round(mae, 2),
        rmse=round(rmse, 2),
        r2=r2,
        predictions=forecast_points,
    )
