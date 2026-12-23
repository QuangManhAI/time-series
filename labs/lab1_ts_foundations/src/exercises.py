"""Cửa vào chung của Lab 1: gom các module để notebook chỉ cần một dòng import.

    from labs.lab1_ts_foundations.src import exercises as ex

| Module               | Bài tập  | Nội dung                                  |
| :------------------- | :------- | :---------------------------------------- |
| ``data``             | 1.1      | Tải dữ liệu                               |
| ``autocorrelation``  | 1, 2     | ACF, PACF, white noise, Ljung-Box         |
| ``decomposition``    | 3        | Phân rã STL và classical, độ mạnh         |
| ``data_quality``     | 4        | Giá trị thiếu, outlier                    |
| ``plots``            | 1 đến 5  | Toàn bộ hàm vẽ, màu sắc, kiểu hình        |
"""
from labs.lab1_ts_foundations.src.autocorrelation import (
    acf_pacf_table,
    generate_white_noise,
    ljung_box,
    share_inside_band,
)
from labs.lab1_ts_foundations.src.data import AIR_PASSENGERS_URL, load_air_passengers
from labs.lab1_ts_foundations.src.data_quality import (
    fill_missing,
    inject_missing,
    inject_outliers,
    outliers_iqr,
    outliers_on_residual,
    outliers_rolling,
    outliers_zscore,
)
from labs.lab1_ts_foundations.src.decomposition import decompose, seasonal_strength
from labs.lab1_ts_foundations.src.plots import (
    AQUA,
    BLUE,
    GRID,
    MONTHS,
    MUTED,
    ORANGE,
    SEQUENTIAL,
    TEXT,
    plot_acf_pacf,
    plot_decomposition,
    plot_heatmap,
    plot_line,
    plot_missing_before_after,
    plot_outliers,
    plot_rolling,
    plot_seasonal,
)

__all__ = [
    "AIR_PASSENGERS_URL", "AQUA", "BLUE", "GRID", "MONTHS", "MUTED", "ORANGE", "SEQUENTIAL", "TEXT",
    "acf_pacf_table", "decompose", "fill_missing", "generate_white_noise", "inject_missing",
    "inject_outliers", "ljung_box", "load_air_passengers", "outliers_iqr", "outliers_on_residual",
    "outliers_rolling", "outliers_zscore", "plot_acf_pacf", "plot_decomposition", "plot_heatmap",
    "plot_line", "plot_missing_before_after", "plot_outliers", "plot_rolling", "plot_seasonal",
    "seasonal_strength", "share_inside_band",
]
