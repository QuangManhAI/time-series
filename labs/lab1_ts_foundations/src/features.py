"""Silver -> Gold: lag, rolling-window and calendar features with zero future leakage.

Leakage rule: every feature on row ``t`` is computed from values at ``<= t-1``
(lags shift by >= 1, rolling windows are applied to the series shifted by 1).
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np
import pandas as pd

DEFAULT_ROLLING_STATS = ("mean", "std", "min", "max")


def add_lag_features(df: pd.DataFrame, col: str, lags: Iterable[int]) -> pd.DataFrame:
    """Add ``<col>_lag_<k>`` = value ``k`` steps in the past."""
    out = df.copy()
    for k in lags:
        if k < 1:
            raise ValueError("lags must be >= 1 to avoid leaking the target")
        out[f"{col}_lag_{k}"] = out[col].shift(k)
    return out


def add_rolling_features(
    df: pd.DataFrame,
    col: str,
    windows: Iterable[int],
    stats: Sequence[str] = DEFAULT_ROLLING_STATS,
) -> pd.DataFrame:
    """Add ``<col>_roll_<stat>_<w>`` over the ``w`` values strictly before ``t``."""
    out = df.copy()
    past = out[col].shift(1)
    for w in windows:
        roller = past.rolling(window=w, min_periods=w)
        for stat in stats:
            out[f"{col}_roll_{stat}_{w}"] = getattr(roller, stat)()
    return out


def add_calendar_features(df: pd.DataFrame, holiday_months: Iterable[int] = (12,)) -> pd.DataFrame:
    """Add calendar features from the index (known in advance, so no leakage).

    ``hour`` / ``day`` / ``week`` are kept for parity with the course slide; for a
    monthly series they are constant and get dropped by ``drop_constant_columns``.
    ``month_sin`` / ``month_cos`` encode the cyclic month for linear models.
    """
    out = df.copy()
    idx = out.index
    out["year"] = idx.year
    out["quarter"] = idx.quarter
    out["month"] = idx.month
    out["week"] = idx.isocalendar().week.to_numpy().astype(int)
    out["day"] = idx.day
    out["hour"] = idx.hour
    out["month_sin"] = np.sin(2 * np.pi * idx.month / 12)
    out["month_cos"] = np.cos(2 * np.pi * idx.month / 12)
    out["holiday_flag"] = idx.month.isin(list(holiday_months)).astype(int)
    return out


def drop_constant_columns(df: pd.DataFrame, keep: Iterable[str] = ()) -> pd.DataFrame:
    """Remove columns with a single unique value (no information for a model)."""
    keep = set(keep)
    constant = [c for c in df.columns if c not in keep and df[c].nunique(dropna=False) <= 1]
    return df.drop(columns=constant)


def build_gold(
    silver: pd.DataFrame,
    target: str,
    lags: Iterable[int] = (1, 2, 3, 12),
    windows: Iterable[int] = (3, 6, 12),
    holiday_months: Iterable[int] = (12,),
) -> pd.DataFrame:
    """Build the model-ready table: target + lag + rolling + calendar features, NaN rows dropped."""
    base = silver[[target]].copy()
    gold = add_lag_features(base, target, lags)
    gold = add_rolling_features(gold, target, windows)
    gold = add_calendar_features(gold, holiday_months)
    gold = drop_constant_columns(gold, keep=[target])
    return gold.dropna()
