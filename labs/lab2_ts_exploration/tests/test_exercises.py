"""Sanity checks for the ADF / ARIMA / SARIMA helpers on synthetic monthly data."""
import numpy as np
import pandas as pd
import pytest

from labs.lab2_ts_exploration.src import exercises as ex


@pytest.fixture
def seasonal():
    """Multiplicative trend + 12-month seasonality + small noise, 10 years."""
    idx = pd.date_range("2000-01-01", periods=120, freq="MS")
    t = np.arange(120)
    noise = np.random.default_rng(0).normal(0, 0.02, 120)
    return pd.Series(100 * np.exp(0.01 * t + 0.2 * np.sin(2 * np.pi * t / 12) + noise), index=idx)


def test_adf_separates_random_walk_from_noise():
    rng = np.random.default_rng(1)
    noise = pd.Series(rng.normal(size=300))
    assert ex.adf_test(noise)["conclusion"] == "Dừng"
    assert ex.adf_test(noise.cumsum())["conclusion"] == "Không dừng"


def test_load_monthly_csv_reads_existing_file_without_network(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text("date,value\n2000-02-01,2\n2000-01-01,1\n")
    s = ex.load_monthly_csv(path, "https://invalid.invalid/x.csv", "date", "value")
    assert s.index.freqstr == "MS" and s.tolist() == [1.0, 2.0]


def test_chronological_split_keeps_order(seasonal):
    train, test = ex.chronological_split(seasonal, 0.8)
    assert len(train) == 96 and len(test) == 24
    assert train.index.max() < test.index.min()


def test_evaluate_known_values():
    m = ex.evaluate(pd.Series([100.0, 200.0]), pd.Series([110.0, 180.0]))
    assert m["MAE"] == pytest.approx(15.0)
    assert m["RMSE"] == pytest.approx(np.sqrt(250.0))
    assert m["MAPE"] == pytest.approx(10.0)


def test_sarima_beats_arima_on_seasonal_data(seasonal):
    train, test = ex.chronological_split(seasonal, 0.8)
    sarima = ex.fit_arima(train, (0, 1, 1), (0, 1, 1, 12))
    arima = ex.fit_arima(train, (1, 1, 1))
    fc_s = ex.forecast(sarima, len(test))
    fc_a = ex.forecast(arima, len(test))
    assert list(fc_s.columns) == ["forecast", "lower", "upper"]
    assert (fc_s["lower"] <= fc_s["forecast"]).all() and (fc_s["forecast"] <= fc_s["upper"]).all()
    assert ex.evaluate(test, fc_s["forecast"])["MAPE"] < ex.evaluate(test, fc_a["forecast"])["MAPE"]
    report = ex.model_report(sarima, (0, 1, 1), (0, 1, 1, 12))
    assert {"AIC", "BIC", "converged", "resid_mean", "ljung_box_p_lag12"} <= set(report)
    assert len(ex.residuals(sarima, (0, 1, 1), (0, 1, 1, 12))) == len(train) - 13
