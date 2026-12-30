"""Simple rules, logistic regression and XGBoost behind one interface."""
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from . import config as c

F = list(c.FEATURES)


class Winsor:
    """Clip each feature to limits learned from the training rows only."""

    def fit(self, X):
        X = X.replace([np.inf, -np.inf], np.nan)
        self.lo, self.hi = X.quantile(0.005), X.quantile(0.995)
        return self

    def transform(self, X):
        return X.replace([np.inf, -np.inf], np.nan).clip(self.lo, self.hi, axis=1)


class Model:
    def __init__(self, kind, **params):
        self.kind, self.params = kind, params

    def fit(self, df):
        self.w = Winsor().fit(df[F])
        X, y = self.w.transform(df[F]), df["y"].astype(int)
        if self.kind == "logit":
            self.m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                   LogisticRegression(max_iter=2000, **self.params))
        else:
            self.m = XGBClassifier(objective="binary:logistic", tree_method="hist", n_jobs=4,
                                   random_state=c.SEED, subsample=0.8, colsample_bytree=0.7,
                                   min_child_weight=10, reg_lambda=5.0, **self.params)
        self.m.fit(X, y)
        return self

    def predict(self, df):
        return self.m.predict_proba(self.w.transform(df[F]))[:, 1]


GRID = {
    "logit": [{"C": v} for v in (0.003, 0.01, 0.03, 0.1, 1.0)],
    "xgb": [{"n_estimators": n, "learning_rate": lr, "max_depth": d}
            for n, lr in ((150, 0.05), (400, 0.03)) for d in (2, 3, 4)],
}


def tune(kind, train, valid):
    """Pick settings on 2022 only, by average precision."""
    rows = []
    for p in GRID[kind]:
        m = Model(kind, **p).fit(train)
        rows.append({"model": kind, "params": p,
                     "valid_ap": average_precision_score(valid["y"], m.predict(valid))})
    best = max(rows, key=lambda r: r["valid_ap"])
    return best["params"], pd.DataFrame(rows)


def pct_rank(df, col):
    """Rank within the quarter from 0 to 1. Missing values rank in the middle."""
    return df.groupby("quarter")[col].rank(pct=True).fillna(0.5)


def rules(df):
    """Scores that need no training. The first is the baseline the models must beat."""
    loss = df.assign(total_loss=(df["htm_loss"] + df["afs_loss"]) / df["EQ"].where(df["EQ"] > 0))
    return {
        "rule_uninsured": pct_rank(df, "uninsured_share"),
        "rule_svb": (pct_rank(df, "uninsured_share") + pct_rank(loss, "total_loss")) / 2,
        "rule_volatility": pct_rank(df, "growth_vol"),
    }


class Platt:
    """Map raw scores to probabilities with a one-variable logistic fit."""

    def fit(self, p, y):
        self.m = LogisticRegression(C=1e6).fit(self._z(p), np.asarray(y).astype(int))
        return self

    @staticmethod
    def _z(p):
        p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p)).reshape(-1, 1)

    def predict(self, p):
        return self.m.predict_proba(self._z(p))[:, 1]
