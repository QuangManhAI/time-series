"""Bronze -> Silver behaviour on small synthetic series."""
import numpy as np
import pandas as pd
import pytest

from labs.lab1_ts_foundations.src import preprocessing as pp


def _raw(months, values):
    return pd.DataFrame({"Month": months, "Passengers": [str(v) for v in values]})


def test_audit_detects_unsorted_duplicates_and_gaps():
    raw = _raw(["2000-03", "2000-01", "2000-01", "2000-05"], [3, 1, 1, 5])
    parsed = pp.parse_timestamps(raw, "Month", "Passengers", fmt="%Y-%m")
    report = pp.audit_timestamps(parsed.index, "MS")
    assert not report.is_monotonic_increasing
    assert report.n_duplicate_timestamps == 1
    assert report.n_missing_intervals == 2  # Feb and Apr
    assert report.missing_timestamps[0].startswith("2000-02-01")


def test_parse_timestamps_localizes_to_utc():
    parsed = pp.parse_timestamps(_raw(["2000-01"], [1]), "Month", "Passengers", fmt="%Y-%m")
    assert str(parsed.index.tz) == "UTC"


def test_build_silver_regularizes_dedupes_and_imputes():
    raw = _raw(["2000-03", "2000-01", "2000-01", "2000-04"], [30, 10, 20, 40])
    silver, _ = pp.build_silver(raw, "Month", "Passengers", "MS", "y", time_format="%Y-%m")
    assert len(silver) == 4
    assert silver.index.is_monotonic_increasing
    assert silver["y"].iloc[0] == pytest.approx(15.0)  # duplicate January averaged
    assert bool(silver["is_imputed"].iloc[1]) is True  # February was missing
    assert silver["y"].notna().all()


@pytest.mark.parametrize("method", ["ffill", "bfill", "interpolate", "rolling_mean"])
def test_impute_missing_fills_every_gap(method):
    idx = pd.date_range("2000-01-01", periods=6, freq="MS", tz="UTC")
    s = pd.Series([1.0, np.nan, 3.0, np.nan, np.nan, 6.0], index=idx)
    assert pp.impute_missing(s, method).notna().all()


def test_impute_missing_rejects_unknown_method():
    with pytest.raises(ValueError):
        pp.impute_missing(pd.Series([1.0]), "magic")


def test_outlier_flags_catch_a_spike():
    idx = pd.date_range("2000-01-01", periods=48, freq="MS")
    s = pd.Series(np.full(48, 100.0) + np.random.default_rng(0).normal(0, 1, 48), index=idx)
    s.iloc[30] = 200.0
    assert pp.flag_outliers_iqr(s).iloc[30]
    assert pp.flag_outliers_rolling_zscore(s, threshold=2.5).iloc[30]


def test_log_transform_requires_positive_values():
    with pytest.raises(ValueError):
        pp.log_transform(pd.Series([1.0, 0.0]))


def test_check_stationarity_separates_random_walk_from_white_noise():
    rng = np.random.default_rng(42)
    noise = pd.Series(rng.normal(size=300))
    walk = noise.cumsum()
    assert pp.check_stationarity(noise)["is_stationary"]
    assert not pp.check_stationarity(walk)["is_stationary"]


def test_layer_csv_roundtrip(tmp_path):
    idx = pd.date_range("2000-01-01", periods=3, freq="MS", tz="UTC", name="timestamp")
    df = pd.DataFrame({"y": [1.0, 2.0, 3.0]}, index=idx)
    path = tmp_path / "silver.csv"
    pp.write_layer_csv(df, path)
    assert "2000-01-01T00:00:00+00:00" in path.read_text()
    back = pp.read_layer_csv(path)
    pd.testing.assert_frame_equal(back, df, check_freq=False)
