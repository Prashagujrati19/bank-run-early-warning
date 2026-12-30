"""Fetch public data: FDIC quarterly reports, failures, structure changes, and FRED rates."""
import io
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from . import config as c

HEADERS = {"User-Agent": "python-requests (student research project)"}


def _get(url, tries=4):
    for attempt in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=90)
            r.raise_for_status()
            return r.text
        except requests.RequestException:
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def quarter_ends():
    return pd.date_range(c.FIRST_QUARTER, c.LAST_QUARTER, freq="QE")


def fetch_quarter(q, refresh=False):
    path = c.RAW / f"financials_{q:%Y%m%d}.csv"
    if refresh or not path.exists():
        text = _get(f"{c.API}/financials?filters=REPDTE:{q:%Y%m%d}&fields={','.join(c.FIELDS)}"
                    "&limit=10000&format=csv")
        path.write_text(text, encoding="utf-8")
    n = sum(1 for _ in path.open(encoding="utf-8")) - 1
    if n < 3000 or n >= 10000:
        path.unlink()
        raise ValueError(f"{q:%Y-%m-%d}: {n} rows looks wrong")
    return n


def fetch_failures():
    text = _get(f"{c.API}/failures?filters=FAILYR:[2013 TO 2026]"
                "&fields=CERT,NAME,FAILDATE,QBFASSET,QBFDEP&limit=1000&format=csv")
    (c.RAW / "failures.csv").write_text(text, encoding="utf-8")


def fetch_structure():
    """Mergers and branch sales, which move deposits without anyone withdrawing them."""
    codes = "(810 OR 811 OR 820 OR 722 OR 712 OR 223 OR 224 OR 221 OR 240)"
    parts = []
    for year in range(2015, 2027):
        text = _get(f"{c.API}/history?filters=CHANGECODE:{codes} AND "
                    f"EFFDATE:[{year}-01-01 TO {year}-12-31]"
                    "&fields=CERT,CHANGECODE,CHANGECODE_DESC,EFFDATE&limit=10000&format=csv")
        part = pd.read_csv(io.StringIO(text))
        if len(part) >= 10000:
            raise ValueError(f"structure changes truncated in {year}")
        parts.append(part)
    pd.concat(parts).to_csv(c.RAW / "structure.csv", index=False)


def fetch_rates():
    out = None
    for sid in ("DFF", "DGS10"):
        text = _get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2013-01-01")
        s = pd.read_csv(io.StringIO(text), na_values=".")
        s.columns = ["date", sid]
        s["date"] = pd.to_datetime(s["date"])
        s = s.set_index("date")[sid].dropna().resample("QE").last()
        out = s.to_frame() if out is None else out.join(s)
    out.loc[:c.LAST_QUARTER].to_csv(c.RAW / "rates.csv")


def main():
    c.RAW.mkdir(parents=True, exist_ok=True)
    qs = list(quarter_ends())
    with ThreadPoolExecutor(4) as pool:
        counts = list(pool.map(fetch_quarter, qs))
    print(f"{len(qs)} quarters, {sum(counts):,} bank reports")
    fetch_failures()
    fetch_structure()
    fetch_rates()
    print("failures, structure changes and interest rates saved")


if __name__ == "__main__":
    main()
