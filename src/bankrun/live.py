"""Lock a forecast before the answer exists, then score it once it does.

lock():  called by scripts/run_all.py
score(): python -m bankrun.live score   (works once the FDIC publishes the target quarter)

The named list stays in private/. Only its SHA-256 fingerprint is meant to be published: it
shows the list has not changed since, without naming any bank. A random salt inside the file
stops anyone from guessing the list and checking the guess against the fingerprint.
"""
import hashlib
import json
import secrets
import sys
from datetime import datetime, timezone

import pandas as pd

from . import config as c
from .download import _get
from .features import DEAL_CODES

LIST = c.PRIVATE / "live_forecast.csv"
COMMIT = c.ROOT / "results" / "live_commitment.json"


def published(quarter):
    text = _get(f"{c.API}/financials?filters=REPDTE:{quarter:%Y%m%d}&fields=CERT&limit=1&format=json")
    return json.loads(text)["meta"]["total"]


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lock(forecast, target, model_name):
    if COMMIT.exists():
        print("a forecast is already locked; not replaced")
        return json.loads(COMMIT.read_text())
    n = published(target)
    if n:
        raise RuntimeError(f"{n} reports for {target:%Y-%m-%d} are already public")
    c.PRIVATE.mkdir(exist_ok=True)
    out = forecast.sort_values("prob", ascending=False).reset_index(drop=True)
    out.insert(0, "rank", out.index + 1)
    text = f"# salt {secrets.token_hex(16)}\n" + out.to_csv(index=False, lineterminator="\n")
    LIST.write_bytes(text.encode())
    info = {
        "sha256_of_private_list": fingerprint(LIST),
        "locked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "data_quarter": f"{c.LAST_QUARTER}", "target_quarter": f"{target:%Y-%m-%d}",
        "reports_public_for_target_when_locked": n, "model": model_name, "banks": len(out),
        "expected_large_losses": round(float(out["prob"].sum()), 1),
        "expected_in_top_50": round(float(out["prob"].head(c.TOP_K).sum()), 1),
        "scoring_rule": ("Large loss = deposits down 10% or more, or failure, by the target quarter. "
                         "Banks with a merger or branch sale in the quarter are dropped. Score = "
                         "large losses in the top 50, against ranking by uninsured share."),
    }
    COMMIT.write_text(json.dumps(info, indent=2))
    return info


def score():
    info = json.loads(COMMIT.read_text())
    assert fingerprint(LIST) == info["sha256_of_private_list"], "the list changed after locking"
    target = pd.Timestamp(info["target_quarter"])
    if not published(target):
        print(f"The FDIC has not published {target:%d %B %Y} yet. Try again later.")
        return None
    import io
    now = pd.read_csv(io.StringIO(_get(
        f"{c.API}/financials?filters=REPDTE:{target:%Y%m%d}&fields=CERT,DEP&limit=10000&format=csv")))
    fail = pd.read_csv(io.StringIO(_get(
        f"{c.API}/failures?filters=FAILYR:{target.year}&fields=CERT,FAILDATE&limit=500&format=csv")))
    deals = pd.read_csv(io.StringIO(_get(
        f"{c.API}/history?filters=EFFDATE:[{info['data_quarter']} TO {info['target_quarter']}]"
        f" AND CHANGECODE:({' OR '.join(map(str, DEAL_CODES))})&fields=CERT&limit=10000&format=csv")))
    f = pd.read_csv(LIST, comment="#").merge(now[["CERT", "DEP"]], on="CERT", how="left",
                                             suffixes=("", "_next"))
    when = pd.to_datetime(fail["FAILDATE"])
    failed = f["CERT"].isin(fail.loc[(when > info["data_quarter"]) & (when <= target), "CERT"])
    f = f[(f["DEP_next"].notna() & ~f["CERT"].isin(deals["CERT"])) | failed]
    y = (f["DEP_next"] / f["DEP"] - 1 <= -c.OUTFLOW) | failed.reindex(f.index)
    out = {"banks_scored": len(f), "large_losses": int(y.sum()),
           "found_in_model_top_50": int(y[f["prob"].nlargest(c.TOP_K).index].sum()),
           "found_in_uninsured_top_50": int(y[f["uninsured_share"].nlargest(c.TOP_K).index].sum())}
    (c.ROOT / "results" / "live_score.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["score"]:
        score()
    else:
        print("Use: python -m bankrun.live score   (locking is done by scripts/run_all.py)")
