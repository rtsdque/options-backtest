"""Time-stepped backtest engine: state tracking, expiration resolution,
and mark-to-market equity, with strategy logic injected as a callback so
CC and CSP (Bucket 3) plug into the same loop without engine changes.
"""

from dataclasses import dataclass, field

import pandas as pd

from black_scholes import black_scholes_call, black_scholes_put


@dataclass
class Contract:
    type: str  # "call" or "put"
    strike: float
    entry_date: pd.Timestamp
    expiry: pd.Timestamp
    premium_received: float  # per share, already collected into cash at entry
    contracts: int = 1  # number of 100-share / strike*100-cash blocks


@dataclass
class BacktestState:
    cash: float
    shares: float = 0
    open_contracts: list = field(default_factory=list)
    trade_log: list = field(default_factory=list)
    equity_curve: list = field(default_factory=list)


def resolve_expirations(state: BacktestState, date, row) -> None:
    """Settle any contract whose expiry has arrived. Only ever looks at
    `date`/`row` (today), never future rows -- the loop hands these in
    sequentially, so there is nothing later to leak from.
    """
    still_open = []
    for c in state.open_contracts:
        if date < c.expiry:
            still_open.append(c)
            continue

        shares_qty = c.contracts * 100
        if c.type == "call":
            if row.close >= c.strike:
                state.shares -= shares_qty
                state.cash += shares_qty * c.strike
                outcome = "called_away"
            else:
                outcome = "expired_worthless"
        else:  # put
            if row.close <= c.strike:
                state.cash -= shares_qty * c.strike
                state.shares += shares_qty
                outcome = "assigned"
            else:
                outcome = "expired_worthless"

        pnl = c.premium_received * shares_qty  # premium always kept regardless of outcome
        state.trade_log.append({
            "type": c.type, "strike": c.strike, "entry_date": c.entry_date,
            "expiry": c.expiry, "premium_received": c.premium_received,
            "contracts": c.contracts, "outcome": outcome, "premium_pnl": pnl,
        })
    state.open_contracts = still_open


def mark_to_market_liability(state: BacktestState, date, row) -> float:
    """Current cost to buy back every open short contract -- needed so the
    equity curve reflects real-time risk, not just cash-on-hand, which
    would understate risk while a short option is deep in the money.
    """
    liability = 0.0
    for c in state.open_contracts:
        t_remaining = max((c.expiry - date).days, 0) / 365
        shares_qty = c.contracts * 100
        if t_remaining == 0:
            continue
        if c.type == "call":
            price = black_scholes_call(row.close, c.strike, t_remaining, row.risk_free_rate, row.realized_vol)
        else:
            price = black_scholes_put(row.close, c.strike, t_remaining, row.risk_free_rate, row.realized_vol)
        liability += price * shares_qty
    return liability


def force_close_open_contracts(state: BacktestState, date, row) -> None:
    """At the end of the backtest window, settle anything still open at
    intrinsic value so total-return numbers are always well-defined,
    instead of leaving an ambiguous open position on the books.
    """
    for c in list(state.open_contracts):
        c.expiry = date
    resolve_expirations(state, date, row)


def run_backtest(dataset: pd.DataFrame, strategy_fn, initial_cash: float, initial_shares: float = 0) -> BacktestState:
    state = BacktestState(cash=initial_cash, shares=initial_shares)

    for date, row in dataset.iterrows():
        resolve_expirations(state, date, row)
        strategy_fn(state, date, row)  # strategy sees only `row` and state as of `date`
        equity = state.cash + state.shares * row.close - mark_to_market_liability(state, date, row)
        state.equity_curve.append((date, equity))

    if state.open_contracts:
        last_date, last_row = dataset.index[-1], dataset.iloc[-1]
        force_close_open_contracts(state, last_date, last_row)
        equity = state.cash + state.shares * last_row.close
        state.equity_curve[-1] = (last_date, equity)

    return state


def no_op_strategy(state, date, row):
    pass


if __name__ == "__main__":
    from data_sourcing import build_dataset

    dataset = build_dataset("SPY", "2023-01-01", "2023-02-01")
    result = run_backtest(dataset, no_op_strategy, initial_cash=100_000, initial_shares=100)

    print("=== No-op strategy checkpoint ===")
    print(f"Final cash: {result.cash:,.2f} (should equal initial cash, unchanged)")
    print(f"Final shares: {result.shares} (should equal initial shares, unchanged)")
    print(f"Trades logged: {len(result.trade_log)} (should be 0, no contracts ever opened)")
    print(f"Equity curve points: {len(result.equity_curve)}")
    print(f"First equity point: {result.equity_curve[0]}")
    print(f"Last equity point: {result.equity_curve[-1]}")
