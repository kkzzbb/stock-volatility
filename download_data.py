"""Download daily prices for the project's tickers and the VIX from Yahoo Finance.

The committed files in data/ are the canonical dataset. Run this script only to
regenerate them: Yahoo's history can be revised, so a new download may differ slightly.
"""
from pathlib import Path

import pandas as pd
import yfinance as yf

START = "2015-01-01"
END = "2026-01-01"  # exclusive: includes the last trading day of 2025

# Large US companies listed for the whole period, chosen across sectors.
TICKERS = {
    "AAPL": "Technology", "MSFT": "Technology", "NVDA": "Technology", "INTC": "Technology", "ORCL": "Technology",
    "JPM": "Financials", "BAC": "Financials", "GS": "Financials", "WFC": "Financials", "AXP": "Financials",
    "XOM": "Energy", "CVX": "Energy", "COP": "Energy", "SLB": "Energy",
    "JNJ": "Health Care", "PFE": "Health Care", "UNH": "Health Care", "MRK": "Health Care", "ABT": "Health Care",
    "AMZN": "Consumer Discretionary", "TSLA": "Consumer Discretionary", "HD": "Consumer Discretionary",
    "MCD": "Consumer Discretionary", "NKE": "Consumer Discretionary",
    "PG": "Consumer Staples", "KO": "Consumer Staples", "PEP": "Consumer Staples", "WMT": "Consumer Staples",
    "CAT": "Industrials", "BA": "Industrials", "GE": "Industrials", "UPS": "Industrials",
    "GOOGL": "Communication Services", "META": "Communication Services", "DIS": "Communication Services",
    "VZ": "Communication Services",
    "NEE": "Utilities", "DUK": "Utilities",
    "LIN": "Materials", "AMT": "Real Estate",
}

# Held-out stocks: never used for training. They check that the model works on stocks it has not seen.
# Same rules as above, picked from companies not in TICKERS, at least one per sector.
HOLDOUT_TICKERS = {
    "CSCO": "Technology", "ADBE": "Technology", "QCOM": "Technology",
    "MS": "Financials", "C": "Financials",
    "EOG": "Energy",
    "LLY": "Health Care", "AMGN": "Health Care",
    "SBUX": "Consumer Discretionary", "LOW": "Consumer Discretionary",
    "COST": "Consumer Staples", "CL": "Consumer Staples",
    "HON": "Industrials", "MMM": "Industrials",
    "NFLX": "Communication Services", "CMCSA": "Communication Services",
    "SO": "Utilities",
    "SHW": "Materials",
    "PLD": "Real Estate", "SPG": "Real Estate",
}

DATA_DIR = Path("data")


def download(symbols):
    raw = yf.download(symbols, start=START, end=END, auto_adjust=True,
                      progress=False, group_by="ticker", threads=True)
    frames = []
    for symbol in symbols:
        frame = raw[symbol].dropna(how="all")
        if frame.empty:
            raise RuntimeError(f"No data returned for {symbol}")
        frame = frame.rename(columns=str.lower).rename_axis("date").reset_index()
        frame.insert(1, "ticker", symbol)
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def save_prices(tickers, filename):
    prices = download(list(tickers))
    prices.insert(2, "sector", prices["ticker"].map(tickers))
    prices = prices.sort_values(["ticker", "date"])
    prices.to_csv(DATA_DIR / filename, index=False, date_format="%Y-%m-%d", float_format="%.6f")
    return prices


def main():
    DATA_DIR.mkdir(exist_ok=True)

    prices = save_prices(TICKERS, "prices.csv")
    holdout = save_prices(HOLDOUT_TICKERS, "prices_holdout.csv")

    vix = download(["^VIX"])[["date", "open", "high", "low", "close"]]
    vix.to_csv(DATA_DIR / "vix.csv", index=False, date_format="%Y-%m-%d", float_format="%.4f")

    print(f"prices.csv: {len(prices)} rows, {prices['ticker'].nunique()} tickers, "
          f"{prices['date'].min():%Y-%m-%d} to {prices['date'].max():%Y-%m-%d}")
    print(f"prices_holdout.csv: {len(holdout)} rows, {holdout['ticker'].nunique()} tickers")
    print(f"vix.csv: {len(vix)} rows")


if __name__ == "__main__":
    main()
