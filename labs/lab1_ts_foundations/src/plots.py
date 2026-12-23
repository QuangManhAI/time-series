"""Toàn bộ hàm vẽ của Lab 1. File này chỉ vẽ; tính toán nằm ở các module khác.

Mỗi hàm trả về một ``Figure`` của matplotlib để notebook hiển thị hoặc lưu ra file.
Import module này sẽ áp dụng kiểu hình chung (``plt.rcParams``) cho cả phiên làm việc.
"""
from __future__ import annotations

from typing import Dict

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Màu phân loại (dùng theo thứ tự cố định), màu chữ và lưới, thang màu tuần tự nhạt → đậm.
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


def plot_line(series: pd.Series, title: str) -> Figure:
    """Bài 5.1: line chart toàn chuỗi, ghi chú điểm cao nhất."""
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(series.index, series, color=BLUE)
    peak = series.idxmax()
    ax.annotate(f"peak {series.max():.0f} ({peak:%m/%Y})", (peak, series.max()),
                xytext=(-120, -5), textcoords="offset points", color=TEXT, fontsize=9)
    ax.set_title(title)
    ax.set_ylabel("Passengers (thousands)")
    return fig


def plot_acf_pacf(series: pd.Series, lags: int = 40, title: str = "") -> Figure:
    """Bài 1.2 và 2.2: ACF (trái) và PACF (phải).

    Vùng tô là dải tin cậy 95%. Trên hình ACF, dải này rộng dần theo lag (công thức Bartlett):

        ±1.96 · √((1 + 2·Σ_{i<k} r_i²) / n)

    nên khác với ngưỡng cố định ±1.96/√n mà ``acf_pacf_table`` dùng để đếm lag. Trên hình PACF,
    dải là ±1.96/√n.
    """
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


def plot_decomposition(parts: pd.DataFrame, title: str, baseline: float = 1.0) -> Figure:
    """Bài 3.3: bốn thành phần Observed, Trend, Seasonal, Residual.

    ``baseline`` là mức "không lệch" của residual: 1 với dạng nhân, 0 với dạng cộng.
    """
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


def plot_missing_before_after(truth: pd.Series, with_nan: pd.Series,
                              filled: Dict[str, pd.Series], title: str) -> Figure:
    """Bài 4.5: chuỗi có khoảng trống, giá trị thật bị ẩn và giá trị mà từng cách điền vào (tối đa 2 cách)."""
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
    """Bài 4.5: trước và sau khi xử lý outlier.

    Trên: chuỗi, dải m_t ± k·s_t (trung bình và độ lệch chuẩn trượt) và các điểm bị từng phương
    pháp gắn cờ. Dưới: chuỗi đã xử lý so với chuỗi thật trước khi chèn lỗi.
    """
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


def plot_rolling(series: pd.Series, window: int = 12) -> Figure:
    """Bài 5.2: trung bình trượt và độ lệch chuẩn trượt của ``window`` tháng gần nhất.

        m_t = (1/w) · Σ_{i=0..w-1} y_{t-i}
        s_t = √( Σ_{i=0..w-1} (y_{t-i} - m_t)² / (w - 1) )

    Cửa sổ 12 triệt tiêu mùa vụ trong m_t, nên m_t cho thấy trend. Vẽ hai khung riêng vì hai
    đại lượng khác thang đo.
    """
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
    """Bài 5.3: mỗi năm một đường từ tháng 1 đến tháng 12, màu đậm dần theo năm."""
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
    """Bài 5.4: heatmap năm × tháng, ô càng đậm thì càng nhiều hành khách."""
    table = series.groupby([series.index.year, series.index.month]).first().unstack()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    im = ax.imshow(table.values, cmap=SEQUENTIAL, aspect="auto")
    ax.set_xticks(range(12), MONTHS)
    ax.set_yticks(range(len(table.index)), table.index)
    ax.grid(False)
    # Ô đậm hơn phân vị 60% dùng chữ trắng cho dễ đọc.
    cut = np.nanpercentile(table.values, 60)
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            v = table.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7,
                    color="#ffffff" if v > cut else TEXT)
    fig.colorbar(im, ax=ax).set_label("Passengers (thousands)", color=MUTED)
    ax.set_title("Seasonality heatmap (year × month)")
    return fig
