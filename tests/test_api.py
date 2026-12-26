from pathlib import Path

import pytest

if not Path('model.bin').exists():
    pytest.skip('model.bin not found; run `python -m src.train` first', allow_module_level=True)

from fastapi.testclient import TestClient

from predict_test import build_request
from src.predict import app

client = TestClient(app)
REQUEST = build_request('TSLA', '2025-12-23')


def test_health():
    assert client.get('/health').json() == {'status': 'ok'}


def test_predict():
    response = client.post('/predict', json=REQUEST)
    assert response.status_code == 200
    body = response.json()
    assert body['ticker'] == 'TSLA'
    assert body['as_of'] == '2025-12-23'
    assert 15 < body['predicted_volatility'] < 50
    assert body['expected_weekly_move_pct'] == pytest.approx(body['predicted_volatility'] / (252 / 5) ** 0.5, abs=0.01)


def test_predict_unseen_stock():
    response = client.post('/predict', json=build_request('COST', '2025-12-23'))
    assert response.status_code == 200


def test_longer_history_gives_same_forecast():
    """Only the last 67 days matter; extra older history is ignored."""
    longer = build_request('TSLA', '2025-12-23')
    longer['prices'] = [{**p, 'date': f'2025-01-{i + 1:02d}'} for i, p in enumerate(longer['prices'][:5])] + longer['prices']
    short = client.post('/predict', json=REQUEST).json()
    assert client.post('/predict', json=longer).json()['predicted_volatility'] == short['predicted_volatility']


@pytest.mark.parametrize('change, reason', [
    (lambda r: r.update(sector='Crypto'), 'unknown sector'),
    (lambda r: r.update(prices=r['prices'][-30:]), 'too little history'),
    (lambda r: r.update(vix=r['vix'][-3:]), 'too few VIX values'),
    (lambda r: r['prices'].reverse(), 'dates not in order'),
    (lambda r: r['prices'][-1].update(high=1.0), 'high below low'),
    (lambda r: r['prices'][-1].update(close=-5), 'negative price'),
])
def test_invalid_requests_are_rejected(change, reason):
    bad = build_request('TSLA', '2025-12-23')
    change(bad)
    assert client.post('/predict', json=bad).status_code == 422, reason


def test_sample_request_file_is_up_to_date():
    """sample_request.json (used by /docs and curl) is the same request predict_test.py builds."""
    import json
    with open('sample_request.json') as f:
        assert json.load(f) == REQUEST
