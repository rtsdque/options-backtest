"""Pull historical underlying prices and build the inputs (realized vol,
risk-free rate) needed to reconstruct synthetic option premiums.
"""

import numpy as np
import pandas as pd
import yfinance as yf

VOL_WINDOW = 21  # ~1 trading month, trailing only -- no look-ahead


def pull_price_history(ticker: str, start: str, end: str) -> pd.DataFrame:
    df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
    df.columns = df.columns.get_level_values(0) if isinstance(df.columns, pd.MultiIndex) else df.columns
    return df[["Close"]].rename(columns={"Close": "close"})


def pull_risk_free_rate(start: str, end: str) -> pd.Series:
    """13-week T-bill yield (^IRX), used as the risk-free rate input to
    Black-Scholes, aligned by date rather than a single constant.
    """
    df = yf.download("^IRX", start=start, end=end, auto_adjust=True, progress=False)
    df.columns = df.columns.get_level_values(0) if isinstance(df.columns, pd.MultiIndex) else df.columns
    return (df["Close"] / 100).rename("risk_free_rate")


def add_realized_vol(price_df: pd.DataFrame, window: int = VOL_WINDOW) -> pd.DataFrame:
    """Trailing annualized realized volatility, standing in for implied vol.
    Uses only data up to and including each row's own date -- a rolling
    window is inherently look-ahead safe since it never reaches forward.
    """
    df = price_df.copy()
    log_returns = np.log(df["close"] / df["close"].shift(1))
    df["realized_vol"] = log_returns.rolling(window).std() * np.sqrt(252)
    return df


def build_dataset(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Combine price history, realized vol, and risk-free rate into one
    dataset ready to feed the backtest engine. `start` is pulled with a
    vol-window buffer so the first real backtest date already has a valid
    realized-vol estimate instead of NaN.
    """
    buffered_start = (pd.Timestamp(start) - pd.Timedelta(days=int(VOL_WINDOW * 1.6))).strftime("%Y-%m-%d")
    prices = pull_price_history(ticker, buffered_start, end)
    prices = add_realized_vol(prices)
    rf = pull_risk_free_rate(buffered_start, end)

    df = prices.join(rf, how="left")
    df["risk_free_rate"] = df["risk_free_rate"].ffill()
    df = df.loc[df.index >= pd.Timestamp(start)].dropna(subset=["realized_vol", "risk_free_rate"])
    return df


if __name__ == "__main__":
    from black_scholes import black_scholes_call

    test = build_dataset("SPY", "2023-01-01", "2023-02-01")
    test.to_csv("data/SPY_test_2023-01.csv")

    # Bucket 1 checkpoint: construct a synthetic 5%-OTM, 35-DTE call premium
    # for each day, to confirm the price + vol + rate inputs actually chain
    # into a usable option price, not just raw underlying data.
    test["strike_5pct_otm"] = round(test["close"] * 1.05, 2)
    test["synthetic_call_premium"] = [
        black_scholes_call(row.close, row.strike_5pct_otm, 35 / 365, row.risk_free_rate, row.realized_vol)
        for row in test.itertuples()
    ]
    print(test.head(10))
    print(f"\n{len(test)} trading days, columns: {list(test.columns)}")
