"""Streamlit dashboard for Thai futures arbitrage monitoring."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.arbitrage import Thresholds, enrich_dataframe
from src.constants import ArbSignal, InstrumentType
from src.excel_loader import file_metadata, load_config, load_market_data

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"

SIGNAL_COLORS = {
    ArbSignal.ACTION.value: "#1b8f3a",
    ArbSignal.WATCH.value: "#c9a100",
    ArbSignal.NONE.value: "#6b7280",
}


def _style_signal(val: str) -> str:
    color = SIGNAL_COLORS.get(val, "#6b7280")
    label = val.upper() if isinstance(val, str) else "—"
    return f"background-color: {color}; color: white; font-weight: 600;"


def _format_table(df: pd.DataFrame) -> pd.DataFrame:
    display = df.copy()
    money_cols = ["spot", "futures", "fair_value", "basis", "mispricing"]
    pct_cols = [
        "mispricing_pct",
        "annualized_mispricing_pct",
        "annualized_basis_pct",
        "net_edge_pct",
    ]
    for col in money_cols:
        if col in display.columns:
            display[col] = display[col].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "—")
    for col in pct_cols:
        if col in display.columns:
            display[col] = display[col].map(lambda x: f"{x:,.2f}%" if pd.notna(x) else "—")
    return display


def _summary_cards(df: pd.DataFrame, label: str) -> None:
    action_count = int((df["signal"] == ArbSignal.ACTION.value).sum()) if not df.empty else 0
    watch_count = int((df["signal"] == ArbSignal.WATCH.value).sum()) if not df.empty else 0
    best_edge = df["net_edge_pct"].max() if not df.empty and df["net_edge_pct"].notna().any() else 0

    c1, c2, c3 = st.columns(3)
    c1.metric(f"{label} — Action signals", action_count)
    c2.metric(f"{label} — Watch signals", watch_count)
    c3.metric(f"{label} — Best net edge", f"{best_edge:,.2f}%" if pd.notna(best_edge) else "—")


def _render_section(
    title: str,
    df: pd.DataFrame,
    instrument_type: InstrumentType,
    config: dict,
) -> pd.DataFrame:
    st.subheader(title)

    defaults = config["defaults"]
    thresholds_cfg = config["thresholds"]
    prefix = "index" if instrument_type == InstrumentType.INDEX else "single_stock"
    thresholds = Thresholds(
        watch=thresholds_cfg[f"{prefix}_watch"],
        action=thresholds_cfg[f"{prefix}_action"],
    )

    if df.empty:
        st.info("No rows found in this sheet. Add live quotes to the Excel workbook.")
        return df

    enriched = enrich_dataframe(
        df,
        instrument_type,
        default_interest=defaults["interest_rate"],
        default_dividend=defaults["dividend_yield"],
        transaction_cost_bps=defaults["transaction_cost_bps"],
        thresholds=thresholds,
    )

    _summary_cards(enriched, title)

    show_only_opportunities = st.checkbox(
        f"Show only watch/action opportunities — {title}",
        value=False,
        key=f"filter_{instrument_type.value}",
    )
    view = enriched.copy()
    if show_only_opportunities:
        view = view[view["signal"].isin([ArbSignal.WATCH.value, ArbSignal.ACTION.value])]

    display_cols = [
        "symbol",
        "contract",
        "spot",
        "futures",
        "fair_value",
        "basis",
        "mispricing",
        "annualized_mispricing_pct",
        "annualized_basis_pct",
        "net_edge_pct",
        "signal",
        "recommended_trade",
        "days_to_expiry",
        "last_updated",
    ]
    display_cols = [c for c in display_cols if c in view.columns]
    formatted = _format_table(view[display_cols])
    if "signal" in display_cols:
        styled = formatted.style.map(_style_signal, subset=["signal"])
    else:
        styled = formatted
    st.dataframe(styled, use_container_width=True, hide_index=True)

    action_rows = enriched[enriched["signal"] == ArbSignal.ACTION.value]
    if not action_rows.empty:
        st.success(
            "Top actionable opportunities: "
            + ", ".join(
                f"{row.symbol} ({row.recommended_trade}, net edge {row.net_edge_pct:.2f}%)"
                for _, row in action_rows.sort_values("net_edge_pct", ascending=False).head(5).iterrows()
            )
        )

    return enriched


def main() -> None:
    st.set_page_config(
        page_title="Thailand Futures Arbitrage",
        page_icon="📊",
        layout="wide",
    )

    config = load_config(CONFIG_PATH)
    excel_path = Path(config["excel_path"])
    if not excel_path.is_absolute():
        excel_path = PROJECT_ROOT / excel_path

    st.title("Thailand Futures Arbitrage Dashboard")
    st.caption(
        "Monitors SET index and single-stock futures (TFEX) vs cash/spot using cost-of-carry fair value. "
        "Data is read live from your Excel workbook."
    )

    with st.sidebar:
        st.header("Settings")
        uploaded = st.file_uploader("Override Excel file", type=["xlsx", "xlsm"])
        refresh_seconds = st.number_input(
            "Auto-refresh (seconds)",
            min_value=5,
            max_value=300,
            value=int(config.get("refresh_seconds", 10)),
            step=5,
        )
        tx_cost = st.number_input(
            "Transaction cost (bps, round-trip)",
            min_value=0.0,
            max_value=200.0,
            value=float(config["defaults"]["transaction_cost_bps"]),
            step=1.0,
        )
        default_rate = st.number_input(
            "Default funding rate (annual)",
            value=float(config["defaults"]["interest_rate"]),
            format="%.4f",
            step=0.001,
        )
        default_div = st.number_input(
            "Default dividend yield (annual)",
            value=float(config["defaults"]["dividend_yield"]),
            format="%.4f",
            step=0.001,
        )

        if st.button("Refresh now"):
            st.rerun()

        meta = file_metadata(excel_path)
        st.divider()
        st.write("**Data source**")
        st.code(str(excel_path))
        if meta["exists"]:
            st.write(f"Last modified: {meta['modified_at']}")
            st.write(f"Size: {meta['size_bytes']:,} bytes")
        else:
            st.warning("Workbook not found. Use the template in `data/arb_data.xlsx` or upload a file.")

    if uploaded is not None:
        temp_path = PROJECT_ROOT / "data" / "_uploaded_arb_data.xlsx"
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_bytes(uploaded.getvalue())
        config = {**config, "excel_path": str(temp_path.relative_to(PROJECT_ROOT))}

    config = {
        **config,
        "defaults": {
            **config["defaults"],
            "transaction_cost_bps": tx_cost,
            "interest_rate": default_rate,
            "dividend_yield": default_div,
        },
    }

    market = load_market_data(config, PROJECT_ROOT)
    index_df = _render_section("Index Arbitrage (e.g. SET50)", market["index"], InstrumentType.INDEX, config)
    st.divider()
    stock_df = _render_section(
        "Single Stock Arbitrage",
        market["single_stock"],
        InstrumentType.SINGLE_STOCK,
        config,
    )

    combined = pd.concat([index_df, stock_df], ignore_index=True) if not index_df.empty or not stock_df.empty else pd.DataFrame()
    if not combined.empty:
        st.divider()
        st.subheader("Combined opportunity map")
        chart_df = combined.dropna(subset=["annualized_mispricing_pct"]).copy()
        if not chart_df.empty:
            chart_df["label"] = chart_df["symbol"].astype(str) + " (" + chart_df["instrument_type"] + ")"
            st.bar_chart(
                chart_df.set_index("label")["annualized_mispricing_pct"],
                height=360,
            )

    st.caption(
        f"Auto-refreshing every {refresh_seconds}s. "
        "Signals compare annualized mispricing against configured transaction costs."
    )
    st.markdown(
        f'<meta http-equiv="refresh" content="{int(refresh_seconds)}">',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
