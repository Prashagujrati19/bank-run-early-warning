"""Rebuild every result from the raw data. Run:  python scripts/run_all.py [--skip-download] [--no-lock]"""
import json
import sys
import time

import numpy as np
import pandas as pd
import shap

from bankrun import config as c
from bankrun import (download, evaluate, features, india, live, models, plots, regression,
                     stress)

t0 = time.time()


def say(msg):
    print(f"[{time.time() - t0:5.0f}s] {msg}", flush=True)


def save(df, name, **kw):
    df.to_csv(c.TABLES / f"{name}.csv", index=False, **kw)


def main():
    c.TABLES.mkdir(parents=True, exist_ok=True)
    if "--skip-download" not in sys.argv:
        download.main()
    panel = features.build()
    train, valid, test = features.split(panel)
    say("panel ready")

    # 1. Tune on 2022, then freeze
    best, grids = {}, []
    for kind in ("logit", "xgb"):
        best[kind], g = models.tune(kind, train, valid)
        grids.append(g)
    grid = pd.concat(grids)
    save(grid, "tuning")
    chosen = grid.iloc[int(grid["valid_ap"].to_numpy().argmax())]
    chosen_kind = chosen["model"]
    say(f"chosen on 2022 data: {chosen_kind} {best[chosen_kind]}")

    # 2. Frozen test: trained to 2021, never updated
    frozen, calib = {}, {}
    scores = dict(models.rules(test))
    for kind in ("logit", "xgb"):
        frozen[kind] = models.Model(kind, **best[kind]).fit(train)
        calib[kind] = models.Platt().fit(frozen[kind].predict(valid), valid["y"])
        scores[f"{kind}_frozen"] = frozen[kind].predict(test)

    # 3. Walk-forward: refit each quarter on outcomes already known by then
    lab = panel[panel["y"].notna()]
    wf = {k: pd.Series(np.nan, index=test.index) for k in ("logit", "xgb")}
    for q in sorted(test["quarter"].unique()):
        known = lab[lab["target_quarter"] <= q]
        now = test[test["quarter"] == q]
        for kind in wf:
            wf[kind].loc[now.index] = models.Model(kind, **best[kind]).fit(known).predict(now)
    for kind in wf:
        scores[f"{kind}_rolling"] = wf[kind].to_numpy()
    say("models scored")

    result = evaluate.bootstrap(test, scores, "rule_uninsured")
    save(result, "test_results")
    save(evaluate.capture_curve(test, scores), "capture_curve")
    crisis = test[test["target_quarter"] == "2023-03-31"]
    after = test[test["target_quarter"] > "2023-03-31"]
    for name, part in (("crisis_quarter", crisis), ("after_crisis", after)):
        idx = test.index.get_indexer(part.index)
        save(pd.DataFrame([{"score": n, **evaluate.summarise(part, np.asarray(s)[idx])}
                           for n, s in scores.items()]), f"test_{name}")

    # Is the model finding surprises, or banks whose deposits always swing?
    rows = []
    quarter = test["quarter"].astype("int64").to_numpy()
    repeat = (test["worst_q"] <= -c.OUTFLOW).to_numpy()
    for n in ("rule_uninsured", "rule_svb", "rule_volatility", "logit_frozen", "xgb_frozen"):
        for kind, mask in (("Repeat", repeat), ("First in two years", ~repeat)):
            y = test["y"].to_numpy(float) * mask
            hits, _ = evaluate.top_k_hits(quarter, y, np.asarray(scores[n], float))
            rows.append({"score": n, "kind": kind, "losses": int(y.sum()), "found": int(hits),
                         "capture": hits / y.sum()})
    save(pd.DataFrame(rows), "new_vs_repeat")

    # Where the failed banks ranked before they failed
    out = test[["CERT", "NAME", "quarter", "target_quarter", "y", "failed", "next_growth",
                "uninsured_share", "htm_loss_eq"]].copy()
    for n, s in scores.items():
        out[n] = np.asarray(s)
        out[f"{n}_rank"] = out.groupby("quarter")[n].rank(ascending=False, method="first")
    out.to_parquet(c.PROCESSED / "test_scores.parquet")
    size = test.groupby("quarter").size().rename("banks")
    named = out[(out["failed"] == 1) | ((out["CERT"] == 59017) & (out["y"] == 1))]
    save(named.join(size, on="quarter"), "failed_bank_ranks")

    # 4. Calibration of the chosen model
    p_frozen = calib[chosen_kind].predict(scores[f"{chosen_kind}_frozen"])
    p_roll = scores[f"{chosen_kind}_rolling"]
    cal = []
    for n, p in (("Frozen in 2021", p_frozen), ("Updated each quarter", p_roll)):
        cal.append(evaluate.calibration_table(test["y"], p).assign(version=n))
    save(pd.concat(cal), "calibration")
    say("evaluation done")

    # 5. Statistics
    reg = regression.panel_regression(panel)
    save(reg, "regression")

    # 6. Stress test
    save(stress.stress_table(panel), "stress_by_quarter")
    svb = panel[(panel["CERT"] == 24735) & (panel["quarter"] == "2022-12-31")]
    levels = np.arange(0.05, 0.51, 0.01)
    save(pd.concat([stress.stress(svb, x) for x in levels]), "stress_svb")

    # The stress test as a screen: banks left with thin equity if 30% of deposits went
    rows = []
    fail_at = panel["FAILDATE"]
    for q in sorted(test["quarter"].unique()):
        now = panel[(panel["quarter"] == q) & ~(fail_at <= q)]
        weak = now[stress.stress(now, 0.30)["weak"]]
        later = lambda d: d["FAILDATE"].between(q, q + pd.Timedelta(days=365)).sum()  # noqa: E731
        rows.append({"quarter": q, "banks": len(now), "flagged": len(weak),
                     "fail_within_a_year": int(later(now)), "flagged_and_failed": int(later(weak)),
                     "failed_names": "; ".join(weak.loc[weak["FAILDATE"].between(
                         q, q + pd.Timedelta(days=365)), "NAME"])})
    save(pd.DataFrame(rows), "stress_screen")

    # 7. Explain the chosen model, refitted on everything known
    final = models.Model(chosen_kind, **best[chosen_kind]).fit(lab)
    latest = panel[(panel["quarter"] == c.LAST_QUARTER) & panel["FAILDATE"].isna()].copy()
    xgb = models.Model("xgb", **best["xgb"]).fit(lab)
    sample = lab.sample(5000, random_state=c.SEED)
    sv = shap.TreeExplainer(xgb.m).shap_values(xgb.w.transform(sample[models.F]))
    save(pd.DataFrame({"feature": models.F, "mean_abs_shap": np.abs(sv).mean(0)})
         .sort_values("mean_abs_shap", ascending=False), "shap_importance")
    np.savez_compressed(c.PROCESSED / "shap.npz", values=sv,
                        x=xgb.w.transform(sample[models.F]).to_numpy(float))

    # 8. Live forecast, locked before the answer is published
    platt = models.Platt().fit(p_roll, test["y"])
    latest["prob"] = platt.predict(final.predict(latest))
    latest["breaking_point"] = stress.breaking_point(latest)
    keep = ["CERT", "NAME", "STNAME", "ASSET", "DEP", "prob", "breaking_point", *models.F]
    forecast = latest[keep]
    info = {"note": "not locked"} if "--no-lock" in sys.argv else live.lock(forecast, pd.Timestamp(c.LAST_QUARTER) + pd.offsets.QuarterEnd(1),
                     f"{chosen_kind} {best[chosen_kind]}")
    c.PRIVATE.mkdir(exist_ok=True)
    s_now = {x: stress.stress(latest, x) for x in stress.LEVELS}
    dash = latest[keep + ["EQ", "CHBAL", "SCAF", "SCHF", "htm_loss"]].copy()
    for x, s in s_now.items():
        dash[f"stress_{int(x * 100)}"] = s["outcome"]
    dash.to_parquet(c.PRIVATE / "dashboard.parquet")

    summary = {
        "panel_rows": len(panel), "panel_banks": int(panel["CERT"].nunique()),
        "labelled": len(lab), "large_losses": int(lab["y"].sum()),
        "base_rate": float(lab["y"].mean()),
        "split": {n: {"rows": len(d), "losses": int(d["y"].sum())}
                  for n, d in (("train", train), ("valid", valid), ("test", test))},
        "test_quarters": int(test["quarter"].nunique()),
        "best_params": best, "chosen_on_2022": chosen_kind,
        "calibration": {"frozen": evaluate.calibration_summary(test["y"], p_frozen),
                        "rolling": evaluate.calibration_summary(test["y"], p_roll)},
        "live": {k: v for k, v in info.items() if k != "scoring_rule"},
        "latest_banks": len(latest),
    }
    (c.ROOT / "results" / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    india.build()
    plots.main()
    say("finished")


if __name__ == "__main__":
    main()
