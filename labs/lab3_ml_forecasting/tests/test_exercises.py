"""Sanity checks for the Lab 3 helpers on small synthetic hourly data."""
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LinearRegression

from labs.lab3_ml_forecasting.src import exercises as ex


@pytest.fixture
def hourly():
    """Daily cycle + noise, 60 days of hourly data."""
    idx = pd.date_range("2020-01-01", periods=24 * 60, freq="h")
    t = np.arange(len(idx))
    noise = np.random.default_rng(0).normal(0, 1, len(idx))
    return pd.Series(100 + 10 * np.sin(2 * np.pi * t / 24) + noise, index=idx, name="y")


def test_load_aep_cleans_duplicates_and_gaps_without_network(tmp_path):
    path = tmp_path / "AEP_hourly.csv"
    path.write_text("Datetime,AEP_MW\n2020-01-01 02:00:00,30\n2020-01-01 00:00:00,10\n"
                    "2020-01-01 03:00:00,40\n2020-01-01 03:00:00,50\n")
    y, report = ex.load_aep(path, url="https://invalid.invalid/x.csv")
    assert report == {"rows_raw": 4, "duplicated_timestamps": 1, "missing_hours": 1, "nan_values": 0}
    assert y.index.freqstr == "h" and y.tolist() == [10.0, 20.0, 30.0, 45.0]


def test_make_supervised_has_no_leakage(hourly):
    table = ex.make_supervised(hourly, n_lags=3, rolling_windows=(4,))
    assert len(table) == len(hourly) - 4
    t = table.index[10]
    pos = hourly.index.get_loc(t)
    assert table.loc[t, "y"] == hourly.iloc[pos]
    assert table.loc[t, "lag_1"] == hourly.iloc[pos - 1]
    assert table.loc[t, "lag_3"] == hourly.iloc[pos - 3]
    assert table.loc[t, "roll_mean_4"] == pytest.approx(hourly.iloc[pos - 4:pos].mean())


def test_chronological_split_keeps_time_order(hourly):
    X, y = ex.split_xy(ex.make_supervised(hourly, 2))
    X_tr, X_te, y_tr, y_te = ex.chronological_split(X, y, "2020-02-01")
    assert X_tr.index.max() < X_te.index.min() == pd.Timestamp("2020-02-01")
    assert len(X_tr) + len(X_te) == len(X) and y_te.index.equals(X_te.index)


def test_evaluate_known_values():
    m = ex.evaluate([100, 200], [110, 180])
    assert m["MAE"] == pytest.approx(15)
    assert m["RMSE"] == pytest.approx(np.sqrt((100 + 400) / 2))
    assert m["MAPE"] == pytest.approx((10 + 10) / 2)


def test_recursive_first_step_matches_one_step_model(hourly):
    p, roll = 24, (24,)
    X, y = ex.split_xy(ex.make_supervised(hourly, p, roll))
    model = LinearRegression().fit(X, y)
    origins, history, actual = ex.daily_origins(hourly, "2020-01-10", 6, lookback=24)
    fc = ex.recursive_forecast(model, history, p, 6, roll)
    assert fc.shape == actual.shape == (len(origins), 6)
    assert np.allclose(fc[:, 0], model.predict(X.loc[origins]))
    assert ex.evaluate(actual.ravel(), fc.ravel())["MAE"] < 3


def test_xgb_learns_daily_cycle_and_importance_sums_to_one(hourly):
    X, y = ex.split_xy(ex.make_supervised(hourly, 24))
    X_tr, X_te, y_tr, y_te = ex.chronological_split(X, y, "2020-02-15")
    model = ex.make_xgb(n_estimators=200).fit(X_tr, y_tr)
    assert ex.evaluate(y_te, model.predict(X_te))["MAE"] < 2
    imp = ex.feature_importance(model, X.columns)
    assert imp.sum() == pytest.approx(1) and imp.is_monotonic_decreasing


def test_tune_xgb_returns_sorted_grid(hourly):
    X, y = ex.split_xy(ex.make_supervised(hourly, 24))
    cv = ex.tune_xgb(X, y, {"max_depth": [2, 4], "n_estimators": [20]}, n_splits=2, test_size=120)
    assert len(cv) == 2 and cv["cv_mae_mean"].is_monotonic_increasing
