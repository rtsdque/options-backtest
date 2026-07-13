# Options Backtest: Covered Calls & Cash-Secured Puts

Third and final project in the finance portfolio track, following
[ratio-analysis](../ratio-analysis) and [dcf](../dcf). Unlike those two
(Excel-first), this project is Python-first: the backtesting engine itself
is the signal, and the deliverable is a Jupyter notebook combining code,
charts, and written analysis rather than a workbook.

## Scope

Covered Calls (CC) and Cash-Secured Puts (CP) only, backtested across
multiple tickers and market regimes. Options theory is assumed known; the
project is entirely about implementation: data, engine, strategy logic,
metrics, multi-regime analysis, and honest failure reporting.

## Data Approach

Historical options chains aren't freely available, so premiums are
reconstructed synthetically: real historical underlying prices (via
`yfinance`) fed into Black-Scholes with a historical realized-volatility
estimate standing in for implied vol. This is a standard, disclosed
workaround for a self-funded backtest, not a hidden approximation.

## Ticker / Regime Set

| Ticker | Regime | Period |
|---|---|---|
| SPY | Bull | 2023 |
| SPY | Bear | 2022 |
| SPY | Sideways | 2015 |
| AAPL | Bull | 2023 |
| AAPL | Bear | 2022 |
| AAPL | Sideways | 2015 |
| META | Bull | 2023 |
| META | Bear | 2022 (~64% drawdown) |
| META | Sideways | 2015 |

## Project Structure

- `docs/`: project synopsis and prerequisites guide
- `data/`: raw pulled underlying price history (CSV, gitignored)
- `src/`: data sourcing, backtest engine, strategy logic, metrics
- `notebooks/`: final report notebook (Bucket 6 deliverable)
- `output/`: exported charts/tables

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Build Phases

See `docs/options-backtest-project-synopsis.md` and
`docs/options-backtest-prerequisites-guide.md` for full detail.

1. Historical data sourcing (synthetic Black-Scholes premiums)
2. Backtest engine architecture (no look-ahead bias)
3. CC & CSP strategy logic
4. Performance metrics (return, Sharpe, max drawdown, win rate, assignment frequency)
5. Multi-regime analysis (3 tickers x 3 regimes)
6. Output & reporting (notebook: charts, tables, Strategy Mechanics, Where It Breaks Down)
