"""Send a forecast request to the running API, built from the committed data.

Usage: python predict_test.py [--url http://localhost:9696] [--ticker TSLA] [--date 2025-12-23]
       python predict_test.py --save sample_request.json   # only write the request body to a file
Needs only the Python standard library and the data/ folder.
"""
import argparse
import csv
import json
from urllib.request import Request, urlopen

PRICES = {'data/prices.csv', 'data/prices_holdout.csv'}
HISTORY_DAYS = 67
VIX_DAYS = 6


def build_request(ticker, as_of):
    """Request body with the last 67 trading days of `ticker` up to `as_of` (YYYY-MM-DD)."""
    rows = []
    for path in sorted(PRICES):
        with open(path) as f:
            rows += [r for r in csv.DictReader(f) if r['ticker'] == ticker and r['date'] <= as_of]
    if len(rows) < HISTORY_DAYS:
        raise ValueError(f'not enough data for {ticker} up to {as_of}')
    rows = sorted(rows, key=lambda r: r['date'])[-HISTORY_DAYS:]

    with open('data/vix.csv') as f:
        vix = {r['date']: float(r['close']) for r in csv.DictReader(f)}

    return {
        'ticker': ticker,
        'sector': rows[-1]['sector'],
        'prices': [{'date': r['date'], **{k: float(r[k]) for k in ['open', 'high', 'low', 'close', 'volume']}}
                   for r in rows],
        'vix': [vix[r['date']] for r in rows[-VIX_DAYS:]],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:9696')
    parser.add_argument('--ticker', default='TSLA')
    parser.add_argument('--date', default='2025-12-23')
    parser.add_argument('--save', help='write the request body to this file instead of sending it')
    args = parser.parse_args()

    body = build_request(args.ticker, args.date)
    if args.save:
        prices = ',\n'.join('    ' + json.dumps(p) for p in body['prices'])
        with open(args.save, 'w') as f:
            f.write(f'{{\n  "ticker": {json.dumps(body["ticker"])},\n  "sector": {json.dumps(body["sector"])},\n'
                    f'  "prices": [\n{prices}\n  ],\n  "vix": {json.dumps(body["vix"])}\n}}\n')
        print(f'Saved a request for {args.ticker} on {args.date} to {args.save}')
        return
    request = Request(f"{args.url.rstrip('/')}/predict", data=json.dumps(body).encode(),
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=30) as response:
        print(json.dumps(json.loads(response.read()), indent=2))


if __name__ == '__main__':
    main()
