# Bank Run Early Warning System

Which US banks are most likely to lose a large share of their deposits next quarter, and could
they survive it?

Silicon Valley Bank's report for December 2022, its last before it collapsed, showed
$15.2 billion of hidden bond losses against \$15.5 billion of equity. This project turns public
reports like that one into two lists a risk team can review every quarter.

![Losses found](results/figures/03_test_capture.png)

## What I found

- **The model finds 64% of large deposit losses** when a team reviews 50 banks a quarter. Ranking
  banks by uninsured deposits finds 28%. The test covers 15 quarters from 2023, and the model was
  trained on outcomes up to 2021.
- **It misses sudden runs.** It ranked Silicon Valley Bank 222nd of 938. It finds 86% of losses at
  banks that had another large loss in the past two years, and 38% of first-time losses.
- **A stress test fills part of that gap.** It flagged 17 of 975 banks in December 2022, and Silicon
  Valley Bank was one of them. It caught two of the five large banks that later failed.
- **A forecast for December 2026 is locked.** Its fingerprint is in
  [results/live_commitment.json](results/live_commitment.json). The FDIC had not published the
  answer when it was made.

The full write-up is in [report/Bank_Run_Report.pdf](report/Bank_Run_Report.pdf), with a two-page
[memo](report/Risk_Memo.pdf) for a Chief Risk Officer.

## Run it

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python scripts/run_all.py        # downloads the data and rebuilds every result, takes several minutes
pytest                           # 24 tests
streamlit run app/dashboard.py   # opens the dashboard
python report/build.py           # rebuilds the PDFs, needs Tectonic
```

On Windows, `Open_Dashboard.bat` opens the dashboard once the project is installed.
Use `--skip-download` to reuse data already on disk, and `--no-lock` to skip the forecast.

When the FDIC publishes the December 2026 reports, score the forecast:

```powershell
python -m bankrun.live score
```

## Files

```
src/bankrun/
  config.py       every choice that affects the results
  download.py     FDIC reports, failures, mergers and interest rates
  features.py     19 warning signs, the outcome, and the time split
  models.py       simple rules, logistic regression, XGBoost
  evaluate.py     top-50 scoring, bootstrap ranges, calibration
  regression.py   which warning signs go with later losses
  stress.py       what happens if 10%, 20% or 30% of deposits leave
  live.py         locks a forecast and scores it later
  india.py        the same question for ten Indian banks
  plots.py        figures
app/              dashboard and its screenshots
scripts/          run_all.py rebuilds everything
tests/            checks on the outcome, look-ahead, scoring and stress test
data/india/       Indian figures, each with its source
results/          tables, figures and summary.json
report/           the report, the memo and the code that builds them
docs/             a form for expert reviewers
private/          names of current banks: created when you run it, never uploaded
```

## Data

| Source | Used for |
|---|---|
| [FDIC BankFind API](https://api.fdic.gov/banks/docs/) | Quarterly reports, failures, mergers |
| [FRED](https://fred.stlouisfed.org/) | Interest rates |
| Indian banks' liquidity disclosures, June 2026 | India section, with links in the CSV |

## Limits

- The lists show vulnerability. They do not say that any bank will fail.
- Quarterly reports cannot show a run that starts and ends within days.
- Only five banks over \$1 billion failed between 2023 and November 2026, so the results on failures are thin.
- I knew Silicon Valley Bank's story when I designed the stress test. Its success there is partly hindsight.
- Do not publish `private/`. It names banks that are open today. Anyone who runs the code will get a
  similar list, so be careful about sharing that output too.
