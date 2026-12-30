"""Which warning signs go with later deposit losses, comparing banks within the same quarter."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from .models import F, Winsor

PERIODS = {
    "2015-2021": ("2015-01-01", "2021-12-31"),
    "2022-2023": ("2022-01-01", "2023-12-31"),
    "2024-2026": ("2024-01-01", "2026-12-31"),
}


def panel_regression(df):
    """Linear probability model with quarter effects and errors clustered by bank.

    Coefficients are the change in the chance of a large loss, in percentage points, for a
    one standard deviation rise in the warning sign. They are associations, not causes.
    """
    d = df[df["y"].notna()].copy()
    X = Winsor().fit(d[F]).transform(d[F])
    X = X.fillna(X.median())
    X = (X - X.mean()) / X.std()
    rows = []
    for name, (a, b) in PERIODS.items():
        m = d["target_quarter"].between(a, b)
        q = d.loc[m, "quarter"]
        Xm = X[m] - X[m].groupby(q).transform("mean")
        y = d.loc[m, "y"] * 100
        y = y - y.groupby(q).transform("mean")
        fit = sm.OLS(y, Xm).fit(cov_type="cluster", cov_kwds={"groups": d.loc[m, "CERT"]})
        ci = fit.conf_int()
        rows.append(pd.DataFrame({"period": name, "feature": F, "coef": fit.params.values,
                                  "lo": ci[0].values, "hi": ci[1].values,
                                  "p": fit.pvalues.values, "n": int(m.sum())}))
    out = pd.concat(rows, ignore_index=True)
    # Holm correction within each period: 19 signs are tested at once
    out["p_holm"] = out.groupby("period")["p"].transform(holm)
    return out


def holm(p):
    order = np.argsort(p.to_numpy())
    m = len(p)
    adj = np.maximum.accumulate((m - np.arange(m)) * p.to_numpy()[order])
    out = np.empty(m)
    out[order] = np.minimum(adj, 1)
    return pd.Series(out, index=p.index)
