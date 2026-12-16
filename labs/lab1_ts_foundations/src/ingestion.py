"""Bronze-layer ingestion: download a raw time-series file once and read it verbatim.

Bronze is immutable: files are written only when absent (unless ``overwrite=True``)
and are never edited in place. Every transformation happens in ``preprocessing``.
"""
from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path
from typing import Any, Dict

import pandas as pd

AIR_PASSENGERS_URL = (
    "https://raw.githubusercontent.com/jbrownlee/Datasets/master/airline-passengers.csv"
)
AIR_PASSENGERS_FILENAME = "AirPassengers.csv"


def download_dataset(url: str, dest: Path, overwrite: bool = False, timeout: int = 30) -> Path:
    """Download ``url`` into ``dest`` unless the file already exists.

    Returns the destination path. Existing Bronze files are left untouched so the
    raw landing zone stays reproducible.
    """
    dest = Path(dest)
    if dest.exists() and not overwrite:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310 (fixed https URL)
        payload = response.read()
    dest.write_bytes(payload)
    return dest


def compute_sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file (Bronze provenance record)."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_bronze_csv(path: Path) -> pd.DataFrame:
    """Read a Bronze CSV exactly as stored (no parsing of dates, no dropped rows)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def describe_schema(df: pd.DataFrame) -> Dict[str, Any]:
    """Summarise the raw structure: shape, column names, dtypes, blank cells per column."""
    blanks = {col: int((df[col].astype(str).str.strip() == "").sum()) for col in df.columns}
    return {
        "n_rows": int(len(df)),
        "n_columns": int(df.shape[1]),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "blank_cells": blanks,
        "head": df.head(3).to_dict(orient="records"),
    }
