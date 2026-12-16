"""Metrics, chronological split and backtest on hand-checkable numbers."""
import numpy as np
import pandas as pd
import pytest

from labs.lab1_ts_foundations.src import evaluation as ev


def test_chronological_split_keeps_order():
    idx = pd.date_range("2000-01-01", periods=10, freq="MS")
    df = pd.DataFrame({"y": range(10)}, index=idx)
    train, test = ev.chronological_split(df, 0.2)
    assert len(train) == 8 and len(test) == 2
    assert train.index.max() < test.index.min()


def test_chronological_split_rejects_unsorted_index():
    idx = pd.DatetimeIndex(["2000-02-01", "2000-01-01"])
    with pytest.raises(ValueError):
        ev.chronological_split(pd.DataFrame({"y": [1, 2]}, index=idx), 0.5)


def test_metrics_on_known_values():
    y, p = [100.0, 200.0], [110.0, 180.0]
    assert ev.mae(y, p) == pytest.approx(15.0)
    assert ev.rmse(y, p) == pytest.approx(np.sqrt((100 + 400) / 2))
    assert ev.mape(y, p) == pytest.approx(10.0)
    assert ev.smape(y, p) == pytest.approx((20 / 210 + 40 / 380) / 2 * 100)


def test_mape_rejects_zero_actuals():
    with pytest.raises(ValueError):
        ev.mape([0.0, 1.0], [1.0, 1.0])


def test_mase_is_one_for_seasonal_naive_on_its_own_scale():
    train = np.array([1.0, 2.0, 3.0, 5.0, 6.0, 7.0])  # |y_t - y_{t-3}| = 4 everywhere
    assert ev.mase([10.0], [14.0], train, m=3) == pytest.approx(1.0)


def test_one_step_baselines():
    idx = pd.date_range("2000-01-01", periods=24, freq="MS")
    y = pd.Series(np.arange(24, dtype=float), index=idx)
    assert ev.naive_one_step(y, idx[-1:]).iloc[0] == 22.0
    assert ev.seasonal_naive_one_step(y, idx[-1:], 12).iloc[0] == 11.0


def test_rolling_origin_backtest_trains_only_on_the_past():
    idx = pd.date_range("2000-01-01", periods=48, freq="MS")
    df = pd.DataFrame({"y": np.arange(1, 49, dtype=float)}, index=idx)
    seen = []

    def fit_predict(train, test):
        seen.append((train.index.max(), test.index.min()))
        return test["y"].to_numpy()  # perfect forecast

    rows = ev.rolling_origin_backtest(df, "y", fit_predict, n_folds=3, test_window=6, m=12)
    assert len(rows) == 3
    assert all(train_end < test_start for train_end, test_start in seen)
    assert all(r["MAE"] == 0 for r in rows)
