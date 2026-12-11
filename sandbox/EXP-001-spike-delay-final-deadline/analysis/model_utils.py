"""Shared model classes. Kept in their own module so saved .joblib models can be loaded by any script."""
import numpy as np
import pandas as pd


class GroupQuantile:
    """Empirical quantile of a target within each group (falls back to the overall quantile)."""
    def __init__(self, cols, q):
        self.cols, self.q = cols, q

    def fit(self, X, y):
        self.table_ = pd.Series(y, index=X.index).groupby([X[c] for c in self.cols]).quantile(self.q)
        self.overall_ = np.quantile(y, self.q)
        return self

    def known(self, X):
        """True where the row's group was seen in training (prediction is not a fallback)."""
        keys = pd.MultiIndex.from_frame(X[self.cols]) if len(self.cols) > 1 else X[self.cols[0]]
        return self.table_.reindex(keys).notna().values

    def predict(self, X):
        keys = pd.MultiIndex.from_frame(X[self.cols]) if len(self.cols) > 1 else X[self.cols[0]]
        return self.table_.reindex(keys).fillna(self.overall_).values
