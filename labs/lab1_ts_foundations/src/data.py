"""Bài 1.1: tải dữ liệu AirPassengers."""
from __future__ import annotations

import urllib.request
from pathlib import Path

import pandas as pd

AIR_PASSENGERS_URL = (
    "https://raw.githubusercontent.com/jbrownlee/Datasets/master/airline-passengers.csv"
)


def load_air_passengers(path: Path, url: str = AIR_PASSENGERS_URL) -> pd.Series:
    """Đọc AirPassengers thành Series số thực theo tháng; tự tải file một lần nếu chưa có.

    Index có tần suất ``MS`` (month start, ngày đầu tháng). Khai báo ``freq="MS"`` còn là một
    phép kiểm tra: pandas báo lỗi nếu dãy tháng bị thiếu, bị trùng hoặc sai thứ tự.
    Đơn vị: nghìn hành khách.
    """
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310 (fixed https URL)
            path.write_bytes(resp.read())
    df = pd.read_csv(path)
    index = pd.DatetimeIndex(pd.to_datetime(df["Month"], format="%Y-%m"), name="month", freq="MS")
    return pd.Series(df["Passengers"].astype(float).to_numpy(), index=index, name="passengers")
