"""Turn raw reports into one row per bank and quarter: warning signs now, outcome next quarter."""
import numpy as np
import pandas as pd

from . import config as c

# Codes that move deposits between banks: mergers, branch sales and purchases
DEAL_CODES = [810, 811, 820, 722, 712]


def load_raw():
    files = sorted(c.RAW.glob("financials_*.csv"))
    df = pd.concat([pd.read_csv(f, low_memory=False) for f in files], ignore_index=True)
    df["quarter"] = pd.to_datetime(df["REPDTE"].astype(str))
    return df.drop(columns=["ID", "REPDTE"], errors="ignore")


def _ratio(a, b):
    return a / b.where(b > 0)


def add_features(df):
    """Ratios use only the bank's own report for that quarter and earlier ones."""
    df = df.sort_values(["CERT", "quarter"]).reset_index(drop=True)
    df["uninsured_share"] = _ratio(df["DEPUNA"].where(df["DEPUNA"] > 0), df["DEPDOM"]).clip(0, 1)
    df["htm_loss"] = (df["SCHA"] - df["SCHF"]).fillna(0)
    df["afs_loss"] = (df["SCAA"] - df["SCAF"]).fillna(0)
    df["htm_loss_eq"] = _ratio(df["htm_loss"], df["EQ"])
    df["afs_loss_eq"] = _ratio(df["afs_loss"], df["EQ"])
    df["cash_ratio"] = _ratio(df["CHBAL"], df["ASSET"])
    df["liquid_cover"] = _ratio(df["CHBAL"] + df["SCAF"].fillna(0), df["DEPUNA"])
    df["brokered_share"] = _ratio(df["BRO"], df["DEP"])
    df["nonint_share"] = _ratio(df["DEPNIDOM"], df["DEPDOM"])
    df["loan_dep"] = _ratio(df["LNLSNET"], df["DEP"])
    df["fhlb_share"] = _ratio(df["OTHBFHLB"], df["ASSET"])
    df["leverage"] = df["RBC1AAJ"]
    df["roa_q"] = df["ROAQ"]
    df["bad_loans"] = df["NCLNLSR"]
    df["fund_cost"] = df["INTEXPYQ"]
    df["log_assets"] = np.log(df["ASSET"].where(df["ASSET"] > 0))

    # Growth on a full calendar so that a missing quarter never counts as one step
    wide = df.pivot(index="quarter", columns="CERT", values="DEP").sort_index().asfreq("QE")
    wide = wide.where(wide > 0)
    g = wide / wide.shift(1) - 1
    feats = {
        "growth_1q": g,
        "growth_4q": wide / wide.shift(4) - 1,
        "growth_vol": g.rolling(8, min_periods=4).std(),
        "worst_q": g.rolling(8, min_periods=4).min(),
        "same_season": g.shift(3),
        "next_growth": g.shift(-1),
    }
    long = pd.concat({k: v.stack() for k, v in feats.items()}, axis=1).reset_index()
    return df.merge(long, on=["quarter", "CERT"], how="left")


def add_target(df, failures, structure):
    """1 if deposits fall by 10% or more next quarter, or the bank fails before reporting again.

    A bank that vanishes in a merger has no outcome and is dropped. So is a quarter with a
    merger or branch sale, unless the bank failed. Quarters not yet published have no outcome,
    even for a bank already known to have failed.
    """
    df = df.copy()
    df["target_quarter"] = df["quarter"] + pd.offsets.QuarterEnd(1)
    fail = failures[["CERT", "FAILDATE"]].copy()
    fail["FAILDATE"] = pd.to_datetime(fail["FAILDATE"])
    fail = fail.sort_values("FAILDATE").drop_duplicates("CERT", keep="last")
    df = df.merge(fail, on="CERT", how="left")
    # Up to two quarters, because a failing bank can close after skipping one report
    gap = (df["FAILDATE"] - df["quarter"]).dt.days
    df["failed"] = (df["next_growth"].isna() & gap.between(1, 184)).astype(int)

    deals = structure[structure["CHANGECODE"].isin(DEAL_CODES)].copy()
    deals["target_quarter"] = (pd.to_datetime(deals["EFFDATE"]).dt.normalize()
                               + pd.offsets.QuarterEnd(0))
    deals = deals[["CERT", "target_quarter"]].drop_duplicates().assign(deal=1)
    df = df.merge(deals, on=["CERT", "target_quarter"], how="left")
    df["deal"] = df["deal"].fillna(0).astype(int)

    y = (df["next_growth"] <= -c.OUTFLOW + 1e-9).astype(float)  # exactly 10% counts
    y[df["next_growth"].isna() | (df["deal"] == 1)] = np.nan
    y[df["failed"] == 1] = 1.0
    y[df["target_quarter"] > c.LAST_QUARTER] = np.nan
    df["y"] = y
    return df


def in_sample(df):
    """Banks over $1 billion that normally fund loans with deposits.

    The business-model test uses the best of the last four quarters. Judged on the current
    quarter alone, it would drop a bank because its deposits had just fled.
    """
    d = df.sort_values(["CERT", "quarter"])

    def usual(share):
        return share.groupby(d["CERT"]).transform(lambda s: s.rolling(4, min_periods=1).max())

    keep = ((d["ASSET"] >= c.MIN_ASSETS)
            & (usual(d["DEP"] / d["ASSET"].where(d["ASSET"] > 0)) >= c.MIN_DEPOSIT_SHARE)
            & (usual(d["LNLSNET"] / d["ASSET"].where(d["ASSET"] > 0)) >= c.MIN_LOAN_SHARE)
            & (d["quarter"] >= c.PANEL_START))
    return keep.reindex(df.index)


def build():
    df = add_features(load_raw())
    df = add_target(df, pd.read_csv(c.RAW / "failures.csv"), pd.read_csv(c.RAW / "structure.csv"))
    panel = df[in_sample(df)].reset_index(drop=True)
    c.PROCESSED.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(c.PROCESSED / "panel.parquet")
    lab = panel[panel["y"].notna()]
    print(f"{len(panel):,} bank-quarters, {panel['CERT'].nunique():,} banks; "
          f"{len(lab):,} with an outcome, {int(lab['y'].sum()):,} large deposit losses "
          f"({lab['y'].mean():.2%}), {int(lab['failed'].sum())} failures")
    return panel


def load_panel():
    return pd.read_parquet(c.PROCESSED / "panel.parquet")


def split(df):
    """Split by the quarter in which the outcome is seen, so nothing leaks backwards."""
    lab = df[df["y"].notna()]
    t = lab["target_quarter"]
    return (lab[t <= c.TRAIN_END], lab[(t > c.TRAIN_END) & (t <= c.VALID_END)],
            lab[t > c.VALID_END])


if __name__ == "__main__":
    build()
