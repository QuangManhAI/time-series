"""Chronological splitting, forecast metrics and baseline forecasters (no shuffling anywhere)."""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

import numpy as np
import pandas as pd


def chronological_split(df: pd.DataFrame, test_size: float = 0.2) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split by position: the first ``1 - test_size`` share is train, the rest is test."""
    if not 0 < test_size < 1:
        raise ValueError("test_size must be in (0, 1)")
    if not df.index.is_monotonic_increasing:
        raise ValueError("index must be sorted chronologically before splitting")
    cut = int(round(len(df) * (1 - test_size)))
    return df.iloc[:cut], df.iloc[cut:]


def _as_arrays(y_true, y_pred) -> Tuple[np.ndarray, np.ndarray]:
    a = np.asarray(y_true, dtype=float)
    b = np.asarray(y_pred, dtype=float)
    if a.shape != b.shape:
        raise ValueError(f"shape mismatch: {a.shape} vs {b.shape}")
    return a, b


def mae(y_true, y_pred) -> float:
    a, b = _as_arrays(y_true, y_pred)
    return float(np.mean(np.abs(a - b)))


def rmse(y_true, y_pred) -> float:
    a, b = _as_arrays(y_true, y_pred)
    return float(np.sqrt(np.mean((a - b) ** 2)))


def mape(y_true, y_pred) -> float:
    """Mean absolute percentage error, in percent. Undefined when ``y_true`` contains 0."""
    a, b = _as_arrays(y_true, y_pred)
    if np.any(a == 0):
        raise ValueError("MAPE is undefined when y_true contains zeros")
    return float(np.mean(np.abs((a - b) / a)) * 100)


def smape(y_true, y_pred) -> float:
    """Symmetric MAPE in percent (0-200); a pair of zeros contributes 0."""
    a, b = _as_arrays(y_true, y_pred)
    denom = np.abs(a) + np.abs(b)
    ratio = np.divide(2 * np.abs(a - b), denom, out=np.zeros_like(denom), where=denom != 0)
    return float(np.mean(ratio) * 100)


def mase(y_true, y_pred, y_train, m: int = 1) -> float:
    """MAE scaled by the in-sample MAE of the seasonal-naive forecast with period ``m``.

    < 1 means the model beats the (seasonal) naive benchmark on average.
    """
    a, b = _as_arrays(y_true, y_pred)
    train = np.asarray(y_train, dtype=float)
    if len(train) <= m:
        raise ValueError("y_train must be longer than the seasonal period m")
    scale = np.mean(np.abs(train[m:] - train[:-m]))
    if scale == 0:
        raise ValueError("MASE scale is zero (constant training series)")
    return float(np.mean(np.abs(a - b)) / scale)


def compute_all_metrics(y_true, y_pred, y_train, m: int = 12) -> Dict[str, float]:
    """MAE, RMSE, MAPE, SMAPE and MASE in one dict."""
    return {
        "MAE": mae(y_true, y_pred),
        "RMSE": rmse(y_true, y_pred),
        "MAPE": mape(y_true, y_pred),
        "SMAPE": smape(y_true, y_pred),
        "MASE": mase(y_true, y_pred, y_train, m),
    }


def naive_one_step(history: pd.Series, index: pd.Index) -> pd.Series:
    """One-step-ahead naive: forecast for ``t`` is the observed value at ``t-1``."""
    return history.shift(1).reindex(index)


def seasonal_naive_one_step(history: pd.Series, index: pd.Index, m: int = 12) -> pd.Series:
    """One-step-ahead seasonal naive: forecast for ``t`` is the value at ``t-m``."""
    return history.shift(m).reindex(index)


def rolling_origin_backtest(
    df: pd.DataFrame,
    target: str,
    fit_predict: Callable[[pd.DataFrame, pd.DataFrame], np.ndarray],
    n_folds: int = 4,
    test_window: int = 12,
    m: int = 12,
) -> List[Dict[str, float]]:
    """Expanding-window backtest: each fold trains on everything before its test window.

    ``fit_predict(train_df, test_df)`` must return predictions for ``test_df``.
    Folds are laid out back to back at the end of the series.
    """
    if n_folds * test_window >= len(df):
        raise ValueError("not enough rows for the requested folds")
    results: List[Dict[str, float]] = []
    start = len(df) - n_folds * test_window
    for fold in range(n_folds):
        cut = start + fold * test_window
        train, test = df.iloc[:cut], df.iloc[cut : cut + test_window]
        preds = fit_predict(train, test)
        metrics = compute_all_metrics(test[target], preds, train[target], m)
        metrics.update(
            {
                "fold": fold + 1,
                "train_end": train.index[-1].strftime("%Y-%m"),
                "test_start": test.index[0].strftime("%Y-%m"),
                "test_end": test.index[-1].strftime("%Y-%m"),
            }
        )
        results.append(metrics)
    return results
