"""Web API that forecasts a stock's volatility for the next 5 trading days.

Run from the project folder: uvicorn src.predict:app --host 0.0.0.0 --port 9696
Interactive docs: http://localhost:9696/docs
"""
import json
import math
import os
import pickle
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field, model_validator

from src.features import HORIZON, MIN_HISTORY, MIN_VIX_HISTORY, SECTORS, latest_features
from src.model import VolatilityModel  # noqa: F401  (needed to load model.bin)

MODEL_PATH = os.getenv('MODEL_PATH', 'model.bin')
SAMPLE_PATH = Path(os.getenv('SAMPLE_PATH', 'sample_request.json'))
WEEKS_PER_YEAR = 252 / HORIZON

with open(MODEL_PATH, 'rb') as f_in:
    model = pickle.load(f_in)

# pre-filled example for the interactive docs at /docs: a real request (Tesla, 2025-12-23)
EXAMPLES = {}
if SAMPLE_PATH.exists():
    EXAMPLES['tesla'] = {'summary': 'Tesla, 2025-12-23 (67 trading days)', 'value': json.loads(SAMPLE_PATH.read_text())}


class DailyPrice(BaseModel):
    date: date
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(gt=0)

    @model_validator(mode='after')
    def check_range(self):
        if self.high < self.low:
            raise ValueError(f'{self.date}: high is below low')
        return self


class StockHistory(BaseModel):
    ticker: str = Field(default='STOCK', max_length=10, examples=['TSLA'])
    sector: Literal[tuple(SECTORS)]
    prices: list[DailyPrice] = Field(
        min_length=MIN_HISTORY,
        description=f'Daily prices for at least the last {MIN_HISTORY} trading days, oldest first')
    vix: list[float] = Field(
        min_length=MIN_VIX_HISTORY,
        description=f'VIX closes for at least the last {MIN_VIX_HISTORY} trading days, oldest first; '
                    'the last one is for the same day as the last price')

    @model_validator(mode='after')
    def check_dates(self):
        days = [p.date for p in self.prices]
        if any(later <= earlier for earlier, later in zip(days, days[1:])):
            raise ValueError('prices must be in date order, oldest first, with no repeated dates')
        if any(v <= 0 for v in self.vix):
            raise ValueError('vix values must be positive')
        return self


class Forecast(BaseModel):
    ticker: str
    as_of: date = Field(description='Last trading day in the request; the forecast covers the next 5 trading days')
    predicted_volatility: float = Field(description='Forecast volatility for the next 5 trading days, annualized %')
    expected_weekly_move_pct: float = Field(description='Typical price move over those 5 days, in ± %')


app = FastAPI(title='Stock volatility forecast',
              description='Forecasts how much a stock will move over the next 5 trading days.')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/predict', response_model=Forecast)
def predict(history: Annotated[StockHistory, Body(openapi_examples=EXAMPLES)]):
    features, as_of = latest_features([p.model_dump() for p in history.prices], history.vix,
                                      history.sector, history.ticker)
    volatility = float(model.predict([features])[0])
    return Forecast(ticker=history.ticker, as_of=as_of,
                    predicted_volatility=round(volatility, 2),
                    expected_weekly_move_pct=round(volatility / math.sqrt(WEEKS_PER_YEAR), 2))
