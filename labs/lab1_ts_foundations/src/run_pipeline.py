"""Lab 1 end-to-end run: Bronze ingest -> Silver -> EDA plots -> Gold features -> baseline metrics.

Usage (from the repository root):
    python -m labs.lab1_ts_foundations.src.run_pipeline \
        --config labs/lab1_ts_foundations/configs/config_airpassengers.yaml
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import matplotlib
import numpy as np
import pandas as pd
import yaml
from sklearn.linear_model import LinearRegression

from labs.lab1_ts_foundations.src import evaluation, features, ingestion, preprocessing
from labs.lab1_ts_foundations.src import visualization as viz

PROJECT_ROOT = Path(__file__).resolve().parents[3]
LOGGER = logging.getLogger("lab1")


def load_config(path: Path) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _linear_regression_fit_predict(target: str):
    """Linear regression on log(target) with lag/rolling/calendar features (log handles the
    multiplicative seasonality; predictions are mapped back with exp)."""

    def fit_predict(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        x_cols = [c for c in train.columns if c != target]
        model = LinearRegression()
        model.fit(train[x_cols], np.log(train[target]))
        return np.exp(model.predict(test[x_cols]))

    return fit_predict


def _seasonal_naive_fit_predict(series: pd.Series, m: int):
    """Seasonal naive on the original (unlogged) series: forecast for t is y[t-m]."""

    def fit_predict(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        return evaluation.seasonal_naive_one_step(series, test.index, m).to_numpy()

    return fit_predict


def _log_gold_features(df: pd.DataFrame, target: str) -> pd.DataFrame:
    """Model-side copy of Gold where every level feature is log-scaled (std/calendar untouched)."""
    out = df.copy()
    for col in out.columns:
        if col.startswith(f"{target}_lag_") or any(
            col.startswith(f"{target}_roll_{s}_") for s in ("mean", "min", "max")
        ):
            out[col] = np.log(out[col])
    std_cols = [c for c in out.columns if c.startswith(f"{target}_roll_std_")]
    out = out.drop(columns=std_cols)
    return out


def run(config_path: Path) -> Dict[str, Any]:
    cfg = load_config(config_path)
    ds, fe, ev = cfg["dataset"], cfg["features"], cfg["evaluation"]
    target, m = ds["target"], int(ds["seasonal_period"])

    exp_dir = PROJECT_ROOT / cfg["output"]["experiment_dir"]
    plots_dir, results_dir = exp_dir / "plots", exp_dir / "results"
    run_dir = exp_dir / "runs" / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{ds['name']}_baseline"
    for d in (plots_dir, results_dir, run_dir):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copy(config_path, run_dir / "config.yaml")
    file_handler = logging.FileHandler(run_dir / "run.log", encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), file_handler], force=True)

    # ---- Step 1: Data collection (Bronze) -------------------------------------------------
    bronze_path = PROJECT_ROOT / ds["bronze_file"]
    ingestion.download_dataset(ds["url"], bronze_path)
    raw = ingestion.load_bronze_csv(bronze_path)
    schema = ingestion.describe_schema(raw)
    schema["sha256"] = ingestion.compute_sha256(bronze_path)
    LOGGER.info("Bronze %s: %d rows, columns=%s", bronze_path.name, schema["n_rows"], schema["columns"])

    # ---- Step 2: Preprocessing (Silver) ---------------------------------------------------
    silver, ts_report = preprocessing.build_silver(
        raw, ds["time_col"], ds["value_col"], ds["freq"], target,
        time_format=ds["time_format"], tz=ds["timezone"],
        impute_method=cfg["preprocessing"]["impute_method"],
    )
    silver_path = PROJECT_ROOT / ds["silver_file"]
    silver_path.parent.mkdir(parents=True, exist_ok=True)
    preprocessing.write_layer_csv(silver, silver_path)
    LOGGER.info("Silver: %s", ts_report.to_dict())
    y = silver[target]

    log_y = preprocessing.log_transform(y)
    transforms = {
        "raw": y,
        "log": log_y,
        "diff(1) of log": preprocessing.difference(log_y, 1),
        "diff(12) of log": preprocessing.difference(log_y, m),
        "diff(1)+diff(12) of log": preprocessing.difference(preprocessing.difference(log_y, m), 1),
    }
    stationarity = {name: preprocessing.check_stationarity(s) for name, s in transforms.items()}

    # ---- Step 3: EDA plots ------------------------------------------------------------------
    unit = "Passengers (thousands)"
    figures = {
        "01_line_rolling_mean.png": viz.plot_line(y, "AirPassengers 1949–1960: monthly passengers", unit),
        "02_bar_yearly_total.png": viz.plot_bar_yearly(y, "Yearly total passengers", unit),
        "03_area_cumulative.png": viz.plot_area_cumulative(y, "Cumulative passengers since 1949", unit),
        "04_trend_yoy.png": viz.plot_yoy_comparison(y, "1960 vs 1959 by month", unit),
        "05_waterfall_yearly.png": viz.plot_waterfall_yearly(y, "Year-over-year change in yearly total", unit),
        "06_decomposition_multiplicative.png": viz.plot_decomposition(y, "multiplicative", m),
        "07_decomposition_additive.png": viz.plot_decomposition(y, "additive", m),
        "08_acf_pacf_raw.png": viz.plot_acf_pacf(y, 40, "raw series"),
        "09_acf_pacf_stationary.png": viz.plot_acf_pacf(transforms["diff(1)+diff(12) of log"], 40,
                                                         "diff(1)+diff(12) of log"),
        "10_heatmap_year_month.png": viz.plot_seasonal_heatmap(y, "Seasonality heatmap (year × month)", unit),
        "11_boxplot_month.png": viz.plot_monthly_boxplot(y, "Distribution by calendar month", unit),
        "12_transforms.png": viz.plot_transforms(transforms, "Variance stabilisation & differencing"),
    }
    for name, fig in figures.items():
        viz.save_figure(fig, plots_dir / name)
    LOGGER.info("Saved %d EDA plots to %s", len(figures), plots_dir)

    # ---- Step 4: Feature engineering (Gold) -------------------------------------------------
    gold = features.build_gold(silver, target, fe["lags"], fe["rolling_windows"], fe["holiday_months"])
    gold_path = PROJECT_ROOT / ds["gold_file"]
    gold_path.parent.mkdir(parents=True, exist_ok=True)
    preprocessing.write_layer_csv(gold, gold_path)
    LOGGER.info("Gold: %d rows x %d cols (%s -> %s)", *gold.shape, gold.index[0].date(), gold.index[-1].date())

    # ---- Steps 5-6: Baselines, chronological split, metrics, backtest ----------------------
    model_df = _log_gold_features(gold, target)
    train, test = evaluation.chronological_split(model_df, ev["test_size"])
    y_train_full = y[y.index <= train.index[-1]]  # MASE scale uses the whole training history
    lr = _linear_regression_fit_predict(target)
    forecasts = {
        "Naive (t-1)": evaluation.naive_one_step(y, test.index),
        "Seasonal naive (t-12)": evaluation.seasonal_naive_one_step(y, test.index, m),
        "Linear regression (log, lag features)": pd.Series(lr(train, test), index=test.index),
    }
    test_metrics = {
        name: evaluation.compute_all_metrics(test[target], f.to_numpy(), y_train_full, m)
        for name, f in forecasts.items()
    }
    metrics_table = pd.DataFrame(test_metrics).T.round(3)
    metrics_table.to_csv(results_dir / "test_metrics.csv")
    LOGGER.info("Test metrics (one-step-ahead, %d months):\n%s", len(test), metrics_table)

    viz.save_figure(
        viz.plot_forecasts(y[test.index], forecasts, "One-step-ahead forecasts on the 20% test window", unit,
                           history=y[y.index < test.index[0]].iloc[-24:]),
        plots_dir / "13_forecasts_test.png",
    )

    backtests = {
        "Seasonal naive (t-12)": evaluation.rolling_origin_backtest(
            model_df, target, _seasonal_naive_fit_predict(y, m), ev["backtest_folds"], ev["backtest_window"], m),
        "Linear regression (log, lag features)": evaluation.rolling_origin_backtest(
            model_df, target, lr, ev["backtest_folds"], ev["backtest_window"], m),
    }
    backtest_rows = [dict(model=name, **row) for name, rows in backtests.items() for row in rows]
    backtest_df = pd.DataFrame(backtest_rows)
    backtest_df.round(3).to_csv(results_dir / "backtest_metrics.csv", index=False)
    LOGGER.info("Backtest mean MAPE: %s", backtest_df.groupby("model")["MAPE"].mean().round(2).to_dict())

    summary = {
        "run_dir": str(run_dir.relative_to(PROJECT_ROOT)),
        "bronze_schema": schema,
        "timestamp_report": ts_report.to_dict(),
        "silver_quality": {
            "n_imputed": int(silver["is_imputed"].sum()),
            "n_outlier_iqr": int(silver["is_outlier_iqr"].sum()),
            "n_outlier_rolling_z": int(silver["is_outlier_rolling_z"].sum()),
            "describe": y.describe().round(2).to_dict(),
        },
        "stationarity": stationarity,
        "gold": {"n_rows": int(len(gold)), "columns": list(gold.columns),
                 "start": gold.index[0].isoformat(), "end": gold.index[-1].isoformat()},
        "split": {"train_rows": int(len(train)), "test_rows": int(len(test)),
                  "train_end": train.index[-1].isoformat(), "test_start": test.index[0].isoformat()},
        "test_metrics": test_metrics,
        "backtest": backtest_rows,
    }
    with open(results_dir / "airpassengers_baseline.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    shutil.copy(results_dir / "airpassengers_baseline.json", run_dir / "summary.json")
    LOGGER.info("Wrote %s", results_dir / "airpassengers_baseline.json")
    file_handler.close()
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path,
                        default=PROJECT_ROOT / "labs/lab1_ts_foundations/configs/config_airpassengers.yaml")
    args = parser.parse_args()
    matplotlib.use("Agg")  # headless CLI run: render straight to PNG (not at import, so notebooks keep inline)
    run(args.config)


if __name__ == "__main__":
    main()
