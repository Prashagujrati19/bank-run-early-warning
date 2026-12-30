"""All report figures, drawn from the saved tables. Run:  python -m bankrun.plots"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from . import config as c
from .stress import OUTCOMES

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#b8b8b8"
RAMP = ["#b6d5f8", "#6aabf1", "#2370cd", "#0e3d7e"]
NAMES = {
    "rule_uninsured": "Simple rule: most uninsured deposits", "rule_svb": "Uninsured deposits + bond losses",
    "rule_volatility": "Simple rule: most volatile deposits", "logit_frozen": "Logistic regression",
    "xgb_frozen": "XGBoost", "logit_rolling": "Logistic regression, updated each quarter",
    "xgb_rolling": "XGBoost, updated each quarter",
}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.5, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.7, "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.titlesize": 11.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "legend.frameon": False, "lines.linewidth": 2, "figure.dpi": 110, "savefig.dpi": 220,
})
pct = PercentFormatter(1, decimals=0)


def table(name):
    return pd.read_csv(c.TABLES / f"{name}.csv")


def finish(fig, name):
    c.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(c.FIGURES / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def hidden_losses(panel):
    d = panel[panel["quarter"].between("2020-12-31", "2026-09-30")]
    svb = d[d["CERT"] == 24735]
    med = d.groupby("quarter").apply(
        lambda g: g["htm_loss"].sum() / g["EQ"].sum(), include_groups=False)
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    ax.axhline(0, color=GREY, lw=1)
    ax.plot(svb["quarter"], svb["htm_loss_eq"], color=ORANGE, marker="o", ms=5)
    ax.plot(med.index, med, color=BLUE)
    ax.annotate("Silicon Valley Bank\n(last report, December 2022)",
                (svb["quarter"].iloc[-1], svb["htm_loss_eq"].iloc[-1]), xytext=(10, -8),
                textcoords="offset points", va="center")
    ax.annotate("All banks over $1 billion", (med.index[-9], med.iloc[-9]), xytext=(0, 10),
                textcoords="offset points")
    ax.yaxis.set_major_formatter(pct)
    ax.set_title("Hidden bond losses as a share of equity")
    finish(fig, "01_hidden_losses")


def losses_over_time(panel):
    lab = panel[panel["y"].notna()]
    s = lab.groupby("target_quarter")["y"].sum()
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    colors = np.where(s.index <= c.TRAIN_END, RAMP[0], np.where(s.index <= c.VALID_END, RAMP[1], RAMP[2]))
    ax.bar(s.index, s, width=70, color=colors)
    ax.grid(axis="x", visible=False)
    top = s.max()
    for x, t in (("2015-04-15", "Train"), ("2022-03-10", "Tune"), ("2023-03-10", "Test")):
        ax.text(pd.Timestamp(x), top * 1.1, t, weight="bold")
    for x in ("2022-02-13", "2023-02-13"):
        ax.axvline(pd.Timestamp(x), color=GREY, lw=1)
    ax.set_ylim(0, top * 1.2)
    ax.set_ylabel("Banks losing 10% or more")
    ax.set_title("Large quarterly deposit losses, banks over $1 billion")
    finish(fig, "02_losses_over_time")


def test_capture():
    r = table("test_results").set_index("score")
    order = ["rule_svb", "rule_uninsured", "rule_volatility", "logit_frozen", "xgb_frozen", "xgb_rolling"]
    r = r.loc[order]
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    y = np.arange(len(r))
    model = [n.startswith(("logit", "xgb")) for n in order]
    col = [BLUE if m else GREY for m in model]
    ax.hlines(y, r["capture_lo"], r["capture_hi"], color=col, lw=2)
    ax.scatter(r["capture"], y, color=col, s=55, zorder=3, edgecolor="white", linewidth=1.5)
    for i, v in enumerate(r["capture"]):
        ax.text(v, i + 0.22, f"{v:.0%}", ha="center", va="bottom")
    ax.set_yticks(y, [NAMES[n] for n in order], color=INK)
    ax.set_ylim(-0.5, len(r) - 0.2)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(pct)
    ax.set_xlim(0, 0.8)
    ax.set_xlabel("Large deposit losses found by reviewing 50 banks a quarter (line: 95% range)")
    ax.set_title("The models find about twice what the simple rule finds")
    finish(fig, "03_test_capture")


def capture_curve():
    d = table("capture_curve")
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for n, col in (("xgb_frozen", BLUE), ("rule_volatility", AQUA), ("rule_uninsured", ORANGE)):
        s = d[d["score"] == n]
        ax.plot(s["k"], s["capture"], color=col)
        nudge = {"xgb_frozen": 0.015, "rule_volatility": -0.02}.get(n, 0)
        ax.text(303, s["capture"].iloc[-1] + nudge, NAMES[n].replace("Simple rule: m", "M").replace(
            "Simple rule: j", "J"), va="center")
    ax.axvline(50, color=GREY, lw=1, ls="--")
    ax.text(53, 0.03, "50 banks", color=MUTED)
    ax.set_xlim(0, 300)
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(pct)
    ax.set_xlabel("Banks reviewed each quarter")
    ax.set_title("Share of large deposit losses found, 2023 to 2026")
    finish(fig, "04_capture_curve")


def new_vs_repeat():
    d = table("new_vs_repeat")
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    groups = ["Repeat", "First in two years"]
    for i, (n, col) in enumerate((("xgb_frozen", BLUE), ("rule_uninsured", ORANGE))):
        v = d[d["score"] == n].set_index("kind")["capture"].reindex(groups)
        x = np.arange(2) + (i - 0.5) * 0.3
        ax.bar(x, v, width=0.28, color=col, label=["XGBoost", "Most uninsured deposits"][i])
        for a, b in zip(x, v):
            ax.text(a, b + 0.015, f"{b:.0%}", ha="center")
    n = d[d["score"] == "xgb_frozen"].set_index("kind")["losses"]
    ax.set_xticks([0, 1], [f"Bank had another large loss\nin the past two years ({n['Repeat']})",
                           f"First large loss\nin two years ({n['First in two years']})"], color=INK)
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(pct)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    ax.set_title("The model is far better at repeat losses than at surprises")
    finish(fig, "05_new_vs_repeat")


def failed_ranks():
    d = table("failed_bank_ranks")
    d["label"] = [f"{n.title()}\n{pd.Timestamp(q):%b %Y}" for n, q in zip(d["NAME"], d["quarter"])]
    d = d.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    y = np.arange(len(d))
    a, b = d["rule_svb_rank"], d["xgb_frozen_rank"]
    ax.axvspan(1, 50, color="#eef5fe", zorder=0)
    ax.hlines(y, np.minimum(a, b), np.maximum(a, b), color=GREY, lw=1.5)
    ax.scatter(a, y, color=ORANGE, s=60, zorder=3, label="Uninsured deposits + bond losses")
    ax.scatter(b, y, color=BLUE, s=60, zorder=3, label="XGBoost")
    for i in range(len(d)):
        close = b[i] / a[i] < 1.6
        for v, side in ((a[i], "right"), (b[i], "left")):
            ax.annotate(f"{int(v)}", (v, i), xytext=(0, 7), textcoords="offset points",
                        ha=side if close else "center")
    ax.set_xscale("log")
    ax.set_xticks([1, 10, 50, 100, 1000], ["1st", "10", "50", "100", "1,000"])
    ax.minorticks_off()
    ax.set_yticks(y, d["label"], color=INK)
    ax.set_ylim(-0.5, len(d) - 0.35)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Rank among about 950 banks, one quarter before (shaded: top 50, log scale)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
    ax.set_title("Where the failed banks ranked", pad=26)
    finish(fig, "06_failed_bank_ranks")


def calibration():
    d = table("calibration")
    d = d[d["version"] == "Frozen in 2021"]
    fig, ax = plt.subplots(figsize=(4.8, 3.8))
    ax.plot([5e-4, 0.2], [5e-4, 0.2], color=GREY, lw=1, ls="--")
    seen = d[d["observed"] > 0]
    ax.vlines(seen["predicted"], seen["lo"].clip(lower=5e-4), seen["hi"], color=BLUE, lw=2)
    ax.scatter(seen["predicted"], seen["observed"], color=BLUE, s=50, zorder=3, edgecolor="white")
    ax.set(xscale="log", yscale="log", xlim=(1e-3, 0.15), ylim=(5e-4, 0.15),
           xlabel="Predicted chance", ylabel="What happened")
    t = [0.001, 0.01, 0.1]
    ax.set_xticks(t, ["0.1%", "1%", "10%"])
    ax.set_yticks(t, ["0.1%", "1%", "10%"])
    ax.minorticks_off()
    ax.set_title("Predicted risk against outcomes")
    finish(fig, "07_calibration")


def regression():
    d = table("regression")
    order = d.groupby("feature")["coef"].apply(lambda s: s.abs().mean()).nlargest(9).index[::-1]
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.5), sharey=True, sharex=True)
    for ax, (p, g) in zip(axes, d.groupby("period")):
        g = g.set_index("feature").loc[order]
        col = np.where(g["p_holm"] < 0.05, BLUE, GREY)
        y = np.arange(len(g))
        ax.axvline(0, color=MUTED, lw=1)
        ax.hlines(y, g["lo"], g["hi"], color=col, lw=2)
        ax.scatter(g["coef"], y, color=col, s=32, zorder=3)
        ax.set_yticks(y, [c.FEATURES[f] for f in order], color=INK)
        ax.grid(axis="y", visible=False)
        ax.set_title(p, fontsize=10)
    fig.supxlabel("Change in chance of a large loss, percentage points, per standard deviation",
                  fontsize=9.5, color=MUTED)
    finish(fig, "08_regression")


def shap_bars():
    d = table("shap_importance").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.barh([c.FEATURES[f] for f in d["feature"]], d["mean_abs_shap"], color=BLUE, height=0.62)
    ax.tick_params(axis="y", colors=INK)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average effect on the model's score (mean absolute SHAP, log-odds)")
    ax.set_title("What the model looks at")
    finish(fig, "09_shap")


def stress_bars():
    d = table("stress_by_quarter")
    qs = ["2021-12-31", "2022-12-31", d["quarter"].max()]
    d = d[d["quarter"].isin(qs)]
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.1), sharey=True)
    for ax, x in zip(axes, (0.1, 0.2, 0.3)):
        g = d[np.isclose(d["runoff"], x)].set_index("quarter").loc[qs]
        base = np.zeros(3)
        for o, col in zip(OUTCOMES, RAMP):
            ax.bar(range(3), g[o], bottom=base, color=col, width=0.72, edgecolor="white", lw=1.5, label=o)
            for i, v in enumerate(g[o]):
                if v >= 0.08:
                    ax.text(i, base[i] + v / 2, f"{v:.0%}", ha="center", va="center", fontsize=8.5,
                            color=INK if col in RAMP[:2] else "white")
            base += g[o].to_numpy()
        ax.set_xticks(range(3), [f"{pd.Timestamp(q):%b\n%Y}" for q in qs])
        ax.set_title(f"{x:.0%} of deposits leave", fontsize=10)
        ax.grid(axis="x", visible=False)
        ax.yaxis.set_major_formatter(pct)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.07), fontsize=8.5,
               columnspacing=1.2, handlelength=1.2)
    finish(fig, "10_stress")


def svb_stress():
    d = table("stress_svb")
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.step(d["runoff"], d["equity_left_ratio"], where="mid", color=ORANGE)
    brk = d.loc[d["outcome"] == "Must realise hidden losses", "runoff"].min()
    ax.axhline(0.04, color=GREY, lw=1, ls="--")
    ax.text(0.5, 0.0425, "4%: thin equity", ha="right", color=MUTED)
    ax.annotate(f"At {brk:.0%} it must sell bonds held to\nmaturity and admit the hidden loss",
                (brk, 0.02), xytext=(12, 0), textcoords="offset points", va="center")
    ax.xaxis.set_major_formatter(pct)
    ax.yaxis.set_major_formatter(pct)
    ax.set_ylim(0, 0.09)
    ax.set_xlabel("Share of deposits withdrawn")
    ax.set_title("Silicon Valley Bank: equity left / assets, December 2022")
    finish(fig, "11_svb_stress")


def live_forecast():
    d = pd.read_parquet(c.PRIVATE / "dashboard.parquet").sort_values("prob", ascending=False)
    p = d["prob"].head(50).to_numpy()
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    ax.bar(np.arange(1, 51), p, color=BLUE, width=0.75)
    ax.yaxis.set_major_formatter(pct)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Rank in the locked list (names withheld)")
    ax.set_title("Predicted chance of a large loss by 31 December 2026")
    finish(fig, "12_live_forecast")


def india():
    f = c.INDIA / "india_stress.csv"
    if not f.exists():
        return
    d = pd.read_csv(f).sort_values("share_covered")
    fig, ax = plt.subplots(figsize=(6.4, 0.34 * len(d) + 1.3))
    ax.barh(d["bank"], d["share_covered"], color=BLUE, height=0.62)
    for i, v in enumerate(d["share_covered"]):
        ax.text(v + 0.003, i, f"{v:.0%}", va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.set_xticks([0, 0.1, 0.2, 0.3])
    ax.set_xlim(0, 0.34)
    ax.tick_params(axis="y", colors=INK)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(pct)
    ax.set_xlabel("Share of deposits that could leave before liquid assets run out")
    ax.set_title("Ten Indian banks, June 2026")
    finish(fig, "13_india")


def main():
    panel = pd.read_parquet(c.PROCESSED / "panel.parquet")
    hidden_losses(panel)
    losses_over_time(panel)
    for f in (test_capture, capture_curve, new_vs_repeat, failed_ranks, calibration, regression,
              shap_bars, stress_bars, svb_stress, live_forecast, india):
        f()
    print(f"{len(list(c.FIGURES.glob('*.png')))} figures in {c.FIGURES}")


if __name__ == "__main__":
    main()
