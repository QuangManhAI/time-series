"""Sanity checks for the Chapter 2 exercise helpers on synthetic data."""
import numpy as np
import pandas as pd
import pytest

from labs.lab1_ts_foundations.src import exercises as ex


@pytest.fixture
def seasonal():
    idx = pd.date_range("2000-01-01", periods=120, freq="MS")
    t = np.arange(120)
    noise = np.random.default_rng(0).normal(0, 0.01, 120)
    return pd.Series(100 * np.exp(0.01 * t + 0.2 * np.sin(2 * np.pi * t / 12) + noise), index=idx)


def test_white_noise_acf_stays_inside_band():
    wn = ex.generate_white_noise(1000, seed=42)
    assert ex.share_inside_band(wn) >= 0.9
    assert ex.ljung_box(wn, [20]).lb_pvalue.iloc[0] > 0.05


def test_trending_series_is_not_white_noise(seasonal):
    assert ex.share_inside_band(seasonal, 24) < 0.5
    assert ex.ljung_box(seasonal, [12]).lb_pvalue.iloc[0] < 0.05


@pytest.mark.parametrize("method", ["stl", "classical"])
def test_multiplicative_decomposition_recovers_structure(seasonal, method):
    parts = ex.decompose(seasonal, method, "multiplicative")
    assert list(parts.columns) == ["observed", "trend", "seasonal", "resid"]
    assert np.allclose((parts.trend * parts.seasonal * parts.resid).dropna(), seasonal[parts.resid.notna()])
    strength = ex.seasonal_strength(parts)
    assert strength["seasonal_strength"] > 0.9 and strength["trend_strength"] > 0.9


def test_inject_and_fill_missing(seasonal):
    holed = ex.inject_missing(seasonal, n_points=5, gap=(40, 44))
    assert holed.isna().sum() == 9
    for method in ("ffill", "interpolate"):
        assert ex.fill_missing(holed, method).notna().all()
    assert seasonal.isna().sum() == 0  # original untouched


def test_residual_zscore_finds_injected_outliers(seasonal):
    spiked = ex.inject_outliers(seasonal, positions=(30, 90), factors=(1.6, 0.5))
    flagged = set(np.flatnonzero(ex.outliers_on_residual(spiked, "zscore")))
    assert {30, 90} <= flagged
