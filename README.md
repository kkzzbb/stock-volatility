# Stock Volatility Forecasting

Forecasts how much a stock's price will swing over the **next 5 trading days**, from its recent prices and the market's mood.

> Work in progress: data, notebook and model selection are done. Training script, web API, Docker and deployment come next.

## Problem

- **Volatility** = how much a price moves, up *or* down. It answers "how risky is this stock next week?", not "will it go up?".
- People use a volatility forecast to:
  - **size positions:** buy fewer shares of a stock expected to swing more, to keep the risk the same
  - **set stop-losses:** a stop set too close gets triggered by normal noise in a volatile week
  - **price options:** option prices depend directly on expected volatility
  - **raise risk alerts:** "expect a rough week for TSLA"
- **Why it can be forecast:** price *direction* is close to random, but the *size* of moves is persistent. Calm weeks follow calm weeks, and turbulent weeks follow turbulent weeks.

## How the model is used

**You provide**, for one stock as of the latest trading day:

| Input | Notes |
|---|---|
| Last 67 trading days of daily open, high, low, close, volume | about 3 months of history |
| Last 6 daily closes of the VIX index | the VIX is the market's "fear index", from Yahoo Finance as `^VIX` |
| The stock's sector | one of 11, e.g. `Technology`, `Consumer Staples` |

**You get** one number: forecast volatility for the next 5 trading days, in **annualized %**.

- Divide by about 7.1 to get the typical move over the week.
- Example: Tesla on 2025-12-23 → forecast **27.3**, so a typical weekly move of about **±3.8%** (the actual value was 30.1).
- For reference, a typical large US stock is around 20-30, and Coca-Cola is around 12.

**Works for:** large US stocks, including stocks it was not trained on (tested on 20 unseen stocks).
**Not for:** stocks listed for less than 67 trading days, non-US stocks, ETFs and crypto.

## Data

| File | Contents |
|---|---|
| `data/prices.csv` | Daily prices and volume for the **40 stocks used to build the model**, with sector |
| `data/prices_holdout.csv` | The same for **20 other stocks**, used only to test the model on stocks it has never seen |
| `data/vix.csv` | Daily VIX index |

- Period: 2015-01-02 to 2025-12-31 (2,766 trading days), no missing values.
- Source: Yahoo Finance via the [`yfinance`](https://github.com/ranaroussi/yfinance) library. Prices are adjusted for stock splits and dividends.
- **The committed CSV files are the dataset.** `download_data.py` regenerates them, but Yahoo sometimes revises old data, so a new download can differ slightly.

**How the stocks were chosen**
- Large US companies: heavily traded, so the prices are reliable.
- Listed for the whole 2015-2025 period: complete data for every stock.
- Spread over all 11 sectors, from calm (Coca-Cola, Procter & Gamble) to very volatile (Tesla, Nvidia).
- Picked by hand with these rules, not by a formula. The 20 held-out stocks follow the same rules and show the results are not specific to the 40 picks.

## Approach

- **Target:** realized volatility over the next 5 trading days = root mean square of daily log returns, annualized, in %.
- **Features (11 + sector):** the stock's own recent volatility (last day, week, month, quarter, and the daily high-low range), its price change over the last week and month, unusual trading volume, and the VIX level and change.
- **Split by date:** train 2015-2021, validation 2022-2023, test 2024-2025, with a 5-day gap at each boundary. Each period includes a market crisis (2020 COVID, 2022 bear market, 2025 tariff shock).
- **Models:** two simple baselines, HAR (the standard finance model), Ridge, decision tree, random forest, XGBoost. All except the baselines were tuned.
- **Metric:** mean absolute error (MAE) in volatility points.

## Results

| Model | Validation MAE (2022-23) | Test MAE (2024-25) |
|---|---|---|
| Baseline: next week = last week | 12.00 | 12.76 |
| HAR (standard finance benchmark) | 9.69 | 9.84 |
| XGBoost (tuned) | 8.76 | 9.34 |
| **Ridge, all features (selected)** | **8.76** | **9.30** |

- **27% lower error** than "next week = last week".
- **Beats HAR every year** in walk-forward validation (2019-2023).
- **Why Ridge over XGBoost:** they tie in normal years, but in the 2020 crash XGBoost's error was 2.3 points higher. Tree models cannot forecast above the levels they were trained on.
- **Works on unseen stocks:** on 20 stocks never used in training, the improvement is the same (27.7% vs "last week"), and Ridge beats HAR on 19 of 20.
- **Main driver:** the stock's own recent volatility, which alone accounts for 93% of the improvement. VIX, sector and recent price change add small corrections.

Details, charts and the full analysis are in [`notebook.ipynb`](notebook.ipynb).

## Limitations

- **News shocks cannot be foreseen** (crashes, tariff announcements). The model reacts within a few days.
- **No calendar knowledge:** quiet holiday weeks are over-predicted, and earnings dates are ignored.
- **Survivorship bias:** only companies that are still large today, so the data never shows a company collapsing.

## Project structure

```
├── data/                  # committed dataset (see Data)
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

Run the notebook:

```bash
jupyter notebook notebook.ipynb
```

Regenerate the dataset (optional, it is already in `data/`):

```bash
python download_data.py
```
