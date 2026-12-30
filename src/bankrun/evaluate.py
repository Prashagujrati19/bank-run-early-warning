"""Score rankings the way a risk team would use them, with uncertainty."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from . import config as c


def top_k_hits(quarter, y, score, k=c.TOP_K, weight=None):
    """Large losses found when the k highest-scored banks are reviewed in every quarter."""
    w = np.ones(len(y)) if weight is None else weight
    order = np.lexsort((-score, quarter))
    q, yy, ww = quarter[order], y[order], w[order]
    start = np.r_[True, q[1:] != q[:-1]]
    cum = np.cumsum(ww)
    before = np.maximum.accumulate(np.where(start, cum - ww, 0))
    taken = np.clip(k - (cum - ww - before), 0, ww)  # a bank drawn twice uses two slots
    return float((taken * yy).sum()), float(taken.sum())


def summarise(df, score, k=c.TOP_K, weight=None):
    q = df["quarter"].astype("int64").to_numpy()
    y, s = df["y"].to_numpy(float), np.asarray(score, float)
    w = np.ones(len(y)) if weight is None else weight
    hits, reviewed = top_k_hits(q, y, s, k, w)
    return {
        "capture": hits / (w * y).sum(),
        "precision": hits / reviewed,
        "ap": average_precision_score(y, s, sample_weight=w),
        "auc": roc_auc_score(y, s, sample_weight=w),
    }


def bootstrap(df, scores, reference, reps=500, k=c.TOP_K):
    """Resample whole banks, so that one bank's many quarters are not counted as independent.

    Returns point estimates with 95% ranges, and paired differences from the reference score.
    """
    rng = np.random.default_rng(c.SEED)
    codes, banks = pd.factorize(df["CERT"])
    draws = {n: [] for n in scores}
    for _ in range(reps):
        w = np.bincount(rng.integers(0, len(banks), len(banks)), minlength=len(banks))[codes]
        keep = w > 0
        d, ww = df[keep], w[keep].astype(float)
        for n, s in scores.items():
            draws[n].append(summarise(d, np.asarray(s)[keep], k, ww))
    rows = []
    ref = pd.DataFrame(draws[reference])
    for n, s in scores.items():
        b, point = pd.DataFrame(draws[n]), summarise(df, s, k)
        diff = b["capture"] - ref["capture"]
        row = {"score": n}
        for m, v in point.items():
            row[m] = v
            row[f"{m}_lo"], row[f"{m}_hi"] = b[m].quantile([0.025, 0.975])
        row["gain"] = point["capture"] - summarise(df, scores[reference], k)["capture"]
        row["gain_lo"], row["gain_hi"] = diff.quantile([0.025, 0.975])
        rows.append(row)
    return pd.DataFrame(rows)


def capture_curve(df, scores, ks=range(10, 310, 10)):
    q = df["quarter"].astype("int64").to_numpy()
    y = df["y"].to_numpy(float)
    return pd.DataFrame([{"score": n, "k": k,
                          "capture": top_k_hits(q, y, np.asarray(s, float), k)[0] / y.sum()}
                         for n, s in scores.items() for k in ks])


def calibration_table(y, p, bins=10):
    d = pd.DataFrame({"y": np.asarray(y, float), "p": np.asarray(p, float)})
    d["bin"] = pd.qcut(d["p"].rank(method="first"), bins, labels=False)
    t = d.groupby("bin").agg(predicted=("p", "mean"), observed=("y", "mean"), n=("y", "size"))
    z = 1.96
    c_ = t["observed"] * t["n"]
    centre = (c_ + z**2 / 2) / (t["n"] + z**2)
    half = z / (t["n"] + z**2) * np.sqrt(c_ * (t["n"] - c_) / t["n"] + z**2 / 4)
    t["lo"], t["hi"] = (centre - half).clip(lower=0), centre + half  # Wilson interval
    return t.reset_index()


def calibration_summary(y, p):
    t = calibration_table(y, p)
    base = np.full(len(y), np.mean(y))
    return {"mean_predicted": float(np.mean(p)), "observed_rate": float(np.mean(y)),
            "ece": float((t["n"] * (t["predicted"] - t["observed"]).abs()).sum() / t["n"].sum()),
            "brier": float(brier_score_loss(y, p)),
            "brier_base_rate": float(brier_score_loss(y, base))}
