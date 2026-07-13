"""Performance metrics: return vs. buy-and-hold, Sharpe, max drawdown,
win rate, and assignment frequency.
"""

import numpy as np
import pandas as pd


def equity_series(equity_curve: list) -> pd.Series:
    dates, values = zip(*equity_curve)
    return pd.Series(values, index=pd.DatetimeIndex(dates))


def total_return(equity_curve: list) -> float:
    s = equity_series(equity_curve)
    return s.iloc[-1] / s.iloc[0] - 1


def buy_and_hold_return(dataset: pd.DataFrame) -> float:
    return dataset["close"].iloc[-1] / dataset["close"].iloc[0] - 1


def buy_and_hold_curve(dataset: pd.DataFrame, initial_capital: float) -> pd.Series:
    shares = initial_capital / dataset["close"].iloc[0]
    return dataset["close"] * shares


def sharpe_ratio(equity_curve: list, risk_free_rate: float = 0.04) -> float:
    s = equity_series(equity_curve)
    daily_returns = s.pct_change().dropna()
    excess = daily_returns - risk_free_rate / 252
    if excess.std() == 0:
        return 0.0
    return np.sqrt(252) * excess.mean() / excess.std()


def max_drawdown(equity_curve: list) -> float:
    s = equity_series(equity_curve)
    running_max = s.cummax()
    drawdown = (s - running_max) / running_max
    return drawdown.min()


def win_rate(trade_log: list) -> float:
    """A 'win' is a contract that expired worthless -- the seller kept the
    full premium with no assignment/called-away event. Every trade in this
    engine keeps the premium regardless of outcome, so this measures how
    often the position survived intact, not raw premium P&L (which would
    trivially be 100%).
    """
    if not trade_log:
        return float("nan")
    wins = sum(1 for t in trade_log if t["outcome"] == "expired_worthless")
    return wins / len(trade_log)


def assignment_frequency(trade_log: list) -> float:
    if not trade_log:
        return float("nan")
    assigned = sum(1 for t in trade_log if t["outcome"] in ("called_away", "assigned"))
    return assigned / len(trade_log)


def summarize(state, dataset: pd.DataFrame, avg_risk_free_rate: float) -> dict:
    return {
        "Total Return": total_return(state.equity_curve),
        "Buy & Hold Return": buy_and_hold_return(dataset),
        "Sharpe Ratio": sharpe_ratio(state.equity_curve, avg_risk_free_rate),
        "Max Drawdown": max_drawdown(state.equity_curve),
        "Win Rate": win_rate(state.trade_log),
        "Assignment Frequency": assignment_frequency(state.trade_log),
        "Total Trades": len(state.trade_log),
    }


if __name__ == "__main__":
    from data_sourcing import build_dataset
    from engine import run_backtest
    from strategies import make_covered_call_strategy, make_cash_secured_put_strategy

    dataset = build_dataset("SPY", "2023-01-01", "2023-06-01")
    avg_rf = dataset["risk_free_rate"].mean()

    cc_state = run_backtest(dataset, make_covered_call_strategy(), initial_cash=0, initial_shares=100)
    csp_state = run_backtest(dataset, make_cash_secured_put_strategy(), initial_cash=40_000, initial_shares=0)

    print("=== Covered Call ===")
    for k, v in summarize(cc_state, dataset, avg_rf).items():
        print(f"  {k}: {v:.2%}" if isinstance(v, float) and abs(v) < 10 else f"  {k}: {v}")

    print("\n=== Cash-Secured Put ===")
    for k, v in summarize(csp_state, dataset, avg_rf).items():
        print(f"  {k}: {v:.2%}" if isinstance(v, float) and abs(v) < 10 else f"  {k}: {v}")
