"""Bucket 5: run CC and CSP across every ticker x regime combination and
build the results matrix the honest-failure analysis is built on.
"""

import pandas as pd

from data_sourcing import build_dataset
from engine import run_backtest
from strategies import make_covered_call_strategy, make_cash_secured_put_strategy
from metrics import summarize

TICKERS = ["SPY", "AAPL", "META"]
REGIMES = {
    "Bull": ("2023-01-01", "2023-12-31"),
    "Bear": ("2022-01-01", "2022-12-31"),
    "Sideways": ("2015-01-01", "2015-12-31"),
}


def run_all_combinations() -> pd.DataFrame:
    rows = []
    for ticker in TICKERS:
        for regime, (start, end) in REGIMES.items():
            dataset = build_dataset(ticker, start, end)
            avg_rf = dataset["risk_free_rate"].mean()
            first_close = dataset["close"].iloc[0]

            cc_state = run_backtest(dataset, make_covered_call_strategy(), initial_cash=0, initial_shares=100)
            csp_state = run_backtest(dataset, make_cash_secured_put_strategy(),
                                      initial_cash=first_close * 100, initial_shares=0)

            for strategy_name, state in [("Covered Call", cc_state), ("Cash-Secured Put", csp_state)]:
                row = {"Ticker": ticker, "Regime": regime, "Strategy": strategy_name}
                row.update(summarize(state, dataset, avg_rf))
                rows.append(row)

    return pd.DataFrame(rows)


if __name__ == "__main__":
    matrix = run_all_combinations()
    matrix.to_csv("output/regime_results_matrix.csv", index=False)

    pd.set_option("display.width", 160)
    display_cols = ["Ticker", "Regime", "Strategy", "Total Return", "Buy & Hold Return",
                     "Sharpe Ratio", "Max Drawdown", "Win Rate", "Assignment Frequency", "Total Trades"]
    print(matrix[display_cols].round(4).to_string(index=False))

    print("\n=== vs. Buy & Hold (Total Return - Buy & Hold Return) ===")
    matrix["Excess vs B&H"] = matrix["Total Return"] - matrix["Buy & Hold Return"]
    pivot = matrix.pivot_table(index=["Ticker", "Regime"], columns="Strategy", values="Excess vs B&H")
    print(pivot.round(4))
