"""Load and normalize live Excel data for the arbitrage dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from src.constants import InstrumentType


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _normalize_columns(df: pd.DataFrame, column_map: dict[str, str]) -> pd.DataFrame:
    rename = {column_map[key]: key for key in column_map if column_map[key] in df.columns}
    normalized = df.rename(columns=rename)

    expected = [
        "symbol",
        "contract",
        "spot",
        "futures",
        "fair_value",
        "days_to_expiry",
        "interest_rate",
        "dividend_yield",
        "volume_spot",
        "volume_futures",
        "last_updated",
    ]
    for col in expected:
        if col not in normalized.columns:
            normalized[col] = pd.NA

    numeric_cols = [
        "spot",
        "futures",
        "fair_value",
        "days_to_expiry",
        "interest_rate",
        "dividend_yield",
        "volume_spot",
        "volume_futures",
    ]
    for col in numeric_cols:
        normalized[col] = pd.to_numeric(normalized[col], errors="coerce")

    if "last_updated" in normalized.columns:
        normalized["last_updated"] = pd.to_datetime(normalized["last_updated"], errors="coerce")

    return normalized


def read_sheet(
    excel_path: Path,
    sheet_name: str,
    column_map: dict[str, str],
) -> pd.DataFrame:
    if not excel_path.exists():
        return pd.DataFrame()

    raw = pd.read_excel(excel_path, sheet_name=sheet_name, engine="openpyxl")
    if raw.empty:
        return pd.DataFrame()

    return _normalize_columns(raw, column_map)


def load_market_data(config: dict[str, Any], project_root: Path) -> dict[str, pd.DataFrame]:
    excel_path = Path(config["excel_path"])
    if not excel_path.is_absolute():
        excel_path = project_root / excel_path

    column_map = config["columns"]
    sheets = config["sheets"]

    return {
        InstrumentType.INDEX.value: read_sheet(excel_path, sheets["index"], column_map),
        InstrumentType.SINGLE_STOCK.value: read_sheet(
            excel_path, sheets["single_stock"], column_map
        ),
    }


def file_metadata(excel_path: Path) -> dict[str, Any]:
    if not excel_path.exists():
        return {"exists": False, "path": str(excel_path)}

    stat = excel_path.stat()
    return {
        "exists": True,
        "path": str(excel_path),
        "size_bytes": stat.st_size,
        "modified_at": pd.Timestamp(stat.st_mtime, unit="s", tz="UTC").tz_convert(None),
    }
