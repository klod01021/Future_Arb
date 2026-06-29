"""Cost-of-carry arbitrage calculations for TFEX futures."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from src.constants import ArbSignal, InstrumentType


@dataclass(frozen=True)
class Thresholds:
    watch: float
    action: float


def fair_value_cost_of_carry(
    spot: float,
    days_to_expiry: float,
    interest_rate: float,
    dividend_yield: float,
) -> float:
    """Fair futures price using simple cost-of-carry: F = S * (1 + (r - q) * t/365)."""
    if spot <= 0 or days_to_expiry <= 0:
        return float("nan")
    carry = (interest_rate - dividend_yield) * (days_to_expiry / 365.0)
    return spot * (1.0 + carry)


def basis(futures: float, spot: float) -> float:
    return futures - spot


def mispricing(futures: float, fair_value: float) -> float:
    return futures - fair_value


def mispricing_pct_of_spot(mispricing_value: float, spot: float) -> float:
    if spot <= 0:
        return float("nan")
    return (mispricing_value / spot) * 100.0


def annualized_mispricing_pct(
    mispricing_value: float,
    spot: float,
    days_to_expiry: float,
) -> float:
    if spot <= 0 or days_to_expiry <= 0:
        return float("nan")
    return mispricing_pct_of_spot(mispricing_value, spot) * (365.0 / days_to_expiry)


def annualized_basis_pct(basis_value: float, spot: float, days_to_expiry: float) -> float:
    return annualized_mispricing_pct(basis_value, spot, days_to_expiry)


def classify_signal(
    annualized_mispricing: float,
    transaction_cost_bps: float,
    thresholds: Thresholds,
) -> ArbSignal:
    """Classify arb opportunity after netting estimated transaction costs."""
    if pd.isna(annualized_mispricing):
        return ArbSignal.NONE

    net_edge_pct = abs(annualized_mispricing) - (transaction_cost_bps / 100.0)
    if net_edge_pct >= thresholds.action:
        return ArbSignal.ACTION
    if net_edge_pct >= thresholds.watch:
        return ArbSignal.WATCH
    return ArbSignal.NONE


def recommended_trade(mispricing_value: float) -> str:
    if pd.isna(mispricing_value) or abs(mispricing_value) < 1e-9:
        return "—"
    if mispricing_value > 0:
        return "Sell futures / Buy spot"
    return "Buy futures / Sell spot"


def enrich_row(
    row: pd.Series,
    instrument_type: InstrumentType,
    default_interest: float,
    default_dividend: float,
    transaction_cost_bps: float,
    thresholds: Thresholds,
) -> pd.Series:
    spot = float(row.get("spot", float("nan")))
    futures = float(row.get("futures", float("nan")))
    days = float(row.get("days_to_expiry", float("nan")))

    interest = row.get("interest_rate")
    dividend = row.get("dividend_yield")
    interest = default_interest if pd.isna(interest) else float(interest)
    dividend = default_dividend if pd.isna(dividend) else float(dividend)

    provided_fair = row.get("fair_value")
    if pd.notna(provided_fair) and float(provided_fair) > 0:
        fair = float(provided_fair)
    else:
        fair = fair_value_cost_of_carry(spot, days, interest, dividend)

    basis_value = basis(futures, spot)
    mispricing_value = mispricing(futures, fair)
    ann_mispricing = annualized_mispricing_pct(mispricing_value, spot, days)
    ann_basis = annualized_basis_pct(basis_value, spot, days)
    signal = classify_signal(ann_mispricing, transaction_cost_bps, thresholds)

    return pd.Series(
        {
            "instrument_type": instrument_type.value,
            "spot": spot,
            "futures": futures,
            "fair_value": fair,
            "basis": basis_value,
            "mispricing": mispricing_value,
            "mispricing_pct": mispricing_pct_of_spot(mispricing_value, spot),
            "annualized_mispricing_pct": ann_mispricing,
            "annualized_basis_pct": ann_basis,
            "interest_rate_used": interest,
            "dividend_yield_used": dividend,
            "signal": signal.value,
            "recommended_trade": recommended_trade(mispricing_value),
            "net_edge_pct": (
                abs(ann_mispricing) - (transaction_cost_bps / 100.0)
                if pd.notna(ann_mispricing)
                else float("nan")
            ),
        }
    )


def enrich_dataframe(
    df: pd.DataFrame,
    instrument_type: InstrumentType,
    default_interest: float,
    default_dividend: float,
    transaction_cost_bps: float,
    thresholds: Thresholds,
) -> pd.DataFrame:
    if df.empty:
        return df

    enriched = df.apply(
        lambda row: enrich_row(
            row,
            instrument_type,
            default_interest,
            default_dividend,
            transaction_cost_bps,
            thresholds,
        ),
        axis=1,
    )
    return pd.concat([df.reset_index(drop=True), enriched], axis=1)
