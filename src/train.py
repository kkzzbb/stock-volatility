"""Train the final volatility model and save it to model.bin.

Run from the project folder: python -m src.train

1. Checks the setup: trains on 2015-2023 and evaluates on 2024-2025 (should match section 6 of the notebook).
2. Trains the final model on all data (2015-2025) and saves it for serving.
"""
import argparse
import pickle

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from src.features import CATEGORICAL, HORIZON, NUMERICAL, TARGET, load_dataset
from src.model import VolatilityModel

TEST_START = pd.Timestamp('2024-01-01')


def to_records(df):
    return df[NUMERICAL + CATEGORICAL].to_dict(orient='records')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='model.bin')
    args = parser.parse_args()

    df = load_dataset()
    print(f'Rows: {len(df)} | {df.date.min():%Y-%m-%d} to {df.date.max():%Y-%m-%d} | {df.ticker.nunique()} stocks')

    # 1. check: train before 2024 (with the 5-day gap), evaluate on 2024-2025
    dates = np.sort(df.date.unique())
    train_end = dates[np.searchsorted(dates, TEST_START) - HORIZON - 1]
    df_train, df_test = df[df.date <= train_end], df[df.date >= TEST_START]
    check = VolatilityModel().fit(to_records(df_train), df_train[TARGET].values)
    test_mae = mean_absolute_error(df_test[TARGET], check.predict(to_records(df_test)))
    baseline_mae = mean_absolute_error(df_test[TARGET], df_test.rv_5)
    print(f'Check on 2024-2025: test MAE {test_mae:.3f} (baseline "last week": {baseline_mae:.3f})')

    # 2. final model on all data
    model = VolatilityModel().fit(to_records(df), df[TARGET].values)
    with open(args.output, 'wb') as f_out:
        pickle.dump(model, f_out)
    print(f'Final model trained on {len(df)} rows, saved to {args.output}')


if __name__ == '__main__':
    main()
