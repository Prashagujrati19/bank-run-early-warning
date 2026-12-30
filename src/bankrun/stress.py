"""If x% of deposits left at once, how would each bank pay?

Order of payment: cash, then bonds available for sale at market value, then bonds held to
maturity. Selling any held-to-maturity bond forces the bank to recognise the hidden loss on
all of them (US accounting calls this tainting), so equity falls by the full hidden loss.
No borrowing or central bank support is assumed. Pledged bonds count as sellable, which is
generous to the bank.
"""
import numpy as np
import pandas as pd

LEVELS = (0.10, 0.20, 0.30)
OUTCOMES = ["Pays from cash", "Must sell liquid bonds", "Must realise hidden losses",
            "Cannot pay without borrowing"]
WEAK_EQUITY = 0.04  # equity left / assets


def stress(df, x):
    need = df["DEP"] * x
    cash = df["CHBAL"].fillna(0)
    afs, htm = df["SCAF"].fillna(0), df["SCHF"].fillna(0)
    outcome = np.select([need <= cash, need <= cash + afs, need <= cash + afs + htm],
                        OUTCOMES[:3], OUTCOMES[3])
    uses_htm = need > cash + afs
    equity_left = df["EQ"] - np.where(uses_htm, df["htm_loss"].clip(lower=0), 0)
    return pd.DataFrame({
        "CERT": df["CERT"], "quarter": df["quarter"], "runoff": x, "outcome": outcome,
        "equity_left_ratio": equity_left / df["ASSET"],
        "weak": uses_htm & (equity_left / df["ASSET"] < WEAK_EQUITY),
    }, index=df.index)


def breaking_point(df):
    """Largest share of deposits a bank can pay before touching held-to-maturity bonds."""
    return ((df["CHBAL"].fillna(0) + df["SCAF"].fillna(0)) / df["DEP"]).clip(0, 1)


def stress_table(df, levels=LEVELS):
    s = pd.concat([stress(df, x) for x in levels])
    t = s.groupby(["quarter", "runoff"])["outcome"].value_counts(normalize=True).unstack()
    t = t.reindex(columns=OUTCOMES).fillna(0)
    t["Weak equity after"] = s.groupby(["quarter", "runoff"])["weak"].mean()
    return t.reset_index()
