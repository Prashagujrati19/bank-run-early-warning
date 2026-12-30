"""Every choice that affects the results sits here, fixed before the test data was scored."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
INDIA = ROOT / "data" / "india"
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
PRIVATE = ROOT / "private"  # named, current-bank output: never published

API = "https://api.fdic.gov/banks"
FIRST_QUARTER = "2013-03-31"  # two extra years so that growth history exists in 2015
LAST_QUARTER = "2026-09-30"
PANEL_START = "2015-03-31"

FIELDS = [
    "CERT", "NAME", "STNAME", "REPDTE", "ASSET", "DEP", "DEPDOM", "DEPUNA", "CHBAL",
    "SCHA", "SCHF", "SCAA", "SCAF", "SCPLEDGE", "EQ", "BRO", "DEPNIDOM", "LNLSNET",
    "NCLNLSR", "RBC1AAJ", "OTHBFHLB", "ROAQ", "INTEXPYQ",
]

# Sample
MIN_ASSETS = 1_000_000  # thousands of dollars, so $1 billion
MIN_DEPOSIT_SHARE = 0.50  # deposits / assets: drops trust and card banks
MIN_LOAN_SHARE = 0.10  # net loans / assets: drops custody banks

# Target
OUTFLOW = 0.10  # a large deposit loss is a fall of 10% or more in one quarter

# Split, by the quarter in which the outcome is observed
TRAIN_END = "2021-12-31"
VALID_END = "2022-12-31"
TOP_K = 50

SEED = 42

FEATURES = {
    "uninsured_share": "Uninsured deposit share",
    "htm_loss_eq": "Hidden bond loss / equity",
    "afs_loss_eq": "Loss on bonds for sale / equity",
    "cash_ratio": "Cash / assets",
    "liquid_cover": "Cash and bonds for sale / uninsured",
    "brokered_share": "Brokered deposit share",
    "nonint_share": "Non-interest deposit share",
    "loan_dep": "Loans / deposits",
    "fhlb_share": "Home loan bank borrowing / assets",
    "leverage": "Leverage ratio",
    "roa_q": "Quarterly return on assets",
    "bad_loans": "Non-current loan share",
    "fund_cost": "Cost of funding",
    "log_assets": "Bank size (log assets)",
    "growth_1q": "Deposit growth, last quarter",
    "growth_4q": "Deposit growth, last year",
    "growth_vol": "Deposit volatility, last 2 years",
    "worst_q": "Worst quarter, last 2 years",
    "same_season": "Growth in the same quarter last year",
}
