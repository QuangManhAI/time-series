"""Silver -> Gold features must never read the current or future target value."""
import numpy as np
import pandas as pd
import pytest

from labs.lab1_ts_foundations.src import features as fe


@pytest.fixture
def silver():
    idx = pd.date_range("2000-01-01", periods=36, freq="MS", tz="UTC")
    return pd.DataFrame({"y": np.arange(1, 37, dtype=float)}, index=idx)


def test_lag_features_shift_backwards(silver):
    out = fe.add_lag_features(silver, "y", [1, 12])
    assert out["y_lag_1"].iloc[5] == silver["y"].iloc[4]
    assert out["y_lag_12"].iloc[20] == silver["y"].iloc[8]


def test_lag_zero_is_rejected(silver):
    with pytest.raises(ValueError):
        fe.add_lag_features(silver, "y", [0])


def test_rolling_features_exclude_current_value(silver):
    out = fe.add_rolling_features(silver, "y", [3])
    # mean of t-1, t-2, t-3 for t=10 -> values 10, 9, 8
    assert out["y_roll_mean_3"].iloc[10] == pytest.approx(9.0)
    assert out["y_roll_max_3"].iloc[10] == silver["y"].iloc[9]


def test_no_future_leakage_when_future_changes(silver):
    """Changing values after t must not change any feature at t."""
    base = fe.build_gold(silver, "y", lags=(1, 12), windows=(3, 12))
    perturbed = silver.copy()
    perturbed.iloc[25:, 0] *= 100
    changed = fe.build_gold(perturbed, "y", lags=(1, 12), windows=(3, 12))
    cols = [c for c in base.columns if c != "y"]
    t = base.index[base.index < perturbed.index[25]]
    pd.testing.assert_frame_equal(base.loc[t, cols], changed.loc[t, cols])
    # and the row at index 25 itself only differs in the target column
    row = perturbed.index[25]
    pd.testing.assert_series_equal(base.loc[row, cols], changed.loc[row, cols])


def test_build_gold_drops_warmup_rows_and_constant_calendar(silver):
    gold = fe.build_gold(silver, "y", lags=(1, 12), windows=(3, 12))
    assert gold.notna().all().all()
    assert len(gold) == 36 - 12  # lag 12 / rolling 12 (shifted) need 12 prior months
    assert "hour" not in gold.columns and "day" not in gold.columns  # constant for monthly data
    assert {"month", "quarter", "holiday_flag"}.issubset(gold.columns)
    assert gold.loc[gold["month"] == 12, "holiday_flag"].eq(1).all()
