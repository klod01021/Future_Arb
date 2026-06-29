# Future_Arb

Live dashboard for spotting **index** and **single-stock** futures arbitrage opportunities on the Thailand market (SET cash vs TFEX futures).

The dashboard reads a live-updated Excel workbook, computes cost-of-carry fair values, and flags mispricings that may exceed your transaction-cost threshold.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/create_template_excel.py
streamlit run dashboard/app.py
```

Open the URL Streamlit prints (usually `http://localhost:8501`).

## Excel workbook format

Point the dashboard at your workbook via `config.yaml` (`excel_path`) or upload a file in the sidebar.

The workbook should contain two sheets:

| Sheet | Purpose |
|-------|---------|
| `Index` | SET50, SET100, or other index futures |
| `SingleStock` | Single-stock futures (SSF) |

### Required columns

| Column | Description |
|--------|-------------|
| `Symbol` | Underlying symbol (e.g. `SET50`, `PTT`) |
| `Contract` | Futures contract code (e.g. `SET50H26`) |
| `Spot` | Cash / index level |
| `Futures` | Futures last or bid/ask mid |
| `DaysToExpiry` | Calendar days to expiry |
| `LastUpdated` | Timestamp of the quote row |

### Optional columns

| Column | Description |
|--------|-------------|
| `FairValue` | Pre-computed fair value; if blank, the dashboard calculates it |
| `InterestRate` | Annual funding rate for that row (decimal, e.g. `0.025`) |
| `DividendYield` | Annual dividend yield (decimal) |
| `SpotVolume` | Cash volume |
| `FuturesVolume` | Futures volume |

A sample file is generated at `data/arb_data.xlsx`.

If your headers differ, update the `columns` mapping in `config.yaml` without changing the Excel layout.

## How signals work

1. **Fair value** (when not supplied):  
   `F = Spot × (1 + (interest_rate − dividend_yield) × days_to_expiry / 365)`

2. **Mispricing**: `Futures − FairValue`

3. **Annualized mispricing %**: scaled to a yearly rate for comparison across tenors

4. **Signal**:
   - **ACTION** — net edge (after transaction costs) ≥ action threshold
   - **WATCH** — net edge ≥ watch threshold
   - **NONE** — below watch threshold

5. **Recommended trade**:
   - Futures rich → *Sell futures / Buy spot*
   - Futures cheap → *Buy futures / Sell spot*

Thresholds and default rates are configurable in `config.yaml` and adjustable in the sidebar.

## Project layout

```
config.yaml              # paths, column mapping, thresholds
data/arb_data.xlsx       # sample live data workbook
dashboard/app.py         # Streamlit UI
src/arbitrage.py         # pricing and signal logic
src/excel_loader.py      # Excel ingestion
scripts/create_template_excel.py
tests/test_arbitrage.py
```

## Using your own live Excel file

1. Keep the same two-sheet structure (`Index`, `SingleStock`).
2. Set `excel_path` in `config.yaml` to your file path (absolute or relative to the project root).
3. Refresh the workbook from your data feed as quotes update; the dashboard auto-reloads on a timer.

## Notes

- SET50 index arbitrage is typically more liquid than single-stock futures on TFEX.
- Published academic work on Thai futures often finds mispricings that may not clear transaction costs for retail traders — tune `transaction_cost_bps` to your desk’s reality.
- This tool is for monitoring and research; it is not trading advice.
