"""Helpers for "Bài tập thực hành 3: Dự đoán chuỗi thời gian bằng Machine Learning".

Covers: loading AEP hourly data, lag / rolling features, X-y split, chronological
train/test split, XGBoost / Linear Regression / Random Forest, MAE/RMSE/MAPE,
feature importance, recursive multi-step forecasting and TimeSeriesSplit tuning.
Every feature at row t uses only y_{t-1}, y_{t-2}, ... (no leakage of y_t).
Plot functions return a matplotlib ``Figure``; the notebook displays it.
"""
from __future__ import annotations

import itertools
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor

# Public mirror of the Kaggle file robikscube/hourly-energy-consumption (AEP_hourly.csv).
AEP_URL = "https://raw.githubusercontent.com/panambY/Hourly_Energy_Consumption/master/data/AEP_hourly.csv"

# Validated categorical palette (fixed order) + text/grid inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.axisbelow": True, "grid.color": GRID, "axes.edgecolor": GRID,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "legend.frameon": False, "lines.linewidth": 1.5,
})


# ------------------------------------------------------------------ Bước 1: dữ liệu
def load_aep(path: Path, url: str = AEP_URL) -> Tuple[pd.Series, Dict[str, int]]:
    """Download once into ``path`` (Bronze), then return a clean hourly Series + a quality report.

    Cleaning: sort by time, average duplicated timestamps (DST), reindex to a full hourly
    grid and fill the missing hours by time interpolation.
    """
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 (fixed https URL)
            path.write_bytes(resp.read())
    df = pd.read_csv(path, parse_dates=["Datetime"])
    raw = df.set_index("Datetime")["AEP_MW"].astype(float)
    series = raw.groupby(level=0).mean().sort_index()
    full = pd.date_range(series.index.min(), series.index.max(), freq="h", name="datetime")
    report = {
        "rows_raw": int(len(raw)),
        "duplicated_timestamps": int(raw.index.duplicated().sum()),
        "missing_hours": int(len(full) - len(series)),
        "nan_values": int(raw.isna().sum()),
    }
    series = series.reindex(full).interpolate(method="time")
    series.name = "AEP_MW"
    return series, report


# --------------------------------------------------------------- Bước 2: lag features
def make_supervised(series: pd.Series, n_lags: int,
                    rolling_windows: Sequence[int] = ()) -> pd.DataFrame:
    """Turn y into a table: target ``y`` + ``lag_1..lag_p`` (+ rolling mean/std of past values).

    Rolling stats are computed on ``y.shift(1)`` so row t never sees y_t.
    Rows with NaN from the first max(p, window) hours are dropped.
    """
    frame = {"y": series}
    for k in range(1, n_lags + 1):
        frame[f"lag_{k}"] = series.shift(k)
    past = series.shift(1)
    for w in rolling_windows:
        frame[f"roll_mean_{w}"] = past.rolling(w).mean()
        frame[f"roll_std_{w}"] = past.rolling(w).std()
    return pd.DataFrame(frame).dropna()


# ----------------------------------------------------------------- Bước 3 & 4: split
def split_xy(table: pd.DataFrame, target: str = "y") -> Tuple[pd.DataFrame, pd.Series]:
    return table.drop(columns=target), table[target]


def chronological_split(X: pd.DataFrame, y: pd.Series, test_start: str):
    """Train = before ``test_start``, test = from ``test_start`` on. Never shuffled."""
    mask = X.index < pd.Timestamp(test_start)
    return X[mask], X[~mask], y[mask], y[~mask]


# ------------------------------------------------------------- Bước 5: models
def make_xgb(**params: Any) -> XGBRegressor:
    base = {"n_estimators": 500, "learning_rate": 0.05, "max_depth": 6, "subsample": 0.8,
            "colsample_bytree": 0.8, "tree_method": "hist", "n_jobs": -1, "random_state": 42}
    base.update(params)
    return XGBRegressor(**base)


# ----------------------------------------------------------- Bước 6: evaluation
def evaluate(y_true: Iterable[float], y_pred: Iterable[float]) -> Dict[str, float]:
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    err = yt - yp
    return {
        "MAE": float(np.mean(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "MAPE": float(np.mean(np.abs(err) / np.abs(yt)) * 100),
    }


# --------------------------------------------------------- Bước 7: importance
def feature_importance(model: XGBRegressor, columns: Sequence[str],
                       kind: str = "gain") -> pd.Series:
    """XGBoost importance (``gain`` by default), normalised to sum 1, sorted descending."""
    scores = model.get_booster().get_score(importance_type=kind)
    imp = pd.Series({c: scores.get(c, 0.0) for c in columns}, dtype=float)
    return (imp / imp.sum()).sort_values(ascending=False)


# --------------------------------------------------------- Nâng cao 2: multi-step
def recursive_forecast(model: Any, history: np.ndarray, n_lags: int, horizon: int,
                       rolling_windows: Sequence[int] = ()) -> np.ndarray:
    """Recursive multi-step forecast for many origins at once.

    ``history``: array (n_origins, L) of the last L >= max(n_lags, windows) actual values
    before each origin (oldest first). Each predicted value is appended and reused as a lag.
    Returns an array (n_origins, horizon). The feature order matches ``make_supervised``.
    """
    hist = np.asarray(history, dtype=float).copy()
    out = np.empty((hist.shape[0], horizon))
    for h in range(horizon):
        cols = [hist[:, -k] for k in range(1, n_lags + 1)]
        for w in rolling_windows:
            win = hist[:, -w:]
            cols += [win.mean(axis=1), win.std(axis=1, ddof=1)]
        pred = model.predict(np.column_stack(cols))
        out[:, h] = pred
        hist = np.column_stack([hist, pred])
    return out


def daily_origins(series: pd.Series, start: str, horizon: int, lookback: int,
                  hour: int = 0) -> Tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    """Origins at ``hour`` each day from ``start``: past ``lookback`` values and next ``horizon`` actuals."""
    values = series.to_numpy()
    pos = np.flatnonzero((series.index >= pd.Timestamp(start)) & (series.index.hour == hour))
    pos = pos[(pos >= lookback) & (pos + horizon <= len(values))]
    history = np.stack([values[p - lookback:p] for p in pos])
    actual = np.stack([values[p:p + horizon] for p in pos])
    return series.index[pos], history, actual


# ------------------------------------------------------------ Nâng cao 3: tuning
def tune_xgb(X: pd.DataFrame, y: pd.Series, grid: Dict[str, List[Any]],
             n_splits: int = 4, test_size: Optional[int] = None) -> pd.DataFrame:
    """Grid search with ``TimeSeriesSplit`` (expanding window). Returns mean/std CV MAE per combo."""
    tscv = TimeSeriesSplit(n_splits=n_splits, test_size=test_size)
    keys = list(grid)
    rows = []
    for combo in itertools.product(*(grid[k] for k in keys)):
        params = dict(zip(keys, combo))  # noqa: B905 (py3.9)
        maes = []
        for tr, va in tscv.split(X):
            model = make_xgb(**params).fit(X.iloc[tr], y.iloc[tr])
            maes.append(evaluate(y.iloc[va], model.predict(X.iloc[va]))["MAE"])
        rows.append({**params, "cv_mae_mean": float(np.mean(maes)), "cv_mae_std": float(np.std(maes))})
    return pd.DataFrame(rows).sort_values("cv_mae_mean").reset_index(drop=True)


# ------------------------------------------------------------------- plots
def plot_series(series: pd.Series, title: str) -> Figure:
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(series.index, series.to_numpy(), color=BLUE, linewidth=0.4, alpha=0.6, label="Theo giờ")
    daily = series.resample("D").mean()
    ax.plot(daily.index, daily.to_numpy(), color=TEXT, linewidth=1, label="Trung bình ngày")
    ax.set_title(title, color=TEXT)
    ax.set_ylabel("MW")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2)
    fig.tight_layout()
    return fig


def plot_profiles(series: pd.Series) -> Figure:
    """Mean load by hour of day and by day of week (two small panels, one measure)."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
    by_hour = series.groupby(series.index.hour).mean()
    axes[0].plot(by_hour.index, by_hour.to_numpy(), color=BLUE, marker="o", markersize=4)
    axes[0].set_title("Trung bình theo giờ trong ngày", color=TEXT)
    axes[0].set_xticks(range(0, 24, 3))
    axes[0].set_xlabel("Giờ")
    axes[0].set_ylabel("MW")
    by_dow = series.groupby(series.index.dayofweek).mean()
    axes[1].bar(by_dow.index, by_dow.to_numpy(), color=BLUE, width=0.6)
    axes[1].set_title("Trung bình theo thứ trong tuần", color=TEXT)
    axes[1].set_xticks(range(7))
    axes[1].set_xticklabels(["T2", "T3", "T4", "T5", "T6", "T7", "CN"])
    axes[1].set_ylabel("MW")
    fig.tight_layout()
    return fig


def plot_split(y_train: pd.Series, y_test: pd.Series) -> Figure:
    fig, ax = plt.subplots(figsize=(12, 3.6))
    tr = y_train.resample("D").mean()
    te = y_test.resample("D").mean()
    ax.plot(tr.index, tr.to_numpy(), color=BLUE, linewidth=1, label=f"Train ({len(y_train):,} giờ)")
    ax.plot(te.index, te.to_numpy(), color=ORANGE, linewidth=1, label=f"Test ({len(y_test):,} giờ)")
    ax.axvline(y_test.index[0], color=MUTED, linestyle="--", linewidth=1)
    ax.set_title("Chia train / test theo thời gian (trung bình ngày)", color=TEXT)
    ax.set_ylabel("MW")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2)
    fig.tight_layout()
    return fig


def plot_forecast(y_true: pd.Series, preds: Dict[str, pd.Series], title: str) -> Figure:
    """Actual vs up to two prediction series on one window."""
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(y_true.index, y_true.to_numpy(), color=TEXT, linewidth=2, label="Thực tế")
    for (name, pred), color in zip(preds.items(), [BLUE, ORANGE]):  # noqa: B905 (py3.9)
        ax.plot(pred.index, pred.to_numpy(), color=color, linewidth=1.5, linestyle="--", label=name)
    ax.set_title(title, color=TEXT)
    ax.set_ylabel("MW")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=3)
    fig.tight_layout()
    return fig


def plot_importance(imp: pd.Series, top: int = 15, title: str = "Feature importance (gain)") -> Figure:
    top_imp = imp.head(top)[::-1]
    fig, ax = plt.subplots(figsize=(8, 0.35 * len(top_imp) + 1.2))
    ax.barh(top_imp.index, top_imp.to_numpy(), color=BLUE, height=0.6)
    for y, v in enumerate(top_imp.to_numpy()):
        ax.text(v, y, f" {v:.1%}", va="center", color=TEXT, fontsize=9)
    ax.set_title(title, color=TEXT)
    ax.set_xlabel("Tỉ trọng gain")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, top_imp.max() * 1.15)
    fig.tight_layout()
    return fig


def plot_metric_by(values: pd.DataFrame, title: str, xlabel: str, ylabel: str = "MAE (MW)") -> Figure:
    """One measure across an ordered x (lags p, horizon h, ...); one line per column (max 2)."""
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = np.arange(len(values))
    for (name, col), color in zip(values.items(), [BLUE, ORANGE]):  # noqa: B905 (py3.9)
        v = col.to_numpy()
        ax.plot(x, v, color=color, marker="o", markersize=6, label=name)
        # Values are labelled only for a single line; with two the table carries them.
        if values.shape[1] == 1:
            for i in sorted({0, len(v) - 1, int(np.argmin(v))}):
                ax.annotate(f"{v[i]:,.0f}", (x[i], v[i]), textcoords="offset points", xytext=(0, 8),
                            ha="center", color=TEXT, fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels([str(i) for i in values.index])
    ax.set_title(title, color=TEXT)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if values.shape[1] > 1:
        ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2)
    fig.tight_layout()
    return fig
