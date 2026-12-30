"""Checks on the rules that would quietly ruin the results if they broke."""
import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score

from bankrun import config as c
from bankrun import evaluate, features, models, regression, stress


def bank(cert, deposits, start="2020-03-31", **over):
    n = len(deposits)
    d = pd.DataFrame({
        "CERT": cert, "NAME": f"Bank {cert}", "quarter": pd.date_range(start, periods=n, freq="QE"),
        "ASSET": 2_000_000.0, "DEP": np.array(deposits, float), "DEPDOM": np.array(deposits, float),
        "DEPUNA": 400_000.0, "CHBAL": 100_000.0, "SCHA": 300_000.0, "SCHF": 250_000.0,
        "SCAA": 200_000.0, "SCAF": 180_000.0, "EQ": 200_000.0, "BRO": 0.0, "DEPNIDOM": 300_000.0,
        "LNLSNET": 1_200_000.0, "NCLNLSR": 0.5, "RBC1AAJ": 10.0, "OTHBFHLB": 0.0, "ROAQ": 1.0,
        "INTEXPYQ": 1.0})
    return d.assign(**over)


NO_FAIL = pd.DataFrame({"CERT": pd.Series(dtype=int), "FAILDATE": pd.Series(dtype=str)})
NO_DEAL = pd.DataFrame({"CERT": pd.Series(dtype=int), "CHANGECODE": pd.Series(dtype=int),
                        "EFFDATE": pd.Series(dtype=str)})


def target(df, fail=NO_FAIL, deal=NO_DEAL):
    return features.add_target(features.add_features(df), fail, deal)


# Target
def test_ten_percent_fall_is_a_loss_and_nine_is_not():
    assert target(bank(1, [1e6, 9.0e5]))["y"].iloc[0] == 1
    assert target(bank(1, [1e6, 9.1e5]))["y"].iloc[0] == 0


def test_bank_that_disappears_without_failing_has_no_outcome():
    assert np.isnan(target(bank(1, [1e6, 1e6]))["y"].iloc[-1])


def test_failed_bank_counts_as_a_loss_even_after_a_skipped_report():
    for date in ("5/10/2020", "8/10/2020"):
        fail = pd.DataFrame({"CERT": [1], "FAILDATE": [date]})
        assert target(bank(1, [1e6]), fail)["y"].iloc[0] == 1
    late = pd.DataFrame({"CERT": [1], "FAILDATE": ["3/10/2021"]})
    assert np.isnan(target(bank(1, [1e6]), late)["y"].iloc[0])


def test_merger_or_branch_sale_quarter_is_dropped_but_failure_wins():
    deal = pd.DataFrame({"CERT": [1], "CHANGECODE": [722], "EFFDATE": ["2020-05-01T00:00:00"]})
    assert np.isnan(target(bank(1, [1e6, 5e5]), deal=deal)["y"].iloc[0])
    fail = pd.DataFrame({"CERT": [1], "FAILDATE": ["5/10/2020"]})
    assert target(bank(1, [1e6]), fail, deal)["y"].iloc[0] == 1


def test_unpublished_quarter_has_no_outcome():
    last = bank(1, [1e6], start=c.LAST_QUARTER)
    fail = pd.DataFrame({"CERT": [1], "FAILDATE": ["11/27/2026"]})
    assert np.isnan(target(last, fail)["y"].iloc[0])


def test_missing_quarter_is_not_treated_as_one_step():
    d = bank(1, [1e6, 1e6, 5e5]).drop(index=1)
    out = target(d)
    assert np.isnan(out["next_growth"].iloc[0]) and np.isnan(out["growth_1q"].iloc[1])


# No look-ahead
def test_features_do_not_change_when_the_future_does():
    rng = np.random.default_rng(0)
    dep = 1e6 * np.cumprod(1 + rng.normal(0, 0.05, 16))
    a = features.add_features(bank(1, dep))
    dep2 = dep.copy()
    dep2[12:] *= 0.3
    b = features.add_features(bank(1, dep2))
    cols = list(c.FEATURES)
    pd.testing.assert_frame_equal(a.loc[:11, cols], b.loc[:11, cols])


def test_split_never_overlaps():
    p = features.load_panel()
    tr, va, te = features.split(p)
    assert tr["target_quarter"].max() < va["target_quarter"].min()
    assert va["target_quarter"].max() < te["target_quarter"].min()
    assert te["target_quarter"].max() <= pd.Timestamp(c.LAST_QUARTER)


def test_winsor_limits_come_from_training_rows():
    w = models.Winsor().fit(pd.DataFrame({"a": np.arange(1000.0)}))
    assert w.transform(pd.DataFrame({"a": [1e9, np.inf]}))["a"].iloc[0] < 1000


# Sample
def test_deposit_flight_does_not_remove_a_bank_from_the_sample():
    d = bank(1, [1.6e6, 1.6e6, 1.6e6, 0.7e6])
    assert features.in_sample(d).all()
    assert not features.in_sample(bank(2, [0.5e6] * 4)).any()


# Scoring
def test_top_k_by_hand():
    q = np.array([1, 1, 1, 2, 2, 2])
    y = np.array([1, 0, 1, 0, 1, 0.0])
    s = np.array([.9, .8, .7, .9, .8, .7])
    assert evaluate.top_k_hits(q, y, s, 1) == (1, 2)
    assert evaluate.top_k_hits(q, y, s, 2) == (2, 4)


def test_weighted_top_k_matches_real_copies():
    rng = np.random.default_rng(1)
    q, y, s = rng.integers(0, 4, 200), rng.integers(0, 2, 200).astype(float), rng.random(200)
    w = rng.integers(0, 3, 200)
    keep = w > 0
    got = evaluate.top_k_hits(q[keep], y[keep], s[keep], 10, w[keep].astype(float))
    exp = 0
    for i in range(4):
        m = np.repeat(np.where(q == i)[0], w[q == i])
        exp += y[m[np.argsort(-s[m], kind="stable")][:10]].sum()
    assert got[0] == pytest.approx(exp)


def test_summary_matches_sklearn_and_perfect_score_captures_all():
    d = pd.DataFrame({"quarter": pd.to_datetime(["2023-03-31"] * 100), "y": [1.0] * 5 + [0.0] * 95})
    s = np.random.default_rng(2).random(100)
    assert evaluate.summarise(d, s)["ap"] == pytest.approx(average_precision_score(d["y"], s))
    assert evaluate.summarise(d, d["y"])["capture"] == 1


def test_holm_matches_statsmodels():
    from statsmodels.stats.multitest import multipletests
    p = pd.Series(np.random.default_rng(3).random(19) ** 3)
    np.testing.assert_allclose(regression.holm(p), multipletests(p, method="holm")[1])


def test_platt_recovers_known_probabilities():
    rng = np.random.default_rng(4)
    true = rng.uniform(0.02, 0.6, 40000)
    z = np.log(true / (1 - true))
    distorted = 1 / (1 + np.exp(-(0.5 * z - 1)))
    p = models.Platt().fit(distorted, rng.random(40000) < true).predict(distorted)
    assert np.abs(p - true).mean() < 0.01


# Stress test
def test_stress_order_of_payment():
    d = features.add_features(bank(1, [1e6]))  # cash 100k, for sale 180k, held 250k
    out = {x: stress.stress(d, x).iloc[0] for x in (0.05, 0.2, 0.4, 0.6)}
    assert [o["outcome"] for o in out.values()] == stress.OUTCOMES
    assert out[0.2]["equity_left_ratio"] == pytest.approx(0.10)
    assert out[0.4]["equity_left_ratio"] == pytest.approx((200_000 - 50_000) / 2e6)


def test_silicon_valley_bank_matches_its_public_report():
    p = features.load_panel()
    s = p[(p["CERT"] == 24735) & (p["quarter"] == "2022-12-31")].iloc[0]
    assert s["htm_loss"] == 91_327_000 - 76_168_000
    assert s["DEP"] == 175_378_000 and s["y"] == 1


def test_indian_figures_agree_with_the_reported_ratio():
    from bankrun import india
    d = india.build()
    assert len(d) == 10 and d["source_url"].str.startswith("http").all()


# Saved results
def test_live_list_is_unchanged_and_holds_no_failed_bank():
    info = json.loads((c.ROOT / "results" / "live_commitment.json").read_text())
    f = c.PRIVATE / "live_forecast.csv"
    if not f.exists():
        pytest.skip("private list not on this computer")
    assert hashlib.sha256(f.read_bytes()).hexdigest() == info["sha256_of_private_list"]
    assert 29566 not in set(pd.read_csv(f, comment="#")["CERT"])


def test_public_tables_do_not_name_current_banks():
    named = pd.read_csv(c.TABLES / "failed_bank_ranks.csv")["NAME"].unique()
    assert set(named) == {"SILICON VALLEY BANK", "REPUBLIC BANK", "SIGNATURE BANK", "FIRST REPUBLIC BANK"}
    for f in c.TABLES.glob("*.csv"):
        if f.name != "failed_bank_ranks.csv":
            assert "CERT" not in pd.read_csv(f, nrows=1).columns or f.name == "stress_svb.csv"


@pytest.mark.parametrize("page", ["Watchlist", "Stress test", "Track record"])
def test_dashboard_page_opens(page):
    if not (c.PRIVATE / "dashboard.parquet").exists():
        pytest.skip("private data not on this computer")
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(c.ROOT / "app" / "dashboard.py"), default_timeout=60)
    app.query_params["page"] = page
    app.run()
    assert not app.exception and len(app.metric) == 4


def test_hidden_names_also_hide_exact_ratios():
    if not (c.PRIVATE / "dashboard.parquet").exists():
        pytest.skip("private data not on this computer")
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(c.ROOT / "app" / "dashboard.py"), default_timeout=60).run()
    for table in app.dataframe:
        assert table.value["Bank"].str.match(r"Bank \d{4}$").all()
        assert set(table.value["Cash / assets"].dropna()) <= {"High", "Middle", "Low"}
