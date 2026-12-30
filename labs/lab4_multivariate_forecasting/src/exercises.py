"""Helpers for "Practice 4 – Multivariate Time Series Forecasting (Electricity Load + Weather)".

Data: UCI ElectricityLoadDiagrams20112014 (370 Portuguese clients, 15-min kW) summed to an
hourly total ``load`` (kWh), joined with Open-Meteo hourly weather for Lisbon
(``temp``, ``humidity``, ``wind``). The UCI file holds no weather, so it is added here.

Convention used everywhere: a sample with target index t uses the window of rows
t-24 .. t-1 (L = 24 hours) and predicts load_t (the assignment's X_{t-24:t} => load_{t+1},
shifted by one). Windows are cut with one extra row (t-25) so the XGBoost "load trend"
feature load_{t-1} - load_{t-25} is available; the LSTM uses only the last 24 rows.

Also: VAR / XGBoost / LSTM training, walk-forward evaluation (one-step and recursive
24-hour), permutation importance and the METR-LA traffic helpers (advanced exercise).
Plot functions return a matplotlib ``Figure``.
"""
from __future__ import annotations

import io
import json
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from matplotlib.figure import Figure
from torch import nn
from xgboost import XGBRegressor

UCI_URL = "https://archive.ics.uci.edu/static/public/321/electricityloaddiagrams20112014.zip"
WEATHER_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude=38.72&longitude=-9.14"
               "&start_date=2011-12-31&end_date=2015-01-01"
               "&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m&timezone=GMT")
# Public copy of metr-la.h5 from the DCRNN release (Li et al., ICLR 2018).
METR_LA_URL = "https://raw.githubusercontent.com/deepkashiwa20/MegaCRN/main/METRLA/metr-la.h5"
LOCAL_TZ = "Europe/Lisbon"
VARS = ["load", "temp", "humidity", "wind"]
L = 24  # lag window (hours)

# Validated categorical palette (fixed order) + text/grid inks.
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#8a5cd1"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.axisbelow": True, "grid.color": GRID, "axes.edgecolor": GRID,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "legend.frameon": False, "lines.linewidth": 1.5,
})


def _download(url: str, path: Path) -> Path:
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=600) as resp:  # noqa: S310 (fixed https URL)
            path.write_bytes(resp.read())
    return path


# ------------------------------------------------------------------- 2. Dataset
def load_uci_hourly(zip_path: Path, cache_csv: Path, start: str = "2012-01-01",
                    end: str = "2014-12-31 23:00") -> pd.Series:
    """Hourly total load (kWh) of all 370 clients, cached as CSV in Bronze.

    UCI stamps each 15-min kW value at the END of its interval, so the four values
    (h:15, h:30, h:45, h+1:00) form hour h. kWh in the hour = sum(kW) / 4.
    2011 is skipped: about half of the clients only start reporting in 2012.
    """
    cache_csv = Path(cache_csv)
    if not cache_csv.exists():
        _download(UCI_URL, Path(zip_path))
        with zipfile.ZipFile(zip_path) as zf, zf.open("LD2011_2014.txt") as fh:
            raw = pd.read_csv(io.TextIOWrapper(fh), sep=";", decimal=",", index_col=0,
                              parse_dates=True)
        total = raw.sum(axis=1)
        hourly = total.resample("h", closed="right", label="left").sum() / 4
        hourly.loc[start:end].rename("load").rename_axis("datetime").to_frame().to_csv(cache_csv)
    s = pd.read_csv(cache_csv, index_col=0, parse_dates=True)["load"]
    return s.asfreq("h")


def load_weather(path: Path) -> pd.DataFrame:
    """Open-Meteo hourly weather for Lisbon (UTC), cached as CSV in Bronze."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(WEATHER_URL, timeout=120) as resp:  # noqa: S310
            hourly = json.load(resp)["hourly"]
        pd.DataFrame(hourly).rename(columns={
            "time": "time_utc", "temperature_2m": "temperature",
            "relative_humidity_2m": "humidity", "wind_speed_10m": "wind_speed",
        }).to_csv(path, index=False)
    w = pd.read_csv(path, parse_dates=["time_utc"]).set_index("time_utc")
    return w.rename(columns={"temperature": "temp", "wind_speed": "wind"})


def dst_hours(index: pd.DatetimeIndex, tz: str = LOCAL_TZ) -> pd.DatetimeIndex:
    """Local clock hours at the DST switches (the 23-hour and 25-hour days).

    In the UCI file the spring hour 01:00-02:00 is all zeros and the autumn one holds two
    hours of consumption, so both are technical errors, not real load.
    """
    days = pd.date_range(index.min().normalize(), index.max().normalize() + pd.Timedelta(days=1),
                         freq="D", tz=tz)
    length = days[1:] - days[:-1]            # 23 h / 24 h / 25 h (absolute time)
    switch = days[:-1][length != pd.Timedelta(hours=24)].tz_localize(None)
    hours = switch + pd.Timedelta(hours=1)   # the 01:00-02:00 local hour
    return hours[hours.isin(index)]


def build_dataset(load: pd.Series, weather_utc: pd.DataFrame,
                  tz: str = LOCAL_TZ) -> Tuple[pd.DataFrame, Dict[str, object]]:
    """Join load (local clock time) with weather (UTC -> local) into ``VARS`` columns.

    Missing values are filled by time interpolation; the DST hours of the load are set
    to NaN first. Returns the frame and a data-quality report.
    """
    w = weather_utc.copy()
    w.index = w.index.tz_localize("UTC").tz_convert(tz).tz_localize(None)
    dup = int(w.index.duplicated().sum())
    w = w[~w.index.duplicated(keep="first")]
    w = w.reindex(load.index)
    bad = dst_hours(load.index, tz)
    load = load.copy()
    report: Dict[str, object] = {
        "hours": int(len(load)),
        "load_nan": int(load.isna().sum()),
        "weather_nan_after_align": {c: int(w[c].isna().sum()) for c in w.columns},
        "weather_duplicated_local_hours": dup,
        "dst_hours": [str(t) for t in bad],
        "dst_hour_load": [round(float(load.loc[t]), 0) for t in bad],
    }
    load.loc[bad] = np.nan
    df = pd.concat([load.rename("load"), w[["temp", "humidity", "wind"]]], axis=1)
    df = df.interpolate(method="time", limit_direction="both")
    df.index.name = "datetime"
    return df[VARS], report


# ------------------------------------------------------------ 3. Data understanding
def same_hour_outliers(s: pd.Series, weeks: int = 5, threshold: float = 0.25) -> pd.Series:
    """Relative deviation from the median of the same weekday+hour over ``weeks`` centred weeks.

    Returns only the points with |deviation| > ``threshold`` (e.g. 0.25 = 25%). Comparing with the
    same hour of nearby weeks removes the daily/weekly cycle and the slow trend.
    """
    key = s.index.dayofweek * 24 + s.index.hour
    med = s.groupby(key).transform(lambda x: x.rolling(weeks, center=True, min_periods=3).median())
    dev = s / med - 1
    return dev[dev.abs() > threshold]


def hour_week_residual(df: pd.DataFrame) -> pd.DataFrame:
    """Each column minus its mean for the same (weekday, hour): removes the daily/weekly cycle."""
    key = [df.index.dayofweek, df.index.hour]
    return df - df.groupby(key).transform("mean")


# ------------------------------------------------------------------ 4. Preprocessing
def split_bounds(n: int, train: float = 0.70, val: float = 0.15) -> Tuple[int, int]:
    """Row positions (end of train, end of val) for a chronological 70/15/15 split."""
    return int(round(n * train)), int(round(n * (train + val)))


class Scaler:
    """Per-column StandardScaler fitted on train rows only (thin wrapper keeping names)."""

    def __init__(self, train: pd.DataFrame):
        self.mean = train.mean()
        self.std = train.std(ddof=0)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return (df - self.mean) / self.std

    def inverse_load(self, z: np.ndarray) -> np.ndarray:
        return np.asarray(z) * self.std["load"] + self.mean["load"]


# ---------------------------------------------------------- 5. Windows & features
def make_windows(arr: np.ndarray, targets: Sequence[int], width: int = L + 1) -> np.ndarray:
    """Stack windows ``arr[t-width : t]`` (rows t-width .. t-1) for each target row t."""
    targets = np.asarray(targets)
    idx = targets[:, None] - width + np.arange(width)[None, :]
    return arr[idx]


def xgb_feature_names(n_vars: int = 4) -> List[str]:
    names = [f"{v}_lag{k}" for v in VARS[:n_vars] for k in range(1, L + 1)]
    return names + ["load_rollmean_6", "load_rollstd_24", "load_trend_24"]


def xgb_features(win: np.ndarray, use_weather: bool = True) -> np.ndarray:
    """Flatten a (N, 25, 4) window into lag features + the 3 rolling load features.

    lag k = row t-k. Rolling mean 6h / std 24h use load_{t-6..t-1} / load_{t-24..t-1};
    trend = load_{t-1} - load_{t-25} (the assignment's load_t - load_{t-24}, one step back).
    """
    last = win[:, 1:, :]                       # rows t-24 .. t-1
    lags = last[:, ::-1, :]                    # lag1 first
    n_vars = win.shape[2] if use_weather else 1
    flat = [lags[:, :, j] for j in range(n_vars)]
    load = last[:, :, 0]
    roll_mean = load[:, -6:].mean(axis=1)
    roll_std = load.std(axis=1, ddof=1)
    trend = win[:, -1, 0] - win[:, 0, 0]
    return np.column_stack(flat + [roll_mean, roll_std, trend])


def evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """RMSE, MAE and MAPE (%)."""
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    err = y_true - y_pred
    return {"RMSE": float(np.sqrt(np.mean(err ** 2))), "MAE": float(np.mean(np.abs(err))),
            "MAPE": float(np.mean(np.abs(err) / np.abs(y_true)) * 100)}


# ------------------------------------------------------------------------ 6. VAR
def var_one_step(coefs: np.ndarray, intercept: np.ndarray, arr: np.ndarray,
                 targets: Sequence[int]) -> np.ndarray:
    """One-step VAR prediction X_t = c + sum_i A_i X_{t-i}, using observed lags (walk-forward)."""
    targets = np.asarray(targets)
    pred = np.tile(intercept, (len(targets), 1)).astype(float)
    for i, a in enumerate(coefs, start=1):
        pred += arr[targets - i] @ a.T
    return pred


def var_recursive(coefs: np.ndarray, intercept: np.ndarray, arr: np.ndarray,
                  origins: Sequence[int], horizon: int) -> np.ndarray:
    """Recursive VAR forecast of the whole vector from each origin: (n_origins, horizon, k)."""
    p, k = coefs.shape[0], coefs.shape[1]
    origins = np.asarray(origins)
    buf = np.concatenate([make_windows(arr, origins, p), np.zeros((len(origins), horizon, k))], axis=1)
    for h in range(horizon):
        pos = p + h
        step = np.tile(intercept, (len(origins), 1)).astype(float)
        for i, a in enumerate(coefs, start=1):
            step += buf[:, pos - i, :] @ a.T
        buf[:, pos, :] = step
    return buf[:, p:, :]


# -------------------------------------------------------------------- 7. XGBoost
def tune_xgb(X_tr: np.ndarray, y_tr: np.ndarray, X_va: np.ndarray, y_va: np.ndarray,
             depths: Sequence[int] = (3, 5, 7, 9), max_trees: int = 3000,
             learning_rate: float = 0.05, patience: int = 50,
             seed: int = 42) -> Tuple[XGBRegressor, pd.DataFrame]:
    """Grid over ``max_depth``; ``n_estimators`` chosen by early stopping on validation RMSE."""
    rows, best = [], None
    for d in depths:
        m = XGBRegressor(n_estimators=max_trees, learning_rate=learning_rate, max_depth=d,
                         subsample=0.8, colsample_bytree=0.8, tree_method="hist",
                         early_stopping_rounds=patience, eval_metric="rmse",
                         random_state=seed, n_jobs=-1)
        t0 = time.perf_counter()
        m.fit(X_tr, y_tr, eval_set=[(X_va, y_va)], verbose=False)
        rows.append({"max_depth": d, "n_estimators": m.best_iteration + 1,
                     "val_rmse_scaled": m.best_score, "fit_s": time.perf_counter() - t0})
        if best is None or m.best_score < best.best_score:
            best = m
    return best, pd.DataFrame(rows)


# ----------------------------------------------------------------------- 8. LSTM
class LSTMNet(nn.Module):
    """LSTM(64) -> LSTM(32) -> Dense(n_out), as in the assignment."""

    def __init__(self, n_features: int = 4, n_out: int = 1, h1: int = 64, h2: int = 32,
                 seed: int = 42):
        super().__init__()
        torch.manual_seed(seed)  # reproducible initial weights
        self.lstm1 = nn.LSTM(n_features, h1, batch_first=True)
        self.lstm2 = nn.LSTM(h1, h2, batch_first=True)
        self.head = nn.Linear(h2, n_out)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm1(x)
        out, _ = self.lstm2(out)
        return self.head(out[:, -1, :])


def masked_mse(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """MSE ignoring NaN targets (NaN = missing value; none in the electricity data)."""
    mask = ~torch.isnan(target)
    return ((pred - torch.nan_to_num(target)) ** 2 * mask).sum() / mask.sum().clamp(min=1)


def masked_mae(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """MAE ignoring NaN targets (METR-LA: 0 mph = missing reading, as in DCRNN)."""
    mask = ~torch.isnan(target)
    return ((pred - torch.nan_to_num(target)).abs() * mask).sum() / mask.sum().clamp(min=1)


def train_net(model: nn.Module, X_tr: np.ndarray, y_tr: np.ndarray, X_va: np.ndarray,
              y_va: np.ndarray, epochs: int = 60, batch: int = 128, lr: float = 1e-3,
              patience: int = 8, seed: int = 42,
              loss_fn: Callable[[torch.Tensor, torch.Tensor], torch.Tensor] = masked_mse,
              ) -> Tuple[nn.Module, pd.DataFrame]:
    """Adam + MSE training with early stopping on validation loss (best weights restored).

    Returns the model and a per-epoch history (train/val loss, seconds).
    """
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed)
    Xt, yt = torch.tensor(X_tr, dtype=torch.float32), torch.tensor(y_tr, dtype=torch.float32)
    Xv, yv = torch.tensor(X_va, dtype=torch.float32), torch.tensor(y_va, dtype=torch.float32)
    if yt.ndim == 1:
        yt, yv = yt[:, None], yv[:, None]
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    hist, best, best_state, wait = [], np.inf, None, 0
    for ep in range(1, epochs + 1):
        t0 = time.perf_counter()
        model.train()
        perm = torch.randperm(len(Xt), generator=gen)
        tot, n = 0.0, 0
        for s in range(0, len(Xt), batch):
            b = perm[s:s + batch]
            opt.zero_grad()
            loss = loss_fn(model(Xt[b]), yt[b])
            loss.backward()
            opt.step()
            tot += loss.item() * len(b)
            n += len(b)
        val = float(_predict_tensor(model, Xv, loss_fn, yv))
        hist.append({"epoch": ep, "train_loss": tot / n, "val_loss": val,
                     "seconds": time.perf_counter() - t0})
        if val < best - 1e-6:
            best, wait = val, 0
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            wait += 1
            if wait >= patience:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    return model, pd.DataFrame(hist).set_index("epoch")


@torch.no_grad()
def _predict_tensor(model: nn.Module, X: torch.Tensor, loss_fn=None, y=None, batch: int = 4096):
    model.eval()
    out = torch.cat([model(X[s:s + batch]) for s in range(0, len(X), batch)])
    return out if loss_fn is None else loss_fn(out, y)


def predict_net(model: nn.Module, X: np.ndarray) -> np.ndarray:
    out = _predict_tensor(model, torch.tensor(X, dtype=torch.float32)).numpy()
    return out[:, 0] if out.shape[1] == 1 else out


# ------------------------------------------------------- 9. Walk-forward backtest
def recursive_forecast(predict: Callable[[np.ndarray], np.ndarray], arr: np.ndarray,
                       origins: Sequence[int], horizon: int, width: int = L + 1) -> np.ndarray:
    """predict t -> write it into the load column -> predict t+1 -> ... (n_origins, horizon).

    ``predict`` maps windows (N, width, k) to scaled load. Weather columns keep their observed
    values (as if a perfect weather forecast were available); only load is fed back.
    """
    origins = np.asarray(origins)
    buf = make_windows(arr, origins + horizon, width + horizon).copy()
    out = np.zeros((len(origins), horizon))
    for h in range(horizon):
        pred = predict(buf[:, h:h + width, :])
        buf[:, h + width, 0] = pred
        out[:, h] = pred
    return out


def daily_origins(index: pd.DatetimeIndex, start: int, stop: int, horizon: int,
                  hour: int = 0) -> np.ndarray:
    """Row positions in [start, stop - horizon] whose timestamp is ``hour``:00 (one per day)."""
    pos = np.arange(start, stop - horizon + 1)
    return pos[index[pos].hour == hour]


def permutation_importance(predict: Callable[[np.ndarray], np.ndarray], win: np.ndarray,
                           y: np.ndarray, var_names: Sequence[str] = VARS,
                           repeats: int = 3, seed: int = 42) -> pd.Series:
    """Increase in MAE (scaled units) when one variable's whole window is shuffled across samples."""
    rng = np.random.default_rng(seed)
    base = np.mean(np.abs(y - predict(win)))
    res = {}
    for j, name in enumerate(var_names):
        inc = []
        for _ in range(repeats):
            w = win.copy()
            w[:, :, j] = w[rng.permutation(len(w)), :, j]
            inc.append(np.mean(np.abs(y - predict(w))) - base)
        res[name] = float(np.mean(inc))
    return pd.Series(res).sort_values(ascending=False)


def acf(x: np.ndarray, lags: Sequence[int]) -> pd.Series:
    x = np.asarray(x, float) - np.mean(x)
    den = np.sum(x * x)
    return pd.Series({k: float(np.sum(x[k:] * x[:-k]) / den) for k in lags})


# ------------------------------------------------------- 12. METR-LA (advanced)
def load_metr_la(path: Path) -> pd.DataFrame:
    """METR-LA speeds (mph), 207 sensors x 5-min, read with h5py (pandas 'fixed' HDF layout)."""
    import h5py

    path = _download(METR_LA_URL, Path(path))
    with h5py.File(path, "r") as f:
        g = f["df"]
        values = g["block0_values"][:]
        index = pd.to_datetime(g["axis1"][:])
        cols = [c.decode() for c in g["axis0"][:]]
    return pd.DataFrame(values, index=index, columns=cols)


def metr_la_arrays(sp: pd.DataFrame, train: float = 0.7, val: float = 0.1, n_in: int = 12,
                   horizons: Sequence[int] = (3, 6, 12)) -> Dict[str, object]:
    """Inputs/targets for [X_{t-11}, ..., X_t] => X_{t+3}, X_{t+6}, X_{t+12} (70/10/20 split, DCRNN).

    Inputs: 0 (missing) is forward-filled, then standardised with the train mean/std.
    Targets: raw speeds with 0 -> NaN, so they are left out of the loss and the metrics.
    ``rows[part]`` holds the row index t of the last input step of each sample.
    """
    n = len(sp)
    b1, b2 = int(round(n * train)), int(round(n * (train + val)))
    filled = sp.replace(0, np.nan).ffill().bfill().to_numpy(np.float32)
    target = sp.where(sp > 0).to_numpy(np.float32)
    mu, sd = float(filled[:b1].mean()), float(filled[:b1].std())
    z = (filled - mu) / sd
    hmax = max(horizons)

    def rows(a: int, b: int) -> np.ndarray:
        return np.arange(a + n_in - 1, b - hmax)

    parts = {"train": rows(0, b1), "val": rows(b1, b2), "test": rows(b2, n)}
    out: Dict[str, object] = {"bounds": (b1, b2), "mu": mu, "sd": sd, "rows": parts,
                              "filled": filled, "horizons": tuple(horizons)}
    for name, r in parts.items():
        out[f"X_{name}"] = make_windows(z, r + 1, n_in)
        out[f"Y_{name}"] = np.stack([target[r + h] for h in horizons], axis=1)  # (N, H, sensors)
    return out


def masked_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """DCRNN-style metrics: points where the true speed is 0 (missing) are ignored."""
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    m = y_true > 0
    err = (y_true - y_pred)[m]
    return {"MAE": float(np.mean(np.abs(err))), "RMSE": float(np.sqrt(np.mean(err ** 2))),
            "MAPE": float(np.mean(np.abs(err) / y_true[m]) * 100)}


# ---------------------------------------------------------------------- plotting
def _legend_top(ax) -> None:
    """Legend in one row under the x-axis label, so it never covers the title or the data."""
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=4, fontsize=9)


def plot_lines(series: Dict[str, pd.Series], title: str, ylabel: str,
               colors: Optional[Sequence[str]] = None, figsize=(12, 3.6)) -> Figure:
    """One line per entry (at most 4), shared y-axis."""
    colors = colors or [BLUE, ORANGE, AQUA, VIOLET]
    fig, ax = plt.subplots(figsize=figsize)
    for (name, s), c in zip(series.items(), colors):  # noqa: B905
        ax.plot(s.index, s.values, color=c, lw=1.2 if len(series) > 1 else 0.8, label=name)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    if len(series) > 1:
        _legend_top(ax)
    fig.tight_layout()
    return fig


def plot_profiles(df: pd.DataFrame, col: str = "load", unit: str = "MWh") -> Figure:
    """Mean load by hour of day (one line per weekday type) and by weekday."""
    s = df[col] / 1000
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
    wk = s[s.index.dayofweek < 5].groupby(s[s.index.dayofweek < 5].index.hour).mean()
    sat = s[s.index.dayofweek == 5].groupby(s[s.index.dayofweek == 5].index.hour).mean()
    sun = s[s.index.dayofweek == 6].groupby(s[s.index.dayofweek == 6].index.hour).mean()
    for prof, name, c in [(wk, "Thứ 2–6", BLUE), (sat, "Thứ 7", ORANGE), (sun, "Chủ nhật", AQUA)]:
        axes[0].plot(prof.index, prof.values, marker="o", ms=3, color=c, label=name)
    axes[0].set_title("Chu kỳ ngày: load trung bình theo giờ")
    axes[0].set_xlabel("Giờ trong ngày")
    axes[0].set_ylabel(unit)
    axes[0].set_xticks(range(0, 24, 3))
    _legend_top(axes[0])
    day = s.groupby(s.index.dayofweek).mean()
    axes[1].bar(["T2", "T3", "T4", "T5", "T6", "T7", "CN"], day.values, color=BLUE, width=0.6)
    axes[1].set_ylim(day.min() * 0.9, day.max() * 1.03)
    axes[1].set_title("Chu kỳ tuần: load trung bình theo thứ")
    axes[1].set_ylabel(unit)
    fig.tight_layout()
    return fig


def plot_load_vs_temp(df: pd.DataFrame) -> Figure:
    """Daily mean load vs daily mean temperature (weekdays / weekends) + binned hourly means."""
    d = df.resample("D").mean()
    wkend = d.index.dayofweek >= 5
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].scatter(d.loc[~wkend, "temp"], d.loc[~wkend, "load"] / 1000, s=10, color=BLUE,
                    alpha=0.6, label="Ngày thường")
    axes[0].scatter(d.loc[wkend, "temp"], d.loc[wkend, "load"] / 1000, s=10, color=ORANGE,
                    alpha=0.6, label="Cuối tuần")
    axes[0].set_title("Trung bình ngày: load vs nhiệt độ")
    axes[0].set_xlabel("Nhiệt độ trung bình ngày (°C)")
    axes[0].set_ylabel("MWh / giờ")
    _legend_top(axes[0])
    bins = pd.cut(df["temp"], np.arange(np.floor(df["temp"].min()), df["temp"].max() + 2, 2))
    g = df.groupby(bins, observed=True)["load"].agg(["mean", "size"])
    g = g[g["size"] >= 50]
    mids = [iv.mid for iv in g.index]
    axes[1].plot(mids, g["mean"] / 1000, marker="o", color=BLUE)
    axes[1].set_title("Theo giờ: load trung bình theo khoảng nhiệt độ 2 °C")
    axes[1].set_xlabel("Nhiệt độ (°C)")
    axes[1].set_ylabel("MWh / giờ")
    fig.tight_layout()
    return fig


def plot_corr(corrs: Dict[str, pd.DataFrame]) -> Figure:
    """Side-by-side correlation heatmaps (diverging, centred at 0)."""
    fig, axes = plt.subplots(1, len(corrs), figsize=(5.4 * len(corrs), 4.4))
    axes = np.atleast_1d(axes)
    for ax, (title, c) in zip(axes, corrs.items()):  # noqa: B905
        im = ax.imshow(c.values, cmap="RdBu_r", vmin=-1, vmax=1)
        ax.set_xticks(range(len(c)))
        ax.set_xticklabels(c.columns)
        ax.set_yticks(range(len(c)))
        ax.set_yticklabels(c.index)
        ax.grid(False)
        for i in range(len(c)):
            for j in range(len(c)):
                v = c.values[i, j]
                ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=10,
                        color="white" if abs(v) > 0.6 else TEXT)
        ax.set_title(title)
    fig.colorbar(im, ax=axes.tolist(), shrink=0.8)
    return fig


def plot_split(df: pd.DataFrame, b1: int, b2: int) -> Figure:
    s = df["load"] / 1000
    fig, ax = plt.subplots(figsize=(12, 3.4))
    for part, name, c in [(s.iloc[:b1], "Train 70%", BLUE), (s.iloc[b1:b2], "Validation 15%", ORANGE),
                          (s.iloc[b2:], "Test 15%", AQUA)]:
        ax.plot(part.index, part.values, color=c, lw=0.6, label=f"{name}: {part.index[0]:%d/%m/%Y} → {part.index[-1]:%d/%m/%Y}")
    ax.set_title("Chia dữ liệu theo thời gian (không shuffle)")
    ax.set_ylabel("MWh")
    _legend_top(ax)
    fig.tight_layout()
    return fig


def plot_bars(values: pd.Series, title: str, xlabel: str, fmt: str = "{:.1f}",
              color: str = BLUE) -> Figure:
    """Horizontal bars, largest on top, value label at each bar end."""
    v = values.sort_values()
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(v) + 1.2))
    ax.barh(v.index, v.values, color=color, height=0.6)
    for y, x in enumerate(v.values):
        ax.text(x, y, " " + fmt.format(x), va="center", fontsize=9, color=TEXT)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.grid(axis="y", visible=False)
    ax.margins(x=0.15)
    fig.tight_layout()
    return fig


def plot_history(hist: pd.DataFrame, title: str, log: bool = True,
                 ylabel: str = "MSE (thang chuẩn hóa, trục log)") -> Figure:
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(hist.index, hist["train_loss"], marker="o", ms=3, color=BLUE, label="Train loss")
    ax.plot(hist.index, hist["val_loss"], marker="o", ms=3, color=ORANGE, label="Validation loss")
    best = hist["val_loss"].idxmin()
    ax.axvline(best, color=MUTED, ls="--", lw=1)
    ax.text(best, ax.get_ylim()[1], f" epoch tốt nhất = {best}", va="top", fontsize=9, color=MUTED)
    if log:
        ax.set_yscale("log")
    ax.set_title(title)
    ax.set_xlabel("Epoch")
    ax.set_ylabel(ylabel)
    _legend_top(ax)
    fig.tight_layout()
    return fig


def plot_metric_lines(values: pd.DataFrame, title: str, xlabel: str, ylabel: str) -> Figure:
    """One line per column (<= 4), x = index."""
    colors = [BLUE, ORANGE, AQUA, VIOLET]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    for c, col in zip(colors, values.columns):  # noqa: B905
        ax.plot(values.index, values[col], marker="o", ms=4, color=c, label=col)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    _legend_top(ax)
    fig.tight_layout()
    return fig
