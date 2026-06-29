"""Tests for cost-of-carry arbitrage calculations."""

from src.arbitrage import (
    Thresholds,
    annualized_mispricing_pct,
    classify_signal,
    fair_value_cost_of_carry,
    mispricing,
    recommended_trade,
)
from src.constants import ArbSignal


def test_fair_value_cost_of_carry():
    fair = fair_value_cost_of_carry(1000, 90, 0.03, 0.01)
    assert round(fair, 2) == 1004.93


def test_mispricing_positive_implies_sell_futures():
    fair = fair_value_cost_of_carry(785.42, 45, 0.025, 0.018)
    mp = mispricing(787.10, fair)
    assert mp > 0
    assert recommended_trade(mp) == "Sell futures / Buy spot"


def test_mispricing_negative_implies_buy_futures():
    fair = fair_value_cost_of_carry(58.25, 45, 0.025, 0.012)
    mp = mispricing(58.10, fair)
    assert mp < 0
    assert recommended_trade(mp) == "Buy futures / Sell spot"


def test_classify_signal_action():
    thresholds = Thresholds(watch=0.30, action=0.50)
    signal = classify_signal(1.2, transaction_cost_bps=15, thresholds=thresholds)
    assert signal == ArbSignal.ACTION


def test_annualized_mispricing():
    ann = annualized_mispricing_pct(2.0, 100.0, 45)
    assert round(ann, 2) == 16.22
