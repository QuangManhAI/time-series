"""Helpers for "Bài tập thực hành 2: Kiểm định ADF & Chuẩn bị mô hình ARIMA/SARIMA".

Covers: loading a monthly CSV, ADF test, ACF/PACF, chronological split, ARIMA/SARIMA
fitting on log(y), residual diagnostics, forecasting and MAE/RMSE/MAPE.
Plot functions return a matplotlib ``Figure``; the notebook displays it.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import acf, adfuller, pacf

A10_URL = "https://raw.githubusercontent.com/selva86/datasets/master/a10.csv"
AIR_PASSENGERS_URL = "https://raw.githubusercontent.com/jbrownlee/Datasets/master/airline-passengers.csv"

# Validated categorical palette (fixed order) + text/grid inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.axisbelow": True, "grid.color": GRID, "axes.edgecolor": GRID,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "legend.frameon": False, "lines.linewidth": 2,
})


# ----------------------------------------------------------------------------- data
def load_monthly_csv(path: Path, url: str, date_col: str, value_col: str,
                     date_format: Optional[str] = None, name: str = "value") -> pd.Series:
    """Download once into ``path`` (Bronze), then return a float Series with a monthly ``MS`` index."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310 (fixed https URL)
            path.write_bytes(resp.read())
    df = pd.read_csv(path)
    index = pd.DatetimeIndex(pd.to_datetime(df[date_col], format=date_format), name="date")
    series = pd.Series(df[value_col].astype(float).to_numpy(), index=index, name=name).sort_index()
    return series.asfreq("MS")


# ------------------------------------------------------------------------ ADF test
def adf_test(series: pd.Series, alpha: float = 0.05) -> Dict[str, Any]:
    """Augmented Dickey-Fuller. H0: the series has a unit root (non-stationary).

    p < alpha -> reject H0 -> stationary.
    """
    stat, pvalue, used_lag, nobs, crit, _ = adfuller(series.dropna(), autolag="AIC")
    return {
        "adf_statistic": float(stat),
        "p_value": float(pvalue),
        "used_lag": int(used_lag),
        "n_obs": int(nobs),
        "critical_1%": float(crit["1%"]),
        "critical_5%": float(crit["5%"]),
        "critical_10%": float(crit["10%"]),
        "conclusion": "Dừng" if pvalue < alpha else "Không dừng",
    }


# ------------------------------------------------------------------- ACF / PACF
def significant_lags(series: pd.Series, nlags: int = 36) -> Dict[str, Any]:
    """Lags whose ACF / PACF exceed the 95% band ±1.96/sqrt(n)."""
    s = series.dropna()
    bound = 1.96 / np.sqrt(len(s))
    a = acf(s, nlags=nlags)
    p = pacf(s, nlags=nlags, method="ywm")
    return {
        "bound_95": float(bound),
        "acf": {k: round(float(a[k]), 3) for k in range(1, nlags + 1) if abs(a[k]) > bound},
        "pacf": {k: round(float(p[k]), 3) for k in range(1, nlags + 1) if abs(p[k]) > bound},
    }


def plot_acf_pacf(series: pd.Series, lags: int = 36, title: str = "") -> Figure:
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    plot_acf(series.dropna(), lags=lags, ax=axes[0], color=BLUE, vlines_kwargs={"colors": BLUE})
    plot_pacf(series.dropna(), lags=lags, ax=axes[1], method="ywm", color=BLUE,
              vlines_kwargs={"colors": BLUE})
    axes[0].set_title(f"ACF — {title}")
    axes[1].set_title(f"PACF — {title}")
    for ax in axes:
        ax.set_xlabel("Lag (months)")
    fig.tight_layout()
    return fig


# ------------------------------------------------------------- split / fit / eval
def chronological_split(series: pd.Series, train_size: float = 0.8) -> Tuple[pd.Series, pd.Series]:
    """First ``train_size`` share is train, the rest is test. No shuffling."""
    cut = int(round(len(series) * train_size))
    return series.iloc[:cut], series.iloc[cut:]


def fit_arima(train: pd.Series, order: Tuple[int, int, int],
              seasonal_order: Tuple[int, int, int, int] = (0, 0, 0, 0), log: bool = True):
    """Fit ARIMA / SARIMA on log(train) (or train) and return the statsmodels result."""
    endog = np.log(train) if log else train
    return ARIMA(endog, order=order, seasonal_order=seasonal_order).fit()


def residuals(result, order: Tuple[int, int, int],
              seasonal_order: Tuple[int, int, int, int] = (0, 0, 0, 0)) -> pd.Series:
    """In-sample residuals without the first d + D*s burn-in points (they are just the raw level)."""
    burn = order[1] + seasonal_order[1] * seasonal_order[3]
    return result.resid.iloc[burn:]


def model_report(result, order, seasonal_order=(0, 0, 0, 0), lb_lags=(12, 24)) -> Dict[str, Any]:
    """AIC, BIC, convergence flag and residual checks (mean, Ljung-Box p-values)."""
    resid = residuals(result, order, seasonal_order)
    lb = acorr_ljungbox(resid, lags=list(lb_lags))
    report = {
        "AIC": float(result.aic),
        "BIC": float(result.bic),
        "converged": bool(result.mle_retvals.get("converged", False)),
        "resid_mean": float(resid.mean()),
        "resid_std": float(resid.std()),
    }
    for lag, p in zip(lb_lags, lb["lb_pvalue"]):  # noqa: B905
        report[f"ljung_box_p_lag{lag}"] = float(p)
    return report


def forecast(result, steps: int, log: bool = True, alpha: float = 0.05) -> pd.DataFrame:
    """Point forecast + (1-alpha) interval, mapped back to the original scale if ``log``."""
    fc = result.get_forecast(steps)
    out = pd.concat([fc.predicted_mean.rename("forecast"), fc.conf_int(alpha=alpha)], axis=1)
    out.columns = ["forecast", "lower", "upper"]
    return np.exp(out) if log else out


def evaluate(y_true: pd.Series, y_pred: pd.Series) -> Dict[str, float]:
    """MAE, RMSE, MAPE (%)."""
    err = np.asarray(y_true, dtype=float) - np.asarray(y_pred, dtype=float)
    return {
        "MAE": float(np.mean(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "MAPE": float(np.mean(np.abs(err) / np.abs(np.asarray(y_true, dtype=float))) * 100),
    }


# ------------------------------------------------------------------------- plots
def plot_series(series: pd.Series, title: str, ylabel: str, rolling: Optional[int] = 12) -> Figure:
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(series.index, series, color=BLUE, label="Series")
    if rolling:
        ax.plot(series.index, series.rolling(rolling, center=True).mean(), color=ORANGE,
                label=f"{rolling}-month rolling mean")
        ax.legend(loc="upper left")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    return fig


def plot_residuals(resid: pd.Series, title: str, lags: int = 36) -> Figure:
    """Residuals over time and their ACF."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 3.8), gridspec_kw={"width_ratios": [1.4, 1]})
    axes[0].axhline(0, color=MUTED, linewidth=1)
    axes[0].plot(resid.index, resid, color=BLUE, linewidth=1.3)
    axes[0].set_title(f"Residuals over time — {title}")
    plot_acf(resid, lags=lags, ax=axes[1], color=BLUE, vlines_kwargs={"colors": BLUE})
    axes[1].set_title(f"ACF of residuals — {title}")
    axes[1].set_xlabel("Lag (months)")
    fig.tight_layout()
    return fig


def plot_forecast(train: pd.Series, test: pd.Series, forecasts: Dict[str, pd.DataFrame],
                  title: str, ylabel: str) -> Figure:
    """Train, Test (actual) and up to two forecasts; the first one carries its 95% interval."""
    if len(forecasts) > 2:
        raise ValueError("at most 2 forecasts per chart")
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(train.index, train, color=MUTED, linewidth=1.6, label="Train")
    ax.plot(test.index, test, color=TEXT, linewidth=2, label="Test (actual)")
    for i, (name, fc) in enumerate(forecasts.items()):
        color = [BLUE, ORANGE][i]
        if i == 0:
            ax.fill_between(fc.index, fc["lower"], fc["upper"], color=color, alpha=0.12,
                            linewidth=0, label=f"95% interval — {name}")
        ax.plot(fc.index, fc["forecast"], color=color, linestyle="--", linewidth=2, label=f"Forecast — {name}")
    ax.axvline(test.index[0], color=MUTED, linewidth=1, linestyle=":")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left", fontsize=8)
    return fig
