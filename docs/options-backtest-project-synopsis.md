# Project Synopsis: Options Backtest — Covered Calls & Cash-Secured Puts

## Purpose
Third and final project in the finance portfolio track (following Ratio Analysis and DCF). This is the **technical differentiation** piece — while Ratio Analysis and DCF target banking/IB fundamentals literacy, this project demonstrates a coding-driven edge that a typical finance candidate won't have. It's the closest project to your existing Python/data background, structurally similar to the backtesting/eval loops built in the SWE-bench agent.

## Scope Note
Unlike Ratio Analysis and DCF (Excel-first), this project is **Python-first** — the backtesting engine itself *is* the signal, since this kind of simulation is inherently programmatic. A clean results output (charts, summary tables) matters for presentation, but Excel is not the star deliverable here.

## Strategy Scope
Covered Calls (CC) and Cash-Secured Puts (CP) only — not a broader multi-strategy engine. This keeps the project tightly scoped and personally relevant (these are the strategies the person is actually interested in deploying eventually), while still being substantial enough for a strong backtest: entries, exits, assignment risk, and P&L relative to a buy-and-hold benchmark.

**Note on prerequisites**: options theory (Greeks, pricing mechanics) is already known — the prerequisites guide for this project skips options fundamentals entirely and focuses on implementation: data sourcing, backtest engine architecture, strategy logic, and performance analysis.

## What Gets Built
- **Historical options data sourcing**: Pricing, strikes, expirations, implied vol for underlying(s) of choice
- **Strategy logic**:
  - Covered Call: own 100 shares, sell OTM call, model premium collected vs. capped upside / assignment risk
  - Cash-Secured Put: hold cash equal to strike × 100, sell OTM put, model premium collected vs. assignment (buying shares at strike)
- **Backtesting engine**: Simulate strategy execution over historical data — entry timing, strike/expiration selection rules, rolling or letting assignment happen, tracking realized P&L over time
- **Performance metrics**: Total return vs. buy-and-hold benchmark, Sharpe ratio, max drawdown, win rate, assignment frequency
- **Multi-regime testing**: Run across multiple tickers and market regimes (bull/bear/sideways periods) rather than a single stock/period

## Signal / Why This Project
- Demonstrates genuine coding-driven edge — this is where the person's engineering background creates real differentiation versus typical finance candidates
- Echoes the "honest failure analysis" framing used in the SWE-bench agent: the value isn't in reporting one clean return number, it's in showing where and why the strategy breaks down under different conditions
- Personally useful as a byproduct — a working, evidence-based tool for evaluating these strategies once ready to deploy real capital

## Strategy Mechanics (for the final write-up, not a learning bucket)
Options theory is already known, so this isn't a prerequisite to study — but a short "Strategy Mechanics" section belongs in the final deliverable itself. A recruiter reading the writeup won't know the reasoning was there unless it's made visible; without it, the project can read as "implemented rules from a template" rather than "understands the mechanics well enough to explain them." Keep this to a few paragraphs, not a syllabus:
- Why covered calls trade upside for premium (short call sensitivity as the underlying rises — the position effectively caps gains beyond the strike)
- Why cash-secured puts function like getting paid to place a limit buy order, and where that logic breaks down (fast crashes gapping through the strike)
- A note on assignment mechanics and timing risk — the part most often conflated, worth a couple sentences of precision (e.g., early assignment risk around ex-dividend dates for ITM calls)

## Suggested Differentiator
Don't present a single backtest result. Instead:
- Run across multiple regimes and tickers, and analyze where the strategy underperforms buy-and-hold (e.g., in strong bull runs, capped upside from covered calls hurts total return)
- Be explicit about assumptions and limitations (slippage, liquidity, early assignment risk) rather than presenting a clean, idealized result
- Frame the writeup around what was learned about the strategy's behavior, not just the headline return

## Requested Next Step
In the dedicated project chat, ask Claude to produce a prerequisites guide in the established format:
- Structured prerequisite buckets (data sourcing, backtest engine architecture, CC/CP strategy logic implementation, performance metrics, multi-regime analysis, output/reporting)
- Runnable code examples per section
- Per-section checkpoints
- Day-by-day pacing schedule
- Options theory prerequisites intentionally omitted (already known)
