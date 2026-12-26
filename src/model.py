"""The selected model (section 5.2 and 6 of notebook.ipynb), in its own module so model.bin can be loaded by src/predict.py."""
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from src.features import LOG_FEATURES

# From section 5.2 of notebook.ipynb. Update if a re-run of the notebook selects a different value.
ALPHA = 0.01


class VolatilityModel:
    """DictVectorizer -> log of volatility features -> StandardScaler -> Ridge on log(target)."""

    def __init__(self, alpha=ALPHA):
        self.alpha = alpha

    def _matrix(self, records):
        X = self.dv.transform(records)
        X[:, self.log_idx] = np.log(X[:, self.log_idx] + 0.1)
        return X

    def fit(self, records, y):
        self.dv = DictVectorizer(sparse=False).fit(records)
        names = list(self.dv.get_feature_names_out())
        self.log_idx = [names.index(f) for f in LOG_FEATURES]
        X = self._matrix(records)
        self.scaler = StandardScaler().fit(X)
        self.ridge = Ridge(alpha=self.alpha).fit(self.scaler.transform(X), np.log(y))
        return self

    def predict(self, records):
        return np.exp(self.ridge.predict(self.scaler.transform(self._matrix(records))))
