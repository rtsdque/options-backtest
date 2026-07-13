"""Covered Call and Cash-Secured Put strategy logic, built as configurable
factories (strike/expiration selection are parameters, not hardcoded) that
plug into the engine's run_backtest as a strategy_fn callback.

Simplifying assumptions, stated explicitly rather than hidden:
- No slippage or bid/ask spread; premiums are the theoretical Black-Scholes
  mid-price, and repurchases/unwinds happen at the same day's close.
- Covered Call: if called away, shares are immediately repurchased at the
  same close so the strategy stays continuously "covered" for the next
  cycle, rather than the backtest just stopping.
- Cash-Secured Put: if assigned, shares are immediately sold back to cash
  at the same close, so the strategy stays in pure CSP mode rather than
  drifting into a covered-call "wheel" (out of scope per the synopsis).
- No early assignment modeling; contracts are only settled at their
  nominal expiry date (the Strategy Mechanics write-up in Bucket 6 flags
  this as a real-world timing risk this backtest doesn't capture).
"""

import pandas as pd

from black_scholes import black_scholes_call, black_scholes_put
from engine import Contract


def make_covered_call_strategy(otm_pct: float = 0.05, dte_target: int = 35):
    def strategy(state, date, row):
        if state.shares < 100 and state.cash >= row.close * 100:
            state.cash -= row.close * 100
            state.shares += 100

        if state.shares >= 100 and not state.open_contracts:
            contracts = int(state.shares // 100)
            strike = round(row.close * (1 + otm_pct), 2)
            t_years = dte_target / 365
            premium = black_scholes_call(row.close, strike, t_years, row.risk_free_rate, row.realized_vol)
            state.cash += premium * 100 * contracts
            state.open_contracts.append(Contract(
                type="call", strike=strike, entry_date=date,
                expiry=date + pd.Timedelta(days=dte_target),
                premium_received=premium, contracts=contracts,
            ))
    return strategy


def make_cash_secured_put_strategy(otm_pct: float = 0.05, dte_target: int = 35):
    def strategy(state, date, row):
        if state.shares > 0:
            state.cash += state.shares * row.close
            state.shares = 0

        if not state.open_contracts:
            strike = round(row.close * (1 - otm_pct), 2)
            contracts = int(state.cash // (strike * 100))
            if contracts >= 1:
                t_years = dte_target / 365
                premium = black_scholes_put(row.close, strike, t_years, row.risk_free_rate, row.realized_vol)
                state.cash += premium * 100 * contracts
                state.open_contracts.append(Contract(
                    type="put", strike=strike, entry_date=date,
                    expiry=date + pd.Timedelta(days=dte_target),
                    premium_received=premium, contracts=contracts,
                ))
    return strategy


if __name__ == "__main__":
    from data_sourcing import build_dataset
    from engine import run_backtest

    dataset = build_dataset("SPY", "2023-01-01", "2023-06-01")

    print("=== Covered Call ===")
    cc_result = run_backtest(dataset, make_covered_call_strategy(), initial_cash=10_000, initial_shares=100)
    for t in cc_result.trade_log[:3]:
        print(t)
    print(f"... {len(cc_result.trade_log)} total trades, final equity: {cc_result.equity_curve[-1][1]:,.2f}")

    print("\n=== Cash-Secured Put ===")
    csp_result = run_backtest(dataset, make_cash_secured_put_strategy(), initial_cash=40_000, initial_shares=0)
    for t in csp_result.trade_log[:3]:
        print(t)
    print(f"... {len(csp_result.trade_log)} total trades, final equity: {csp_result.equity_curve[-1][1]:,.2f}")
