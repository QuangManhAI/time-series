"""Helpers for the six Chapter 2 exercises (ACF/PACF, white noise, decomposition,
data quality, visualization) on AirPassengers.

Every plot function returns a matplotlib ``Figure``; the notebook displays it.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Dict, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.seasonal import STL, seasonal_decompose
from statsmodels.tsa.stattools import acf, pacf

AIR_PASSENGERS_URL = (
    "https://raw.githubusercontent.com/jbrownlee/Datasets/master/airline-passengers.csv"
)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Validated categorical palette (fixed order) + text/grid inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
SEQUENTIAL = LinearSegmentedColormap.from_list(
    "blue_seq", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
)
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.axisbelow": True, "grid.color": GRID, "axes.edgecolor": GRID,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "legend.frameon": False, "lines.linewidth": 2,
})


# ----------------------------------------------------------------------------- data
def load_air_passengers(path: Path, url: str = AIR_PASSENGERS_URL) -> pd.Series:
    """Load AirPassengers as a monthly (``MS``) float Series; download once if missing."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310 (fixed https URL)
            path.write_bytes(resp.read())
    df = pd.read_csv(path)
    index = pd.DatetimeIndex(pd.to_datetime(df["Month"], format="%Y-%m"), name="month", freq="MS")
    return pd.Series(df["Passengers"].astype(float).to_numpy(), index=index, name="passengers")


# ----------------------------------------------------------------- Bài 1: ACF/PACF
def acf_pacf_table(series: pd.Series, nlags: int = 40) -> pd.DataFrame:
    """ACF and PACF per lag with the 95% white-noise band ±1.96/sqrt(n) and significance flags."""
    s = series.dropna()
    bound = 1.96 / np.sqrt(len(s))
    table = pd.DataFrame(
        {"acf": acf(s, nlags=nlags), "pacf": pacf(s, nlags=nlags, method="ywm")},
        index=pd.RangeIndex(0, nlags + 1, name="lag"),
    )
    table["acf_significant"] = table["acf"].abs() > bound
    table["pacf_significant"] = table["pacf"].abs() > bound
    table.attrs["bound_95"] = bound
    return table.iloc[1:]


def plot_acf_pacf(series: pd.Series, lags: int = 40, title: str = "") -> Figure:
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    plot_acf(series.dropna(), lags=lags, ax=axes[0], color=BLUE, vlines_kwargs={"colors": BLUE})
    plot_pacf(series.dropna(), lags=lags, ax=axes[1], method="ywm", color=BLUE,
              vlines_kwargs={"colors": BLUE})
    axes[0].set_title(f"ACF — {title}")
    axes[1].set_title(f"PACF — {title}")
    for ax in axes:
        ax.set_xlabel("Lag")
    fig.tight_layout()
    return fig


# --------------------------------------------------------------- Bài 2: white noise
def generate_white_noise(n: int = 1000, sigma: float = 1.0, seed: int = 42) -> pd.Series:
    """``y_t ~ N(0, sigma^2)`` i.i.d."""
    rng = np.random.default_rng(seed)
    return pd.Series(rng.normal(0.0, sigma, n), name="white_noise")


def ljung_box(series: pd.Series, lags=(10, 20, 40)) -> pd.DataFrame:
    """Ljung-Box test, H0: no autocorrelation up to each lag (p > 0.05 -> consistent with white noise)."""
    return acorr_ljungbox(series.dropna(), lags=list(lags))


def share_inside_band(series: pd.Series, nlags: int = 40) -> float:
    """Share of lags 1..nlags whose ACF lies inside the 95% band."""
    table = acf_pacf_table(series, nlags)
    return float((~table["acf_significant"]).mean())


# ------------------------------------------------------------ Bài 3: decomposition
def decompose(series: pd.Series, method: str = "stl", model: str = "multiplicative",
              period: int = 12) -> pd.DataFrame:
    """Return observed/trend/seasonal/resid columns.

    ``stl`` is additive by construction, so a multiplicative STL is fitted on log(y)
    and mapped back with exp (seasonal and resid become factors around 1).
    """
    if method == "classical":
        r = seasonal_decompose(series, model=model, period=period)
        return pd.DataFrame({"observed": r.observed, "trend": r.trend,
                             "seasonal": r.seasonal, "resid": r.resid})
    if method != "stl":
        raise ValueError(f"unknown method {method!r}")
    target = np.log(series) if model == "multiplicative" else series
    r = STL(target, period=period, robust=True).fit()
    parts = pd.DataFrame({"observed": target, "trend": r.trend, "seasonal": r.seasonal, "resid": r.resid})
    return np.exp(parts) if model == "multiplicative" else parts


def seasonal_strength(parts: pd.DataFrame, multiplicative: bool = True) -> Dict[str, float]:
    """Hyndman strengths in [0, 1]: F = max(0, 1 - Var(R) / Var(X + R)) for trend and seasonal."""
    p = np.log(parts) if multiplicative else parts
    p = p.dropna()
    resid_var = p["resid"].var()
    return {
        "trend_strength": float(max(0.0, 1 - resid_var / (p["trend"] + p["resid"]).var())),
        "seasonal_strength": float(max(0.0, 1 - resid_var / (p["seasonal"] + p["resid"]).var())),
    }


def plot_decomposition(parts: pd.DataFrame, title: str, baseline: float = 1.0) -> Figure:
    fig, axes = plt.subplots(4, 1, figsize=(10, 8), sharex=True)
    for ax, col in zip(axes, ["observed", "trend", "seasonal", "resid"]):  # noqa: B905
        if col == "resid":
            ax.axhline(baseline, color=MUTED, linewidth=1)
            ax.scatter(parts.index, parts[col], s=10, color=BLUE)
        else:
            ax.plot(parts.index, parts[col], color=BLUE)
        ax.set_ylabel(col.capitalize())
    axes[0].set_title(title)
    fig.tight_layout()
    return fig


# ------------------------------------------------------------- Bài 4: data quality
def inject_missing(series: pd.Series, n_points: int = 8, gap: Tuple[int, int] = (60, 64),
                   seed: int = 7) -> pd.Series:
    """Copy with ``n_points`` random single NaNs plus one consecutive gap ``[start, end)``."""
    out = series.copy()
    rng = np.random.default_rng(seed)
    candidates = np.setdiff1d(np.arange(1, len(out) - 1), np.arange(gap[0] - 1, gap[1] + 1))
    out.iloc[rng.choice(candidates, size=n_points, replace=False)] = np.nan
    out.iloc[gap[0]:gap[1]] = np.nan
    return out


def inject_outliers(series: pd.Series, positions=(30, 85, 120), factors=(1.6, 0.5, 1.5)) -> pd.Series:
    """Copy with multiplicative spikes/dips at the given positions."""
    out = series.copy()
    for pos, f in zip(positions, factors):  # noqa: B905
        out.iloc[pos] = out.iloc[pos] * f
    return out


def fill_missing(series: pd.Series, method: str) -> pd.Series:
    if method == "ffill":
        return series.ffill()
    if method == "interpolate":
        return series.interpolate(method="time")
    raise ValueError(f"unknown method {method!r}")


def outliers_rolling(series: pd.Series, window: int = 12, k: float = 2.5) -> pd.Series:
    """Flag |y - rolling mean| > k * rolling std (centered window, so it follows the trend)."""
    mean = series.rolling(window, center=True, min_periods=window // 2).mean()
    std = series.rolling(window, center=True, min_periods=window // 2).std()
    return (series - mean).abs() > k * std


def outliers_zscore(series: pd.Series, threshold: float = 3.0) -> pd.Series:
    """Global z-score on the series (ignores trend)."""
    return ((series - series.mean()) / series.std()).abs() > threshold


def outliers_iqr(series: pd.Series, k: float = 1.5) -> pd.Series:
    """Global IQR rule on the series (ignores trend)."""
    q1, q3 = series.quantile([0.25, 0.75])
    return (series < q1 - k * (q3 - q1)) | (series > q3 + k * (q3 - q1))


def outliers_on_residual(series: pd.Series, method: str = "zscore", period: int = 12) -> pd.Series:
    """Apply z-score or IQR to the STL residual of log(y), i.e. after removing trend and seasonality."""
    resid = STL(np.log(series), period=period, robust=True).fit().resid
    return outliers_zscore(resid) if method == "zscore" else outliers_iqr(resid)


def plot_missing_before_after(truth: pd.Series, with_nan: pd.Series,
                              filled: Dict[str, pd.Series], title: str) -> Figure:
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(with_nan.index, with_nan, color=TEXT, label="With NaN (gaps)")
    missing = with_nan.isna()
    ax.scatter(truth.index[missing], truth[missing], s=40, facecolors="none", edgecolors=MUTED,
               linewidths=1.5, label="True value (hidden)", zorder=4)
    for (name, s), color in zip(filled.items(), [ORANGE, BLUE]):  # noqa: B905
        ax.scatter(s.index[missing], s[missing], s=22, color=color, label=name, zorder=5)
    ax.set_title(title)
    ax.set_ylabel("Passengers (thousands)")
    ax.legend(loc="upper left", fontsize=8)
    return fig


def plot_outliers(series: pd.Series, flags: Dict[str, pd.Series], cleaned: pd.Series,
                  truth: pd.Series, window: int = 12, k: float = 2.5) -> Figure:
    """Top: series, rolling mean ± k·std band and the points each method flags.
    Bottom: series after replacing the flagged points vs the true (pre-injection) series."""
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True, sharey=True)
    mean = series.rolling(window, center=True, min_periods=window // 2).mean()
    std = series.rolling(window, center=True, min_periods=window // 2).std()
    axes[0].fill_between(series.index, mean - k * std, mean + k * std, color="#cce3fd",
                         label=f"rolling mean ± {k}·std (window={window})")
    axes[0].plot(series.index, series, color=BLUE, label="Series with injected outliers")
    for (name, mask), color, marker, size in zip(flags.items(), [ORANGE, AQUA, TEXT], ["o", "s", "^"],  # noqa: B905
                                                 [260, 90, 60]):
        axes[0].scatter(series.index[mask], series[mask], s=size, facecolors="none", edgecolors=color,
                        linewidths=2, marker=marker, zorder=5, label=f"{name} ({int(mask.sum())})")
    axes[0].set_title("Before: which points does each method flag?")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[1].plot(truth.index, truth, color=MUTED, linestyle="--", linewidth=1.5, label="True series")
    axes[1].plot(cleaned.index, cleaned, color=BLUE, label="After: flagged points interpolated")
    axes[1].set_title("After")
    axes[1].legend(loc="upper left", fontsize=8)
    for ax in axes:
        ax.set_ylabel("Passengers (thousands)")
    fig.tight_layout()
    return fig


# ------------------------------------------------------------ Bài 5: visualization
def plot_line(series: pd.Series, title: str) -> Figure:
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(series.index, series, color=BLUE)
    peak = series.idxmax()
    ax.annotate(f"peak {series.max():.0f} ({peak:%m/%Y})", (peak, series.max()),
                xytext=(-120, -5), textcoords="offset points", color=TEXT, fontsize=9)
    ax.set_title(title)
    ax.set_ylabel("Passengers (thousands)")
    return fig


def plot_rolling(series: pd.Series, window: int = 12) -> Figure:
    """Rolling mean and rolling std in two panels (different scales -> never one dual axis)."""
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    axes[0].plot(series.index, series, color=GRID, linewidth=2, label="Series")
    axes[0].plot(series.index, series.rolling(window).mean(), color=BLUE, label=f"Rolling mean ({window})")
    axes[0].set_title(f"Rolling mean (window={window})")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[1].plot(series.index, series.rolling(window).std(), color=ORANGE)
    axes[1].set_title(f"Rolling std (window={window})")
    for ax in axes:
        ax.set_ylabel("Passengers (thousands)")
    fig.tight_layout()
    return fig


def plot_seasonal(series: pd.Series) -> Figure:
    """One line per year over Jan..Dec, coloured light->dark by year (sequential, ordered)."""
    years = sorted(set(series.index.year))
    colors = SEQUENTIAL(np.linspace(0.15, 1.0, len(years)))
    fig, ax = plt.subplots(figsize=(11, 5))
    for color, year in zip(colors, years):  # noqa: B905
        s = series[series.index.year == year]
        ax.plot(s.index.month, s.values, color=color, linewidth=1.8)
        if year in (years[0], years[-1]):
            ax.text(12.15, s.values[-1], str(year), color=MUTED, fontsize=9, va="center")
    ax.set_xticks(range(1, 13), MONTHS)
    ax.set_xlim(0.7, 12.9)
    ax.set_title(f"Seasonal plot: one line per year ({years[0]} lightest → {years[-1]} darkest)")
    ax.set_ylabel("Passengers (thousands)")
    return fig


def plot_heatmap(series: pd.Series) -> Figure:
    table = series.groupby([series.index.year, series.index.month]).first().unstack()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    im = ax.imshow(table.values, cmap=SEQUENTIAL, aspect="auto")
    ax.set_xticks(range(12), MONTHS)
    ax.set_yticks(range(len(table.index)), table.index)
    ax.grid(False)
    cut = np.nanpercentile(table.values, 60)
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            v = table.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7,
                    color="#ffffff" if v > cut else TEXT)
    fig.colorbar(im, ax=ax).set_label("Passengers (thousands)", color=MUTED)
    ax.set_title("Seasonality heatmap (year × month)")
    return fig
