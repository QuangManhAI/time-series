"""Bronze -> Silver: timestamp hygiene, regular frequency, imputation, outlier flags, transforms.

Every function is pure (returns new objects) so it can be tested on synthetic data.
"""
from __future__ import annotations

import warnings
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss


@dataclass
class TimestampReport:
    """Result of auditing a time index before cleaning."""

    n_rows: int
    start: str
    end: str
    is_monotonic_increasing: bool
    n_duplicate_timestamps: int
    expected_freq: str
    inferred_freq: Optional[str]
    n_missing_intervals: int
    missing_timestamps: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def parse_timestamps(
    df: pd.DataFrame,
    time_col: str,
    value_col: str,
    fmt: Optional[str] = None,
    tz: Optional[str] = "UTC",
) -> pd.DataFrame:
    """Parse ``time_col`` into a DatetimeIndex and ``value_col`` into floats.

    The original row order is kept (no sorting here) so that ``audit_timestamps``
    can still detect non-monotonic input. Naive timestamps are localized to ``tz``;
    aware timestamps are converted to ``tz``.
    """
    index = pd.to_datetime(df[time_col], format=fmt, errors="raise")
    index = pd.DatetimeIndex(index, name="timestamp")
    if tz is not None:
        index = index.tz_localize(tz) if index.tz is None else index.tz_convert(tz)
    values = pd.to_numeric(df[value_col].replace("", np.nan), errors="coerce").astype(float)
    return pd.DataFrame({value_col: values.to_numpy()}, index=index)


def audit_timestamps(index: pd.DatetimeIndex, expected_freq: str) -> TimestampReport:
    """Check monotonicity, duplicates and gaps against ``expected_freq``."""
    unique_sorted = index.drop_duplicates().sort_values()
    full_range = pd.date_range(unique_sorted[0], unique_sorted[-1], freq=expected_freq)
    missing = full_range.difference(unique_sorted)
    inferred = pd.infer_freq(unique_sorted) if len(unique_sorted) >= 3 else None
    return TimestampReport(
        n_rows=int(len(index)),
        start=unique_sorted[0].isoformat(),
        end=unique_sorted[-1].isoformat(),
        is_monotonic_increasing=bool(index.is_monotonic_increasing),
        n_duplicate_timestamps=int(index.duplicated().sum()),
        expected_freq=expected_freq,
        inferred_freq=inferred,
        n_missing_intervals=int(len(missing)),
        missing_timestamps=[ts.isoformat() for ts in missing],
    )


def drop_duplicate_timestamps(df: pd.DataFrame, agg: str = "mean") -> pd.DataFrame:
    """Sort by time and collapse duplicate timestamps with ``agg`` (mean/sum/max/min/first/last)."""
    return df.sort_index().groupby(level=0).agg(agg)


def regularize_frequency(df: pd.DataFrame, freq: str, agg: str = "mean") -> pd.DataFrame:
    """Resample onto a uniform grid; empty bins become NaN (to be imputed explicitly)."""
    return df.resample(freq).agg(agg)


def impute_missing(series: pd.Series, method: str = "interpolate") -> pd.Series:
    """Fill gaps with ``ffill``, ``bfill``, ``interpolate`` (time-linear) or ``rolling_mean``."""
    if method == "ffill":
        return series.ffill()
    if method == "bfill":
        return series.bfill()
    if method == "interpolate":
        return series.interpolate(method="time", limit_direction="both")
    if method == "rolling_mean":
        trailing = series.rolling(window=3, min_periods=1).mean().shift(1)
        return series.fillna(trailing).ffill().bfill()
    raise ValueError(f"unknown imputation method: {method!r}")


def flag_outliers_iqr(series: pd.Series, k: float = 1.5) -> pd.Series:
    """Boolean mask of points outside ``[Q1 - k*IQR, Q3 + k*IQR]``."""
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    return (series < q1 - k * iqr) | (series > q3 + k * iqr)


def flag_outliers_rolling_zscore(series: pd.Series, window: int = 12, threshold: float = 3.0) -> pd.Series:
    """Boolean mask of points whose deviation from a centered rolling mean exceeds ``threshold`` std.

    Centered windows look ahead, which is fine for *descriptive* quality flags in
    Silver; never use this as a model feature.
    """
    mean = series.rolling(window, center=True, min_periods=window // 2).mean()
    std = series.rolling(window, center=True, min_periods=window // 2).std()
    z = (series - mean) / std.replace(0, np.nan)
    return z.abs() > threshold


def log_transform(series: pd.Series) -> pd.Series:
    """Natural log; requires strictly positive values (stabilises multiplicative variance)."""
    if (series <= 0).any():
        raise ValueError("log_transform requires strictly positive values")
    return np.log(series)


def difference(series: pd.Series, lag: int = 1) -> pd.Series:
    """``y_t - y_{t-lag}``; ``lag=12`` is the seasonal difference for monthly data."""
    return series.diff(lag)


def check_stationarity(series: pd.Series, alpha: float = 0.05) -> Dict[str, Any]:
    """Run ADF (H0: unit root) and KPSS (H0: stationary) and combine the verdicts."""
    clean = series.dropna()
    adf_stat, adf_p, *_ = adfuller(clean, autolag="AIC")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # KPSS warns when p-value is outside its lookup table
        kpss_stat, kpss_p, *_ = kpss(clean, regression="c", nlags="auto")
    adf_stationary = adf_p < alpha
    kpss_stationary = kpss_p >= alpha
    return {
        "n_obs": int(len(clean)),
        "adf_statistic": float(adf_stat),
        "adf_pvalue": float(adf_p),
        "kpss_statistic": float(kpss_stat),
        "kpss_pvalue": float(kpss_p),
        "is_stationary": bool(adf_stationary and kpss_stationary),
    }


def build_silver(
    raw: pd.DataFrame,
    time_col: str,
    value_col: str,
    freq: str,
    target_name: str,
    time_format: Optional[str] = None,
    tz: Optional[str] = "UTC",
    impute_method: str = "interpolate",
) -> Tuple[pd.DataFrame, TimestampReport]:
    """Full Bronze -> Silver step.

    Output columns: ``<target_name>`` (clean values), ``is_imputed``,
    ``is_outlier_iqr``, ``is_outlier_rolling_z``. Index: tz-aware regular DatetimeIndex.
    """
    parsed = parse_timestamps(raw, time_col, value_col, fmt=time_format, tz=tz)
    report = audit_timestamps(parsed.index, freq)
    deduped = drop_duplicate_timestamps(parsed)
    regular = regularize_frequency(deduped, freq)
    values = regular[value_col]
    imputed = impute_missing(values, impute_method)
    silver = pd.DataFrame(
        {
            target_name: imputed,
            "is_imputed": values.isna(),
            "is_outlier_iqr": flag_outliers_iqr(imputed),
            "is_outlier_rolling_z": flag_outliers_rolling_zscore(imputed),
        },
        index=regular.index,
    )
    silver.index.name = "timestamp"
    return silver, report


def write_layer_csv(df: pd.DataFrame, path) -> None:
    """Write a Silver/Gold table with ISO-8601 timestamps (no pyarrow dependency)."""
    out = df.copy()
    out.index = [ts.isoformat() for ts in out.index]
    out.index.name = "timestamp"
    out.to_csv(path)


def read_layer_csv(path) -> pd.DataFrame:
    """Inverse of ``write_layer_csv``: restores a tz-aware DatetimeIndex."""
    df = pd.read_csv(path, index_col="timestamp")
    df.index = pd.DatetimeIndex(pd.to_datetime(df.index, utc=True), name="timestamp")
    return df
