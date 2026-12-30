"""Tests for the Lab 4 helpers (no network: synthetic data only)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import torch
from statsmodels.tsa.api import VAR

from labs.lab4_multivariate_forecasting.src import exercises as ex


def _toy(n: int = 600, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    load = np.sin(2 * np.pi * t / 24) + 0.1 * rng.standard_normal(n)
    temp = np.cos(2 * np.pi * t / 24) + 0.1 * rng.standard_normal(n)
    return np.column_stack([load, temp, rng.standard_normal(n), rng.standard_normal(n)])


def test_dst_hours_are_the_two_switch_days_at_1am():
    idx = pd.date_range("2013-01-01", "2013-12-31 23:00", freq="h")
    got = ex.dst_hours(idx).astype(str).tolist()
    assert got == ["2013-03-31 01:00:00", "2013-10-27 01:00:00"]


def test_build_dataset_converts_utc_and_blanks_dst_hours():
    idx = pd.date_range("2013-03-30", "2013-04-01 23:00", freq="h", name="datetime")
    load = pd.Series(100.0, index=idx)
    load.loc["2013-03-31 01:00"] = 0.0                       # UCI zero hour
    utc = pd.date_range("2013-03-29 20:00", "2013-04-02 02:00", freq="h")
    weather = pd.DataFrame({"temp": np.arange(len(utc), dtype=float), "humidity": 50.0,
                            "wind": 5.0}, index=utc)
    df, rep = ex.build_dataset(load, weather)
    assert rep["dst_hours"] == ["2013-03-31 01:00:00"]
    assert df["load"].eq(100.0).all()                         # zero hour interpolated
    # 2013-04-01 12:00 local (summer time) = 11:00 UTC
    assert df.loc["2013-04-01 12:00", "temp"] == weather.loc["2013-04-01 11:00", "temp"]
    assert list(df.columns) == ex.VARS and not df.isna().any().any()


def test_split_bounds_70_15_15():
    assert ex.split_bounds(1000) == (700, 850)


def test_windows_and_features_use_only_the_past():
    arr = _toy(200)
    t = np.array([100, 150])
    win = ex.make_windows(arr, t)
    assert win.shape == (2, ex.L + 1, 4)
    feats = ex.xgb_features(win)
    names = ex.xgb_feature_names()
    assert feats.shape[1] == len(names) == 4 * ex.L + 3
    load = pd.Series(arr[:, 0])
    i = 100
    assert feats[0, names.index("load_lag1")] == pytest.approx(arr[i - 1, 0])
    assert feats[0, names.index("load_lag24")] == pytest.approx(arr[i - 24, 0])
    assert feats[0, names.index("temp_lag3")] == pytest.approx(arr[i - 3, 1])
    assert feats[0, names.index("load_rollmean_6")] == pytest.approx(load.shift(1).rolling(6).mean()[i])
    assert feats[0, names.index("load_rollstd_24")] == pytest.approx(load.shift(1).rolling(24).std()[i])
    assert feats[0, names.index("load_trend_24")] == pytest.approx(arr[i - 1, 0] - arr[i - 25, 0])
    changed = arr.copy()
    changed[i:] = 99.0                                        # target row and later must not matter
    assert np.allclose(ex.xgb_features(ex.make_windows(changed, t[:1])), feats[:1])
    assert ex.xgb_features(win, use_weather=False).shape[1] == ex.L + 3


def test_var_helpers_match_statsmodels():
    arr = _toy(500)
    res = VAR(arr[:400]).fit(3)
    t = np.array([420, 450])
    one = ex.var_one_step(res.coefs, res.intercept, arr, t)
    for k, i in enumerate(t):
        assert np.allclose(one[k], res.forecast(arr[i - 3:i], 1)[0])
    rec = ex.var_recursive(res.coefs, res.intercept, arr, t, 5)
    assert np.allclose(rec[0], res.forecast(arr[420 - 3:420], 5))


def test_recursive_forecast_feeds_back_load_only():
    arr = _toy(300)
    seen = []

    def predict(w):
        seen.append(w.copy())
        return w[:, -1, 0] + 1.0                             # "last load + 1"

    org = np.array([100, 200])
    out = ex.recursive_forecast(predict, arr, org, horizon=3)
    assert np.allclose(out[:, 0], arr[org - 1, 0] + 1)
    assert np.allclose(out[:, 2], arr[org - 1, 0] + 3)
    assert np.allclose(seen[2][:, -1, 1], arr[org + 1, 1])  # weather stays observed


def test_metrics():
    assert ex.evaluate([100, 200], [110, 190]) == pytest.approx({"RMSE": 10.0, "MAE": 10.0, "MAPE": 7.5})
    m = ex.masked_metrics(np.array([0.0, 50.0, 60.0]), np.array([30.0, 45.0, 66.0]))
    assert m["MAE"] == pytest.approx(5.5)                    # the 0 (missing) point is ignored


def test_lstm_shapes_and_training_reduces_loss():
    arr = _toy(400).astype(np.float32)
    rows = np.arange(30, 400)
    X = ex.make_windows(arr, rows)[:, 1:, :]
    y = arr[rows, 0]
    net, hist = ex.train_net(ex.LSTMNet(), X[:300], y[:300], X[300:], y[300:], epochs=15,
                             batch=32, lr=5e-3, patience=15)
    assert ex.predict_net(net, X[:5]).shape == (5,)
    assert hist["val_loss"].min() < hist["val_loss"].iloc[0]
    assert ex.LSTMNet(n_features=7, n_out=6)(torch.zeros(2, 12, 7)).shape == (2, 6)


def test_permutation_importance_finds_the_used_variable():
    arr = _toy(300)
    win = ex.make_windows(arr, np.arange(30, 300))
    y = win[:, -1, 0]
    imp = ex.permutation_importance(lambda w: w[:, -1, 0], win, y)
    assert imp.index[0] == "load" and imp["temp"] == pytest.approx(0.0)


def test_metr_la_arrays_alignment():
    idx = pd.date_range("2012-03-01", periods=400, freq="5min")
    values = np.arange(400, dtype=float)[:, None] + np.array([0.0, 1000.0])
    values[50, 0] = 0.0                                      # a missing reading
    sp = pd.DataFrame(values, index=idx, columns=["a", "b"])
    d = ex.metr_la_arrays(sp)
    r = d["rows"]["test"][0]
    assert d["X_test"].shape[1:] == (12, 2) and d["Y_test"].shape[1:] == (3, 2)
    assert np.allclose(d["X_test"][0, -1] * d["sd"] + d["mu"], values[r])
    assert np.allclose(d["Y_test"][0, :, 0], values[[r + 3, r + 6, r + 12], 0])
    assert np.isnan(d["Y_train"]).sum() > 0                  # 0 -> NaN in targets
