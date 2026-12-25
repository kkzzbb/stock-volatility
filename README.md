# Stock Volatility Forecasting

Predicts how much a stock's price will swing over the next 5 trading days (its realized volatility), and serves the prediction as a web API.

> Work in progress: this is the initial project setup. Model results, the API and Docker instructions will be added as the project develops.

## Problem

Volatility measures how much a price moves, regardless of direction. It drives everyday decisions in trading and risk management:

- **Position sizing:** a trader who wants to risk the same amount on every trade buys fewer shares of a stock expected to swing more.
- **Stop-losses:** a stop set too tight for a volatile week gets triggered by ordinary noise.
- **Option pricing:** option prices depend directly on expected volatility.
- **Risk alerts:** a portfolio tool can warn "expect a rough week for TSLA" before it happens.

Unlike the direction of tomorrow's price, which is close to unpredictable, volatility is forecastable: calm weeks tend to follow calm weeks, and turbulent weeks follow turbulent weeks. This project trains a regression model on 11 years of daily prices for 40 large US stocks, together with the VIX index (the market's own expectation of volatility), to forecast next-week volatility for a stock.

A client sends a ticker's recent daily prices to `POST /predict` and receives the forecast volatility for the next 5 trading days.

**Target:** realized volatility over the next 5 trading days: the root mean square of daily log returns, annualized, in percent.
**Metric:** mean absolute error (MAE).
**Baseline:** "next week will be like last week" (the most recent 5-day volatility), and a linear model (HAR) that is the standard benchmark in finance.

## Results so far

From [`notebook.ipynb`](notebook.ipynb) (EDA, training and tuning of linear, tree, random forest and XGBoost models):

| Model | Validation MAE (2022-23) | Test MAE (2024-25) |
|---|---|---|
| Baseline: next week = last week | 12.00 | 12.76 |
| HAR (standard linear benchmark) | 9.69 | 9.84 |
| XGBoost (tuned) | 8.76 | 9.34 |
| **Ridge, all features (selected)** | **8.76** | **9.30** |

MAE is in annualized volatility points. Ridge and XGBoost tie on validation. Walk-forward validation over 2019-2023 settles it:
Ridge beats HAR in every year and stays reliable in the 2020 crash, where XGBoost's error is 2.3 points higher (trees cannot
forecast beyond the volatility levels they were trained on). Ridge is selected.

## Data

| File | Contents |
|---|---|
| `data/prices.csv` | Daily open, high, low, close and volume for 40 stocks, 2015-01-02 to 2025-12-31 (110,640 rows), with each stock's sector |
| `data/vix.csv` | Daily VIX index open, high, low and close for the same dates (2,766 rows) |

- Source: Yahoo Finance, downloaded with the [`yfinance`](https://github.com/ranaroussi/yfinance) library.
- Prices are adjusted for stock splits and dividends.
- The 40 stocks are large US companies, 2 to 5 per sector, that traded for the whole period. Every stock has all 2,766 trading days and no missing values.

**The committed CSV files are the dataset used for all results.** `download_data.py` regenerates them, but Yahoo occasionally revises its history, so a fresh download can differ slightly.

**Limitation:** the stocks were picked from companies that exist and are large today (survivorship bias). The model never sees companies that collapsed or were delisted during the period, so it may underestimate volatility for weaker companies.

## Project structure

```
├── data/                  # committed dataset (prices.csv, vix.csv)
├── docs/                  # detailed documentation
├── src/                   # training and serving code
├── tests/                 # tests
├── download_data.py       # regenerates the dataset from Yahoo Finance
├── notebook.ipynb         # data checks, EDA, model training and selection
├── requirements.txt       # dependencies for training and serving
└── requirements-dev.txt   # plus notebook, data download and test dependencies
```

## Setup

Requires Python 3.12.

```bash
git clone https://github.com/kkzzbb/stock-volatility.git
cd stock-volatility

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

To run the notebook:

```bash
jupyter notebook notebook.ipynb
```

To regenerate the dataset (optional, it is already in `data/`):

```bash
python download_data.py
```
