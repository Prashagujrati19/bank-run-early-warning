"""The outflow test on Indian banks, from their own liquidity coverage (LCR) disclosures.

This is a stress test and not a prediction: Indian banks publish no quarterly history this
detailed. It asks what share of deposits could leave before liquid assets ran out.
Run:  python -m bankrun.india
"""
import pandas as pd

from . import config as c
from .stress import LEVELS


def build():
    d = pd.read_csv(c.INDIA / "india_lcr.csv")
    d["lcr_check"] = d["hqla_inr_crore"] / d["net_outflow_inr_crore"] * 100
    if ((d["lcr_check"] - d["lcr_pct_reported"]).abs() > 0.1).any():
        raise ValueError("liquid assets / net outflows does not match a reported LCR")
    # Liquid assets are a quarterly average and deposits a quarter-end figure: read as approximate
    d["share_covered"] = d["hqla_inr_crore"] / d["total_deposits_inr_crore"]
    d["rbi_stress_outflow"] = d["net_outflow_inr_crore"] / d["total_deposits_inr_crore"]
    for x in LEVELS:
        d[f"covers_{int(x * 100)}"] = d["share_covered"] >= x
    d.sort_values("share_covered", ascending=False).to_csv(c.INDIA / "india_stress.csv", index=False)
    return d


if __name__ == "__main__":
    out = build().sort_values("share_covered", ascending=False)
    print(out[["bank", "lcr_pct_reported", "rbi_stress_outflow", "share_covered", "covers_10",
               "covers_20", "covers_30"]].round(3).to_string(index=False))
