"""Feature engineering shared by training (src/train.py) and serving (src/predict.py).

Same logic as section 2 of notebook.ipynb.
"""
import numpy as np
import pandas as pd

ANNUALIZE = np.sqrt(252) * 100   # daily volatility -> annualized %
HORIZON = 5                      # forecast horizon in trading days
MIN_HISTORY = 67                 # trading days of prices needed: 66 daily returns for rv_66
MIN_VIX_HISTORY = 6              # VIX closes needed: today and 5 days ago for vix_change_5

NUMERICAL = ['rv_1', 'rv_5', 'rv_22', 'rv_66', 'pk_5', 'ret_5', 'ret_22', 'volume_ratio',
             'vix', 'vix_change_5', 'vix_premium']
CATEGORICAL = ['sector']
LOG_FEATURES = ['rv_1', 'rv_5', 'rv_22', 'rv_66', 'pk_5', 'vix']  # enter the linear model as logs
TARGET = 'target'

SECTORS = ['Communication Services', 'Consumer Discretionary', 'Consumer Staples', 'Energy', 'Financials',
           'Health Care', 'Industrials', 'Materials', 'Real Estate', 'Technology', 'Utilities']


def add_features(prices, vix):
    """Add features and the target to daily prices.

    prices: columns date, ticker, sector, open, high, low, close, volume (one or more tickers)
    vix: columns date, close
    Every feature on day t uses data up to day t. The target uses days t+1 .. t+5 and is NaN
    for the last 5 days of each ticker.
    """
    df = prices.sort_values(['ticker', 'date']).reset_index(drop=True)
    by_ticker = df.groupby('ticker')

    def rolling_mean(series, window):
        return series.groupby(df.ticker).transform(lambda s: s.rolling(window).mean())

    df['log_return'] = np.log(df.close / by_ticker.close.shift(1))
    df['sq_return'] = df.log_return ** 2
    for window in [1, 5, 22, 66]:
        df[f'rv_{window}'] = np.sqrt(rolling_mean(df.sq_return, window)) * ANNUALIZE

    parkinson_var = np.log(df.high / df.low) ** 2 / (4 * np.log(2))
    df['pk_5'] = np.sqrt(rolling_mean(parkinson_var, 5)) * ANNUALIZE

    df['ret_5'] = by_ticker.close.transform(lambda s: np.log(s / s.shift(5))) * 100
    df['ret_22'] = by_ticker.close.transform(lambda s: np.log(s / s.shift(22))) * 100

    log_volume = np.log(df.volume)
    df['volume_ratio'] = rolling_mean(log_volume, 5) - rolling_mean(log_volume, 66)

    vix_features = vix[['date', 'close']].rename(columns={'close': 'vix'}).sort_values('date')
    vix_features['vix_change_5'] = np.log(vix_features.vix / vix_features.vix.shift(5)) * 100
    df = df.merge(vix_features, on='date', how='left')
    df['vix_premium'] = df.vix - df.rv_22

    future_var = df.groupby('ticker').sq_return.transform(lambda s: s.rolling(HORIZON).mean().shift(-HORIZON))
    df[TARGET] = np.sqrt(future_var) * ANNUALIZE
    return df


def load_dataset(prices_path='data/prices.csv', vix_path='data/vix.csv'):
    """Training rows: every day with all features and a known target."""
    prices = pd.read_csv(prices_path, parse_dates=['date'])
    vix = pd.read_csv(vix_path, parse_dates=['date'])
    df = add_features(prices, vix)
    return df.dropna(subset=NUMERICAL + [TARGET]).reset_index(drop=True)


def latest_features(prices, vix_closes, sector, ticker='STOCK'):
    """Features for the last day of one stock's price history, for serving.

    prices: list of dicts with date, open, high, low, close, volume, oldest first
    vix_closes: VIX closes for the last trading days, oldest first; the last one is the same day as the last price
    """
    df = pd.DataFrame(prices)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').tail(MIN_HISTORY).reset_index(drop=True)
    df['ticker'] = ticker
    df['sector'] = sector

    vix_closes = list(vix_closes)[-MIN_VIX_HISTORY:]
    vix = pd.DataFrame({'date': df['date'].iloc[-len(vix_closes):].values, 'close': vix_closes})

    last = add_features(df, vix).iloc[-1]
    return {**{name: float(last[name]) for name in NUMERICAL}, 'sector': sector}, last['date'].date()
