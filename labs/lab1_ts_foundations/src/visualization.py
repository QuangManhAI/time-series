"""Static matplotlib charts for Lab 1 (one y-axis per chart, recessive grid, validated palette).

Every ``plot_*`` function returns a ``Figure`` and never calls ``plt.show``; callers
decide whether to display or save (``save_figure``).
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tsa.seasonal import seasonal_decompose

# Reference palette (light mode) from the dataviz skill: categorical slots in fixed order.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
UP = "#257de0"  # diverging pole (increase)
DOWN = "#ec4647"  # diverging pole (decrease)
SEQUENTIAL = LinearSegmentedColormap.from_list(
    "blue_seq", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
)
MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_SECONDARY,
        "axes.titlecolor": TEXT_PRIMARY,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_SECONDARY,
        "ytick.color": TEXT_SECONDARY,
        "legend.frameon": False,
        "lines.linewidth": 2,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
    }
)


def _naive_index(series: pd.Series) -> pd.Series:
    """Drop the timezone for plotting (matplotlib date axes read cleaner without +00:00)."""
    out = series.copy()
    if isinstance(out.index, pd.DatetimeIndex) and out.index.tz is not None:
        out.index = out.index.tz_localize(None)
    return out


def _yearly_totals(series: pd.Series) -> pd.Series:
    s = _naive_index(series)
    return s.groupby(s.index.year).sum()


def save_figure(fig: Figure, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_line(series: pd.Series, title: str, ylabel: str, window: int = 12) -> Figure:
    """Line chart with a 12-month rolling mean to expose the trend."""
    s = _naive_index(series)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(s.index, s.values, color=SERIES[0], label="Monthly value")
    roll = s.rolling(window, center=True).mean()
    ax.plot(roll.index, roll.values, color=SERIES[1], label=f"{window}-month rolling mean")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left")
    return fig


def plot_bar_yearly(series: pd.Series, title: str, ylabel: str) -> Figure:
    """Bar chart of yearly totals (compare discrete periods)."""
    totals = _yearly_totals(series)
    fig, ax = plt.subplots(figsize=(10, 4))
    x = np.arange(len(totals))
    bars = ax.bar(x, totals.values, color=SERIES[0], width=0.7)
    ax.set_xticks(x, [str(year) for year in totals.index])
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in totals.values], color=TEXT_SECONDARY, fontsize=8, padding=2)
    ax.grid(axis="x", visible=False)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    return fig


def plot_area_cumulative(series: pd.Series, title: str, ylabel: str) -> Figure:
    """Area chart of the cumulative total (scale / 'fill' over time)."""
    s = _naive_index(series).cumsum()
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.fill_between(s.index, s.values, color=SERIES[0], alpha=0.25, linewidth=0)
    ax.plot(s.index, s.values, color=SERIES[0])
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.set_ylim(bottom=0)
    return fig


def plot_yoy_comparison(series: pd.Series, title: str, ylabel: str) -> Figure:
    """Trend chart: last year vs the year before, month by month, with the YoY % annotated."""
    s = _naive_index(series)
    years = sorted(set(s.index.year))
    this_year, last_year = years[-1], years[-2]
    cur = s[s.index.year == this_year].to_numpy()
    prev = s[s.index.year == last_year].to_numpy()
    x = np.arange(12)
    width = 0.38
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(x - width / 2 - 0.01, prev, width, color=SERIES[1], label=str(last_year))
    ax.bar(x + width / 2 + 0.01, cur, width, color=SERIES[0], label=str(this_year))
    yoy = (cur.sum() / prev.sum() - 1) * 100
    ax.set_xticks(x, MONTH_LABELS)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"{title} (YoY total {yoy:+.1f}%)")
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left", ncol=2)
    return fig


def plot_waterfall_yearly(series: pd.Series, title: str, ylabel: str) -> Figure:
    """Waterfall of year-over-year changes in the yearly total, from the first year to the last."""
    totals = _yearly_totals(series)
    deltas = totals.diff().dropna()
    labels = [str(totals.index[0])] + [str(y) for y in deltas.index] + [f"{totals.index[-1]}\ntotal"]
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.bar(0, totals.iloc[0], color=TEXT_SECONDARY, width=0.7)
    running = totals.iloc[0]
    for i, d in enumerate(deltas.values, start=1):
        bottom = running if d >= 0 else running + d
        ax.bar(i, abs(d), bottom=bottom, color=UP if d >= 0 else DOWN, width=0.7)
        ax.text(i, running + max(d, 0) + totals.max() * 0.01, f"{d:+,.0f}", ha="center", fontsize=8, color=TEXT_SECONDARY)
        running += d
    ax.bar(len(labels) - 1, totals.iloc[-1], color=TEXT_SECONDARY, width=0.7)
    ax.set_xticks(range(len(labels)), labels, fontsize=8)
    ax.grid(axis="x", visible=False)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.text(0.01, 0.97, "gray = yearly level · blue = increase · red = decrease", transform=ax.transAxes,
            ha="left", va="top", fontsize=8, color=TEXT_SECONDARY)
    return fig


def plot_decomposition(series: pd.Series, model: str = "multiplicative", period: int = 12) -> Figure:
    """Observed / Trend / Seasonal / Residual panels (classical decomposition)."""
    s = _naive_index(series).asfreq("MS")
    result = seasonal_decompose(s, model=model, period=period)
    parts = [("Observed", result.observed), ("Trend", result.trend),
             ("Seasonal", result.seasonal), ("Residual", result.resid)]
    fig, axes = plt.subplots(4, 1, figsize=(10, 8), sharex=True)
    for i, (name, comp) in enumerate(parts):
        ax = axes[i]
        if name == "Residual":
            ax.axhline(1.0 if model == "multiplicative" else 0.0, color=TEXT_SECONDARY, linewidth=1)
            ax.scatter(comp.index, comp.values, s=10, color=SERIES[0])
        else:
            ax.plot(comp.index, comp.values, color=SERIES[0])
        ax.set_ylabel(name)
    axes[0].set_title(f"Classical {model} decomposition (period={period})")
    fig.tight_layout()
    return fig


def plot_acf_pacf(series: pd.Series, lags: int, title: str) -> Figure:
    """ACF and PACF side by side with 95% confidence bands."""
    s = series.dropna()
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    plot_acf(s, lags=lags, ax=axes[0], color=SERIES[0], vlines_kwargs={"colors": SERIES[0]})
    plot_pacf(s, lags=lags, ax=axes[1], method="ywm", color=SERIES[0], vlines_kwargs={"colors": SERIES[0]})
    axes[0].set_title(f"ACF — {title}")
    axes[1].set_title(f"PACF — {title}")
    for ax in axes:
        ax.set_xlabel("Lag (months)")
    fig.tight_layout()
    return fig


def plot_seasonal_heatmap(series: pd.Series, title: str, value_label: str) -> Figure:
    """Year x month heatmap (single-hue sequential scale), every cell labelled."""
    s = _naive_index(series)
    table = pd.DataFrame({"year": s.index.year, "month": s.index.month, "v": s.values}).pivot(
        index="year", columns="month", values="v"
    )
    fig, ax = plt.subplots(figsize=(10, 5.5))
    im = ax.imshow(table.values, cmap=SEQUENTIAL, aspect="auto")
    ax.set_xticks(range(12), MONTH_LABELS)
    ax.set_yticks(range(len(table.index)), table.index)
    ax.grid(False)
    threshold = np.nanpercentile(table.values, 60)
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            v = table.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7,
                    color="#ffffff" if v > threshold else TEXT_PRIMARY)
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label(value_label, color=TEXT_SECONDARY)
    ax.set_title(title)
    return fig


def plot_monthly_boxplot(series: pd.Series, title: str, ylabel: str) -> Figure:
    """Distribution of each calendar month across years."""
    s = _naive_index(series)
    groups = [s[s.index.month == m].values for m in range(1, 13)]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.boxplot(groups, widths=0.55, patch_artist=True,
               boxprops={"facecolor": "#cce3fd", "edgecolor": SERIES[0]},
               medianprops={"color": SERIES[0], "linewidth": 2},
               whiskerprops={"color": TEXT_SECONDARY}, capprops={"color": TEXT_SECONDARY},
               flierprops={"markeredgecolor": SERIES[1]})
    ax.set_xticks(range(1, 13), MONTH_LABELS)
    ax.grid(axis="x", visible=False)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    return fig


def plot_transforms(panels: Dict[str, pd.Series], title: str) -> Figure:
    """Small multiples of transformed series (each with its own axis; one axis per panel)."""
    fig, axes = plt.subplots(len(panels), 1, figsize=(10, 2.3 * len(panels)), sharex=True)
    axes_list = np.atleast_1d(axes)
    for i, (name, s) in enumerate(panels.items()):
        ax = axes_list[i]
        s = _naive_index(s)
        ax.plot(s.index, s.values, color=SERIES[0], linewidth=1.5)
        ax.set_ylabel(name, fontsize=9)
    np.atleast_1d(axes)[0].set_title(title)
    fig.tight_layout()
    return fig


def plot_forecasts(
    actual: pd.Series,
    forecasts: Dict[str, pd.Series],
    title: str,
    ylabel: str,
    history: Optional[pd.Series] = None,
) -> Figure:
    """Test-period actuals vs one-step-ahead forecasts (at most 3 forecast series)."""
    fig, ax = plt.subplots(figsize=(10, 4))
    if history is not None:
        h = _naive_index(history)
        ax.plot(h.index, h.values, color="#b3b3b3", linewidth=2, label="Train (last months)")
    a = _naive_index(actual)
    ax.plot(a.index, a.values, color=TEXT_PRIMARY, linewidth=2, label="Actual (test)")
    if len(forecasts) > 3:
        raise ValueError("at most 3 forecast series (validated palette cap)")
    for i, (name, f) in enumerate(forecasts.items()):
        color = SERIES[i]
        f = _naive_index(f)
        ax.plot(f.index, f.values, color=color, linewidth=1.8, linestyle="--", marker="o", markersize=3, label=name)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left", fontsize=8)
    return fig
