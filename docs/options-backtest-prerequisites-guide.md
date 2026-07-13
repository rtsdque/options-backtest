# Prerequisites Guide: Options Backtest — Covered Calls & Cash-Secured Puts

Companion to `options-backtest-project-synopsis.md`. Options theory is intentionally omitted — this guide focuses entirely on implementation: data sourcing, engine architecture, strategy logic, performance analysis, and reporting.

---

## Bucket 1: Historical Options Data Sourcing

**Why**: Backtest quality is bottlenecked by data quality — you need historical underlying prices *and* historical options chains (strikes, expirations, premiums, implied vol) for the period you're testing.

**Options**:
- `yfinance` — free, has options chains, but only *current* chains, not historical — a real limitation for backtesting
- CBOE DataShop / historical options data vendors — paid, but actual historical chains
- Reconstruct synthetic historical options prices from historical underlying price + Black-Scholes, using historical/implied vol as an approximation (a common practical workaround when real historical chains aren't affordable)

**Runnable example** (synthetic approach using Black-Scholes as a stand-in for historical premiums):
```python
import numpy as np
from scipy.stats import norm

def black_scholes_call(S, K, T, r, sigma):
    d1 = (np.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*np.sqrt(T))
    d2 = d1 - sigma*np.sqrt(T)
    return S*norm.cdf(d1) - K*np.exp(-r*T)*norm.cdf(d2)

def black_scholes_put(S, K, T, r, sigma):
    d1 = (np.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*np.sqrt(T))
    d2 = d1 - sigma*np.sqrt(T)
    return K*np.exp(-r*T)*norm.cdf(-d2) - S*norm.cdf(-d1)
```

**Checkpoint**: Decide which data approach you're using (real historical chains vs. synthetic Black-Scholes), and pull/construct one month of daily underlying price + option premium data for one ticker as a test case.

---

## Bucket 2: Backtest Engine Architecture

**Why**: This is the core engineering piece — a clean, extensible loop that can simulate strategy execution over time without look-ahead bias.

- Time-stepped simulation loop: iterate day-by-day (or weekly, depending on your entry cadence) through historical data
- State tracking: current position (shares held, cash reserved, open option contracts), realized P&L, unrealized P&L
- Avoiding look-ahead bias: at each timestep, only use data available *as of* that date — a common and easy-to-miss bug in backtests
- Entry/exit rule framework: parameterize strike selection (e.g., "X% OTM"), expiration selection (e.g., "30-45 days out"), and exit/roll logic so strategies are configurable, not hardcoded

**Runnable example** (skeleton loop structure):
```python
class BacktestState:
    def __init__(self, cash, shares=0):
        self.cash = cash
        self.shares = shares
        self.open_contracts = []
        self.realized_pnl = []

def run_backtest(price_data, strategy_fn, initial_cash):
    state = BacktestState(cash=initial_cash)
    for date, row in price_data.iterrows():
        strategy_fn(state, date, row)  # strategy decides entries/exits using only data up to `date`
    return state
```

**Checkpoint**: Run the skeleton loop over your test data with a no-op strategy function (does nothing) and confirm state tracking works correctly before adding real strategy logic.

---

## Bucket 3: Covered Call & Cash-Secured Put Strategy Logic

**Why**: This is where the specific strategies get implemented on top of the engine from Bucket 2.

- **Covered Call**: Requires 100 shares held. Sell 1 OTM call per 100 shares at each entry point. On expiration: if underlying < strike, keep premium and shares, repeat; if underlying ≥ strike, shares get called away at strike (model this as a sale), track the capped-upside outcome
- **Cash-Secured Put**: Requires cash ≥ strike × 100 held aside. Sell 1 OTM put at each entry point. On expiration: if underlying > strike, keep premium, repeat; if underlying ≤ strike, assigned 100 shares at strike (cash converts to shares), track this as the "or you get paid to be a buyer" outcome
- Rolling logic (optional complexity): instead of just letting assignment happen, model rolling the contract to a further expiration/different strike — closer to how real practitioners often behave

**Runnable example** (simplified CC logic sketch):
```python
def covered_call_step(state, date, row, otm_pct=0.05, dte_target=35):
    if state.shares >= 100 and not state.open_contracts:
        strike = round(row["close"] * (1 + otm_pct), 2)
        premium = black_scholes_call(row["close"], strike, dte_target/365, 0.04, row["iv"])
        state.cash += premium * 100
        state.open_contracts.append({"type": "call", "strike": strike, "expiry": date + pd.Timedelta(days=dte_target)})
```

**Checkpoint**: Implement both CC and CP strategy functions, run each independently over your test ticker/period, and manually verify 2-3 individual trade outcomes by hand against what the engine reports.

---

## Bucket 4: Performance Metrics

**Why**: Raw P&L alone doesn't tell a reader whether the strategy is actually good — risk-adjusted metrics and benchmark comparison do.

- **Total return** vs. buy-and-hold benchmark over the same period
- **Sharpe ratio**: (strategy return − risk-free rate) / strategy return volatility
- **Max drawdown**: largest peak-to-trough decline in account value during the backtest
- **Win rate**: percentage of individual option trades that expired/closed profitably
- **Assignment frequency**: how often shares were called away (CC) or puts were assigned (CP) — a practically meaningful stat beyond pure returns

**Runnable example**:
```python
def sharpe_ratio(returns, risk_free_rate=0.04):
    excess_returns = returns - risk_free_rate/252
    return np.sqrt(252) * excess_returns.mean() / excess_returns.std()

def max_drawdown(equity_curve):
    running_max = equity_curve.cummax()
    drawdown = (equity_curve - running_max) / running_max
    return drawdown.min()
```

**Checkpoint**: Compute all five metrics for both strategies on your test ticker, and compare against a simple buy-and-hold baseline over the same period.

---

## Bucket 5: Multi-Regime Analysis

**Why**: A single backtest window tells you almost nothing — this is where the "honest failure analysis" differentiator from the synopsis actually gets built.

- Select 3-4 tickers and 3-4 distinct historical periods representing different regimes: a strong bull run, a sharp drawdown/bear period, and a sideways/choppy period
- Run both strategies across every ticker × regime combination
- Look specifically for where each strategy underperforms buy-and-hold (e.g., covered calls capping upside in a strong bull run should show up clearly here) and where it outperforms (e.g., sideways markets, where premium collection isn't offset by capped gains or assignment)

**Checkpoint**: Produce a results matrix (strategy × ticker × regime) and write a short paragraph per regime type identifying the pattern in where the strategy helped or hurt.

---

## Bucket 6: Output & Reporting

**Why**: The final deliverable needs to read as a credible piece of analysis, not just a script output — this is where the Strategy Mechanics section and honest-failure framing come together.

- Equity curve charts (strategy vs. buy-and-hold) per regime
- Summary metrics table across all ticker × regime combinations
- Written "Strategy Mechanics" section (per the synopsis) — a few paragraphs on why CC/CP behave the way they do
- Written "Where It Breaks Down" section — the honest failure analysis, tying observed results back to the mechanics explanation

**Checkpoint**: Assemble the full report (charts + tables + written sections) as a single readable document or notebook, and read it as if you were a recruiter seeing it cold — does the "why" come through, not just the "what"?

---

## Day-by-Day Pacing Schedule

| Day | Focus | Output |
|---|---|---|
| 1 | Bucket 1 | Data sourcing approach decided; test data pulled/constructed for one ticker |
| 2 | Bucket 2 | Backtest engine skeleton built and verified with a no-op strategy |
| 3 | Bucket 3 | CC and CP strategy logic implemented and manually spot-checked |
| 4 | Bucket 4 | Performance metrics computed for both strategies on test ticker |
| 5 | Bucket 5 (setup) | Ticker/regime set selected; backtests run across all combinations |
| 6 | Bucket 5 (analysis) | Results matrix built; failure/success patterns identified per regime |
| 7 | Bucket 6 | Full report assembled: charts, metrics table, Strategy Mechanics section, failure analysis |

---

## Resources (ranked)
1. `scipy.stats.norm` + basic Black-Scholes implementation — if using the synthetic pricing approach
2. Historical price data via `yfinance` — for underlying prices across regimes
3. CBOE DataShop or similar — if pursuing real historical options chains instead of synthetic pricing
4. Prior SWE-bench agent project notes — the trajectory-logging and honest-failure-analysis approach used there is directly reusable here

---

## Notes for Claude Code
Provide `options-backtest-project-synopsis.md` and this guide for full context. This project doesn't depend on the Ratio Analysis or DCF outputs — it's the standalone technical differentiator in the portfolio.
