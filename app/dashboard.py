"""Dashboard. Run:  streamlit run app/dashboard.py"""
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bankrun import config as c
from bankrun import stress

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b8b8b8"
RAMP = ["#b6d5f8", "#6aabf1", "#2370cd", "#0e3d7e"]
PAGES = ["Watchlist", "Stress test", "Track record"]

st.set_page_config(page_title="Bank run early warning", layout="wide")
st.markdown("<style>.block-container{padding-top:1.6rem;max-width:1250px}</style>",
            unsafe_allow_html=True)


@st.cache_data
def load():
    d = pd.read_parquet(c.PRIVATE / "dashboard.parquet").sort_values("prob", ascending=False)
    d = d.reset_index(drop=True)
    d["quarter"] = pd.Timestamp(c.LAST_QUARTER)
    d["rank"] = d.index + 1
    d["code"] = [f"Bank {i:04d}" for i in d["rank"]]
    return d


@st.cache_data
def table(name):
    return pd.read_csv(c.TABLES / f"{name}.csv")


def thirds(s):
    r = s.rank(pct=True)
    return pd.cut(r, [0, 1 / 3, 2 / 3, 1], labels=["Low", "Middle", "High"]).astype(object)


def style(fig, height=360, **kw):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white",
                      font=dict(color="#191919"), title_font_size=16, **kw)
    fig.update_xaxes(gridcolor="#e6e6e6", zeroline=False)
    fig.update_yaxes(gridcolor="#e6e6e6", zeroline=False)
    return fig


d = load()
info = json.loads((c.ROOT / "results" / "summary.json").read_text())
st.title("Bank run early warning")
st.caption(f"{len(d):,} US banks over $1 billion. Data: FDIC reports for 30 September 2026. "
           "Forecast: deposits down 10% or more, or failure, by 31 December 2026.")

start = st.query_params.get("page", PAGES[0])
page = st.segmented_control("Page", PAGES, default=start if start in PAGES else PAGES[0],
                            label_visibility="collapsed") or PAGES[0]

if page == "Watchlist":
    left, mid, right = st.columns([1.2, 1.4, 1.4])
    k = left.slider("Banks to review", 10, 200, 50, 10)
    low, high = mid.select_slider("Bank size", ["$1bn", "$10bn", "$100bn", "Any"], ("$1bn", "Any"))
    show = right.toggle("Show bank names (private use only)", False)
    size = {"$1bn": 1e6, "$10bn": 1e7, "$100bn": 1e8, "Any": float("inf")}
    v = d[d["ASSET"].between(size[low], size[high])].copy()
    weak = stress.stress(v, 0.30)["weak"]
    a, b, e, f = st.columns(4)
    a.metric("Banks in view", f"{len(v):,}")
    b.metric("Expected large losses", f"{v['prob'].sum():.0f}")
    e.metric(f"Expected in the top {min(k, len(v))}", f"{v['prob'].head(k).sum():.1f}")
    f.metric("Thin equity after a 30% run", int(weak.sum()))
    tab1, tab2 = st.tabs(["List 1: likely to lose deposits", "List 2: could not absorb a run"])
    cols = {"rank": "Rank", "who": "Bank", "prob": "Chance of large loss",
            "uninsured_share": "Uninsured deposits", "htm_loss_eq": "Hidden loss / equity",
            "cash_ratio": "Cash / assets", "growth_vol": "Deposit volatility",
            "worst_q": "Worst quarter, 2 years", "breaking_point": "Can pay before held bonds"}
    v["who"] = v["NAME"].str.title() if show else v["code"]
    signs = [x for x in cols if x not in ("rank", "who", "prob")]
    if show:
        fmt = {cols[x]: "{:.1%}" for x in ["prob", *signs]}
    else:
        # Exact ratios could be matched to a bank in the FDIC data, so show thirds instead
        for x in signs:
            v[x] = thirds(d[x]).reindex(v.index)
        fmt = {cols["prob"]: "{:.0%}"}
    for tab, data in ((tab1, v.head(k)), (tab2, v[weak])):
        with tab:
            if tab is tab2:
                st.caption("If 30% of deposits left, these banks would have to sell bonds held to "
                           "maturity, and the loss would leave equity under 4% of assets.")
            st.dataframe(data[list(cols)].rename(columns=cols).style.format(fmt, na_rep="not reported"),
                         hide_index=True, width="stretch", height=430 if tab is tab1 else "auto")
    st.caption("These lists show vulnerability. They do not say that any bank will fail."
               + ("" if show else " High, middle and low compare each bank with all others."))

elif page == "Stress test":
    x = st.slider("Share of deposits that leaves at once", 5, 60, 30, 5, format="%d%%") / 100
    s = stress.stress(d, x)
    share = s["outcome"].value_counts(normalize=True).reindex(stress.OUTCOMES).fillna(0)
    for col, (o, val) in zip(st.columns(4), share.items()):
        col.metric(o, f"{val:.0%}", f"{(s['outcome'] == o).sum():,} banks", delta_color="off",
                   delta_arrow="off")
    levels = [i / 100 for i in range(5, 65, 5)]
    mix = pd.DataFrame([stress.stress(d, i)["outcome"].value_counts(normalize=True)
                        .reindex(stress.OUTCOMES).fillna(0) for i in levels], index=levels)
    fig = go.Figure([go.Bar(x=mix.index, y=mix[o], name=o, marker_color=col,
                            marker_line=dict(color="white", width=1.5),
                            hovertemplate="%{y:.0%} of banks<extra>" + o + "</extra>")
                     for o, col in zip(stress.OUTCOMES, RAMP)])
    style(fig, 400, barmode="stack", title="How banks would pay, by size of the run",
          legend=dict(orientation="h", y=-0.2), hovermode="x unified")
    fig.update_xaxes(tickformat=".0%", title="Share of deposits withdrawn", dtick=0.05)
    fig.update_yaxes(tickformat=".0%")
    fig.add_vline(x=x, line_dash="dash", line_color="#191919")
    st.plotly_chart(fig, width="stretch")
    st.caption("Assumes no borrowing or central bank support, and that pledged bonds can be sold.")

else:
    r = table("test_results").set_index("score")
    m, u = r.loc["xgb_frozen"], r.loc["rule_uninsured"]
    a, b, e, f = st.columns(4)
    a.metric("Losses found, model", f"{m['capture']:.0%}")
    b.metric("Losses found, simple rule", f"{u['capture']:.0%}")
    e.metric("Model's lead", f"{m['gain'] * 100:.0f} points",
             f"95% range {m['gain_lo'] * 100:.0f} to {m['gain_hi'] * 100:.0f}", delta_color="off",
             delta_arrow="off")
    f.metric("Test quarters", info["test_quarters"])
    left, right = st.columns(2)
    cc = table("capture_curve")
    fig = go.Figure()
    for n, label, col in (("xgb_frozen", "XGBoost", BLUE), ("rule_uninsured", "Most uninsured deposits", ORANGE)):
        z = cc[cc["score"] == n]
        fig.add_scatter(x=z["k"], y=z["capture"], name=label, line=dict(color=col, width=2),
                        hovertemplate="%{y:.0%}")
    style(fig, title="Large losses found, by banks reviewed", hovermode="x unified",
          legend=dict(orientation="h", y=-0.2))
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    left.plotly_chart(fig, width="stretch")
    n = table("new_vs_repeat")
    fig = go.Figure()
    for s_, label, col in (("xgb_frozen", "XGBoost", BLUE), ("rule_uninsured", "Most uninsured deposits", ORANGE)):
        z = n[n["score"] == s_]
        fig.add_bar(x=z["kind"], y=z["capture"], name=label, marker_color=col,
                    text=z["capture"].map("{:.0%}".format), textposition="outside")
    style(fig, title="Repeat losses against first-time losses", legend=dict(orientation="h", y=-0.2))
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    right.plotly_chart(fig, width="stretch")
    fr = table("failed_bank_ranks")
    st.subheader("Where the failed banks ranked, one quarter before")
    st.dataframe(pd.DataFrame({
        "Bank": fr["NAME"].str.title(), "Report used": pd.to_datetime(fr["quarter"]).dt.strftime("%b %Y"),
        "XGBoost rank": fr["xgb_frozen_rank"].astype(int),
        "Uninsured + bond loss rank": fr["rule_svb_rank"].astype(int), "Banks ranked": fr["banks"],
    }), hide_index=True, width="stretch")
    st.caption("The model was trained on outcomes up to 2021 and never updated. It is weak on sudden "
               "runs, which is why List 2 exists.")
