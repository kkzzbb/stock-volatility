import numpy as np
import pandas as pd
import pytest

from predict_test import build_request
from src.features import NUMERICAL, latest_features, load_dataset


@pytest.fixture(scope='module')
def dataset():
    return load_dataset()


@pytest.mark.parametrize('ticker, as_of', [('TSLA', '2025-12-23'), ('KO', '2020-03-16'), ('JPM', '2016-06-24')])
def test_serving_features_match_training_features(dataset, ticker, as_of):
    """The API computes features from a 67-day request exactly as training did from the full history."""
    body = build_request(ticker, as_of)
    features, day = latest_features(body['prices'], body['vix'], body['sector'], ticker)

    row = dataset[(dataset.ticker == ticker) & (dataset.date == pd.Timestamp(as_of))].iloc[0]
    assert str(day) == as_of
    assert features['sector'] == row.sector
    for name in NUMERICAL:
        assert features[name] == pytest.approx(row[name], rel=1e-9), name


def test_target_uses_next_five_days_only(dataset):
    aapl = dataset[dataset.ticker == 'AAPL'].reset_index(drop=True)
    prices = pd.read_csv('data/prices.csv', parse_dates=['date'])
    closes = prices[prices.ticker == 'AAPL'].set_index('date').close
    day = aapl.date[100]
    position = closes.index.get_loc(day)
    future = closes.iloc[position:position + 6]
    returns = np.log(future / future.shift(1)).dropna()  # the 5 returns after `day`
    expected = np.sqrt((returns ** 2).mean()) * np.sqrt(252) * 100
    assert aapl.target[100] == pytest.approx(expected, rel=1e-9)
