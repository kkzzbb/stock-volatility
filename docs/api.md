# API reference

The service forecasts a stock's volatility for the next 5 trading days.
Start it with Docker or uvicorn (see the [README](../README.md)); it listens on port 9696.

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | returns `{"status": "ok"}` |
| `POST /predict` | the forecast |
| `GET /docs` | interactive documentation; the Tesla example request is pre-filled |

## `POST /predict`

**Request**

```json
{
  "ticker": "TSLA",
  "sector": "Consumer Discretionary",
  "prices": [
    {"date": "2025-09-19", "open": 421.82, "high": 429.47, "low": 421.72, "close": 426.07, "volume": 93131000},
    "... at least 67 trading days, oldest first ..."
  ],
  "vix": [16.48, 17.62, 16.87, 14.91, 14.08, 14.00]
}
```

| Field | Required | Description |
|---|---|---|
| `ticker` | no | Label echoed in the response (max 10 characters). The model does not use it, so any stock works. |
| `sector` | yes | One of `Communication Services`, `Consumer Discretionary`, `Consumer Staples`, `Energy`, `Financials`, `Health Care`, `Industrials`, `Materials`, `Real Estate`, `Technology`, `Utilities` |
| `prices` | yes | Daily `date`, `open`, `high`, `low`, `close`, `volume` for at least the last 67 trading days, oldest first. Only the last 67 are used. |
| `vix` | yes | At least the last 6 daily closes of the VIX index, oldest first. The last one is for the same day as the last price. |

A complete real request is in [`sample_request.json`](../sample_request.json).
To build one for another stock or date from the committed data: `python predict_test.py --ticker KO --date 2024-08-05 --save my_request.json`.

**Response**

```json
{"ticker": "TSLA", "as_of": "2025-12-23", "predicted_volatility": 27.92, "expected_weekly_move_pct": 3.93}
```

| Field | Description |
|---|---|
| `as_of` | Date of the last price in the request. The forecast covers the 5 trading days after it. |
| `predicted_volatility` | Forecast volatility for those 5 days, annualized %. A typical large US stock is around 20-30. |
| `expected_weekly_move_pct` | Typical price move over the 5 days, in ± % (`predicted_volatility / 7.1`) |

**Validation:** these requests are rejected with HTTP 422 and an explanation:

- unknown sector
- fewer than 67 prices or fewer than 6 VIX values
- dates not in order, or repeated
- high below low on any day
- zero or negative prices, volume or VIX values

## Where the data comes from in real use

The prices and the VIX are public daily data, available from any market data provider. For example, with the `yfinance` library:

```python
import yfinance as yf
prices = yf.download('TSLA', period='6mo', auto_adjust=True)   # use the last 67 rows
vix = yf.download('^VIX', period='1mo')['Close']                # use the last 6 values
```
