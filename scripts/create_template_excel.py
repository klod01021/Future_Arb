"""Create the sample Excel workbook used by the arbitrage dashboard."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "data" / "arb_data.xlsx"

COLUMNS = [
    "Symbol",
    "Contract",
    "Spot",
    "Futures",
    "FairValue",
    "DaysToExpiry",
    "InterestRate",
    "DividendYield",
    "SpotVolume",
    "FuturesVolume",
    "LastUpdated",
]

now = datetime.now().replace(microsecond=0)

index_rows = [
    {
        "Symbol": "SET50",
        "Contract": "SET50H26",
        "Spot": 785.42,
        "Futures": 787.10,
        "FairValue": None,
        "DaysToExpiry": 45,
        "InterestRate": 0.025,
        "DividendYield": 0.018,
        "SpotVolume": 1_250_000_000,
        "FuturesVolume": 18_420,
        "LastUpdated": now,
    },
    {
        "Symbol": "SET100",
        "Contract": "SET100H26",
        "Spot": 1124.88,
        "Futures": 1126.50,
        "FairValue": None,
        "DaysToExpiry": 45,
        "InterestRate": 0.025,
        "DividendYield": 0.017,
        "SpotVolume": 890_000_000,
        "FuturesVolume": 4_120,
        "LastUpdated": now,
    },
    {
        "Symbol": "SET50",
        "Contract": "SET50M26",
        "Spot": 785.42,
        "Futures": 791.20,
        "FairValue": None,
        "DaysToExpiry": 75,
        "InterestRate": 0.025,
        "DividendYield": 0.018,
        "SpotVolume": 1_250_000_000,
        "FuturesVolume": 9_880,
        "LastUpdated": now,
    },
]

single_stock_rows = [
    {
        "Symbol": "PTT",
        "Contract": "PTTH26",
        "Spot": 34.50,
        "Futures": 34.75,
        "FairValue": None,
        "DaysToExpiry": 45,
        "InterestRate": 0.025,
        "DividendYield": 0.045,
        "SpotVolume": 42_500_000,
        "FuturesVolume": 1_240,
        "LastUpdated": now,
    },
    {
        "Symbol": "AOT",
        "Contract": "AOTH26",
        "Spot": 58.25,
        "Futures": 58.10,
        "FairValue": None,
        "DaysToExpiry": 45,
        "InterestRate": 0.025,
        "DividendYield": 0.012,
        "SpotVolume": 18_200_000,
        "FuturesVolume": 620,
        "LastUpdated": now,
    },
    {
        "Symbol": "CPALL",
        "Contract": "CPALLH26",
        "Spot": 61.75,
        "Futures": 62.10,
        "FairValue": None,
        "DaysToExpiry": 45,
        "InterestRate": 0.025,
        "DividendYield": 0.028,
        "SpotVolume": 25_800_000,
        "FuturesVolume": 980,
        "LastUpdated": now,
    },
    {
        "Symbol": "KBANK",
        "Contract": "KBANKH26",
        "Spot": 148.50,
        "Futures": 147.80,
        "FairValue": None,
        "DaysToExpiry": 45,
        "InterestRate": 0.025,
        "DividendYield": 0.035,
        "SpotVolume": 31_400_000,
        "FuturesVolume": 410,
        "LastUpdated": now,
    },
]


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUTPUT, engine="openpyxl") as writer:
        pd.DataFrame(index_rows, columns=COLUMNS).to_excel(writer, sheet_name="Index", index=False)
        pd.DataFrame(single_stock_rows, columns=COLUMNS).to_excel(
            writer, sheet_name="SingleStock", index=False
        )
    print(f"Wrote template workbook to {OUTPUT}")


if __name__ == "__main__":
    main()
