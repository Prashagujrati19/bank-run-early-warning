# Bank Run Early Warning System

Which US banks are most likely to lose a large share of their deposits next quarter, and could
they survive it?

Silicon Valley Bank's report for December 2022, its last before it collapsed, showed
$15.2 billion of hidden bond losses against \$15.5 billion of equity. This project turns public
reports like that one into two lists a risk team can review every quarter.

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

## Results

The test covers 14,790 bank-quarters with 162 large deposit losses, from March 2023 to September
2026. A large loss means deposits fell by 10% or more in a quarter, or the bank failed.

### The problem

![Hidden bond losses as a share of equity, Silicon Valley Bank against all banks](results/figures/01_hidden_losses.png)

![Large deposit losses in each quarter](results/figures/02_losses_over_time.png)

### Large losses found by reviewing 50 banks a quarter

| Method | Found in top 50 | 95% range | Precision | Average precision | AUC |
| --- | ---: | ---: | ---: | ---: | ---: |
| XGBoost, updated each quarter | 64.8% | 55 to 72% | 14.0% | 0.262 | 0.928 |
| **XGBoost (chosen model)** | 64.2% | 53 to 71% | 13.9% | 0.243 | 0.927 |
| Logistic regression, updated each quarter | 62.3% | 51 to 69% | 13.5% | 0.207 | 0.900 |
| Logistic regression | 62.3% | 52 to 70% | 13.5% | 0.207 | 0.901 |
| Most volatile deposits | 41.4% | 29 to 50% | 8.9% | 0.072 | 0.873 |
| Most uninsured deposits (baseline) | 27.8% | 17 to 38% | 6.0% | 0.043 | 0.570 |
| Uninsured deposits + bond losses | 6.8% | 3 to 11% | 1.5% | 0.019 | 0.457 |

![Share of large losses found by each method](results/figures/03_test_capture.png)

XGBoost leads the baseline by 36 percentage points (95% range 23 to 49). It barely beats logistic
regression.

![Share of large losses found by number of banks reviewed](results/figures/04_capture_curve.png)

<details>
<summary>Table: share found for 10 to 300 banks reviewed</summary>

| Banks reviewed | XGBoost, updated each quarter | XGBoost (chosen model) | Logistic regression, updated each quarter | Logistic regression | Most volatile deposits | Most uninsured deposits (baseline) | Uninsured deposits + bond losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 30% | 27% | 27% | 28% | 9% | 12% | 2% |
| 20 | 44% | 41% | 39% | 41% | 19% | 20% | 4% |
| 30 | 51% | 54% | 49% | 51% | 27% | 23% | 4% |
| 40 | 59% | 59% | 56% | 57% | 35% | 27% | 5% |
| 50 | 65% | 64% | 62% | 62% | 41% | 28% | 7% |
| 60 | 69% | 67% | 66% | 67% | 46% | 28% | 8% |
| 70 | 72% | 72% | 69% | 71% | 52% | 30% | 10% |
| 80 | 74% | 72% | 71% | 71% | 57% | 31% | 11% |
| 90 | 78% | 73% | 73% | 72% | 59% | 32% | 11% |
| 100 | 80% | 75% | 75% | 73% | 60% | 32% | 12% |
| 110 | 80% | 78% | 77% | 75% | 64% | 34% | 14% |
| 120 | 80% | 79% | 78% | 78% | 67% | 34% | 15% |
| 130 | 80% | 80% | 79% | 79% | 69% | 35% | 16% |
| 140 | 81% | 81% | 81% | 83% | 72% | 35% | 17% |
| 150 | 82% | 83% | 83% | 83% | 73% | 36% | 19% |
| 160 | 83% | 84% | 83% | 83% | 75% | 37% | 19% |
| 170 | 83% | 85% | 85% | 84% | 78% | 38% | 21% |
| 180 | 85% | 85% | 86% | 85% | 80% | 40% | 21% |
| 190 | 87% | 87% | 86% | 86% | 80% | 41% | 22% |
| 200 | 88% | 88% | 88% | 87% | 81% | 41% | 22% |
| 210 | 90% | 90% | 88% | 88% | 83% | 41% | 23% |
| 220 | 90% | 90% | 88% | 89% | 84% | 41% | 23% |
| 230 | 91% | 91% | 88% | 90% | 85% | 42% | 23% |
| 240 | 92% | 92% | 88% | 90% | 85% | 42% | 23% |
| 250 | 93% | 92% | 88% | 91% | 86% | 42% | 23% |
| 260 | 93% | 92% | 89% | 91% | 87% | 43% | 23% |
| 270 | 93% | 93% | 90% | 91% | 87% | 43% | 25% |
| 280 | 94% | 93% | 90% | 91% | 88% | 43% | 25% |
| 290 | 95% | 94% | 90% | 91% | 89% | 44% | 25% |
| 300 | 96% | 94% | 91% | 92% | 90% | 44% | 25% |

</details>

### During and after the 2023 crisis

| Method | Jan to Mar 2023 | Later quarters |
| --- | ---: | ---: |
| XGBoost, updated each quarter | 39% | 69% |
| **XGBoost (chosen model)** | 35% | 69% |
| Logistic regression, updated each quarter | 35% | 67% |
| Logistic regression | 30% | 68% |
| Most volatile deposits | 17% | 45% |
| Most uninsured deposits (baseline) | 30% | 27% |
| Uninsured deposits + bond losses | 17% | 5% |

### Repeat losses and first-time losses

| Method | Another loss in past two years (88) | First loss in two years (74) |
| --- | ---: | ---: |
| **XGBoost (chosen model)** | 86% | 38% |
| Logistic regression | 89% | 31% |
| Most volatile deposits | 67% | 11% |
| Most uninsured deposits (baseline) | 38% | 16% |
| Uninsured deposits + bond losses | 2% | 12% |

![Share found for repeat and first-time losses](results/figures/05_new_vs_repeat.png)

### Where the failed banks ranked

| Bank | Report used | XGBoost rank | Uninsured + bond losses rank | Uninsured rank |
| --- | --- | ---: | ---: | ---: |
| Silicon Valley Bank | Dec 2022 | 222 | 1 | 3 |
| Republic Bank | Dec 2023 | 266 | 5 | 78 |
| Signature Bank | Dec 2022 | 128 | 39 | 5 |
| First Republic Bank | Dec 2022 | 510 | 70 | 28 |
| First Republic Bank | Mar 2023 | 138 | 118 | 122 |

About 950 banks were ranked each quarter. The model put none of these in its top 50. The rule that
combines uninsured deposits and bond losses did better here, but I designed it knowing how Silicon
Valley Bank failed.

![Rank of each failed bank before it failed](results/figures/06_failed_bank_ranks.png)

### Predicted risk against what happened

![Predicted chance against outcomes](results/figures/07_calibration.png)

<details>
<summary>Table: predicted and actual rates</summary>

| Risk group (tenths) | Predicted | Happened | Bank-quarters |
| --- | ---: | ---: | ---: |
| 1 | 0.16% | 0.00% | 1,479 |
| 2 | 0.20% | 0.00% | 1,479 |
| 3 | 0.25% | 0.00% | 1,479 |
| 4 | 0.29% | 0.07% | 1,479 |
| 5 | 0.35% | 0.14% | 1,479 |
| 6 | 0.44% | 0.20% | 1,479 |
| 7 | 0.60% | 0.27% | 1,479 |
| 8 | 0.91% | 0.74% | 1,479 |
| 9 | 1.71% | 1.08% | 1,479 |
| 10 | 8.44% | 8.45% | 1,479 |

</details>

### Which warning signs go with later losses

Change in the chance of a large loss, in percentage points, for a one standard deviation rise.
Bold results stay significant after correcting for many tests. These are associations, not causes.

| Warning sign | 2015-2021 | 2022-2023 | 2024-2026 |
| --- | ---: | ---: | ---: |
| Cash / assets | **+1.21** | **+1.51** | +1.09 |
| Loans / deposits | -0.13 | **-1.42** | -0.92 |
| Home loan bank borrowing / assets | +0.15 | +0.68 | **+0.72** |
| Deposit growth, last quarter | **+0.71** | +0.12 | **+1.14** |
| Worst quarter, last 2 years | **-2.42** | **-2.32** | **-1.87** |

![Regression results by period](results/figures/08_regression.png)

<details>
<summary>Table: all 19 warning signs</summary>

| Warning sign | 2015-2021 | 2022-2023 | 2024-2026 |
| --- | ---: | ---: | ---: |
| Uninsured deposit share | -0.17 | +0.41 | +0.10 |
| Hidden bond loss / equity | -0.19 | -0.13 | -0.20 |
| Loss on bonds for sale / equity | -1.04 | -0.28 | -0.18 |
| Cash / assets | **+1.21** | **+1.51** | +1.09 |
| Cash and bonds for sale / uninsured | +0.13 | +0.02 | -0.25 |
| Brokered deposit share | +0.30 | +0.43 | +0.52 |
| Non-interest deposit share | +0.26 | -0.15 | +0.02 |
| Loans / deposits | -0.13 | **-1.42** | -0.92 |
| Home loan bank borrowing / assets | +0.15 | +0.68 | **+0.72** |
| Leverage ratio | -0.48 | -0.21 | -0.09 |
| Quarterly return on assets | +0.20 | -0.59 | -0.01 |
| Non-current loan share | +0.37 | +0.18 | +0.33 |
| Cost of funding | +0.35 | +0.74 | -0.39 |
| Bank size (log assets) | -0.01 | -0.18 | -0.10 |
| Deposit growth, last quarter | **+0.71** | +0.12 | **+1.14** |
| Deposit growth, last year | +0.01 | -0.03 | +0.17 |
| Deposit volatility, last 2 years | +0.40 | +0.38 | +0.68 |
| Worst quarter, last 2 years | **-2.42** | **-2.32** | **-1.87** |
| Growth in the same quarter last year | -0.46 | -0.09 | -0.43 |

</details>

![Warning signs that move the XGBoost score most](results/figures/09_shap.png)

<details>
<summary>Table: SHAP values</summary>

| Warning sign | Mean absolute SHAP |
| --- | ---: |
| Deposit volatility, last 2 years | 0.54 |
| Worst quarter, last 2 years | 0.48 |
| Cash / assets | 0.41 |
| Deposit growth, last quarter | 0.25 |
| Brokered deposit share | 0.21 |
| Growth in the same quarter last year | 0.19 |
| Loans / deposits | 0.13 |
| Non-interest deposit share | 0.12 |
| Loss on bonds for sale / equity | 0.12 |
| Home loan bank borrowing / assets | 0.09 |
| Uninsured deposit share | 0.08 |
| Leverage ratio | 0.07 |
| Cash and bonds for sale / uninsured | 0.07 |
| Quarterly return on assets | 0.06 |
| Deposit growth, last year | 0.04 |
| Bank size (log assets) | 0.04 |
| Hidden bond loss / equity | 0.04 |
| Non-current loan share | 0.03 |
| Cost of funding | 0.02 |

</details>

### Stress test

How banks would pay if 10%, 20% or 30% of deposits left at once, with no borrowing.

| Report | Deposits leaving | Pays from cash | Must sell liquid bonds | Must realise hidden losses | Cannot pay without borrowing |
| --- | --- | ---: | ---: | ---: | ---: |
| Dec 2021 | 10% | 57% | 40% | 2% | 1% |
| Dec 2022 | 10% | 19% | 72% | 6% | 3% |
| Sep 2026 | 10% | 27% | 67% | 3% | 3% |
| Dec 2021 | 20% | 23% | 61% | 5% | 11% |
| Dec 2022 | 20% | 6% | 53% | 14% | 26% |
| Sep 2026 | 20% | 7% | 51% | 9% | 33% |
| Dec 2021 | 30% | 8% | 49% | 8% | 34% |
| Dec 2022 | 30% | 2% | 29% | 12% | 56% |
| Sep 2026 | 30% | 3% | 21% | 8% | 68% |

![How banks would pay in a run](results/figures/10_stress.png)

<details>
<summary>Table: every quarter since 2015</summary>

| Report | Deposits leaving | Pays from cash | Must sell liquid bonds | Must realise hidden losses | Cannot pay without borrowing |
| --- | --- | ---: | ---: | ---: | ---: |
| Mar 2015 | 10% | 25% | 68% | 3% | 3% |
| Mar 2015 | 20% | 8% | 61% | 11% | 20% |
| Mar 2015 | 30% | 4% | 34% | 12% | 49% |
| Jun 2015 | 10% | 21% | 73% | 3% | 3% |
| Jun 2015 | 20% | 7% | 58% | 12% | 23% |
| Jun 2015 | 30% | 3% | 34% | 12% | 51% |
| Sep 2015 | 10% | 23% | 71% | 4% | 3% |
| Sep 2015 | 20% | 7% | 57% | 12% | 24% |
| Sep 2015 | 30% | 3% | 33% | 12% | 53% |
| Dec 2015 | 10% | 21% | 72% | 4% | 3% |
| Dec 2015 | 20% | 6% | 58% | 13% | 24% |
| Dec 2015 | 30% | 2% | 32% | 14% | 52% |
| Mar 2016 | 10% | 22% | 70% | 5% | 3% |
| Mar 2016 | 20% | 7% | 57% | 12% | 24% |
| Mar 2016 | 30% | 3% | 32% | 12% | 53% |
| Jun 2016 | 10% | 19% | 71% | 6% | 4% |
| Jun 2016 | 20% | 6% | 57% | 11% | 27% |
| Jun 2016 | 30% | 3% | 29% | 12% | 56% |
| Sep 2016 | 10% | 20% | 72% | 4% | 4% |
| Sep 2016 | 20% | 7% | 56% | 11% | 25% |
| Sep 2016 | 30% | 3% | 30% | 10% | 56% |
| Dec 2016 | 10% | 20% | 72% | 4% | 4% |
| Dec 2016 | 20% | 6% | 55% | 12% | 27% |
| Dec 2016 | 30% | 2% | 29% | 11% | 58% |
| Mar 2017 | 10% | 21% | 72% | 4% | 3% |
| Mar 2017 | 20% | 6% | 56% | 11% | 26% |
| Mar 2017 | 30% | 3% | 30% | 10% | 57% |
| Jun 2017 | 10% | 19% | 73% | 4% | 4% |
| Jun 2017 | 20% | 5% | 55% | 12% | 28% |
| Jun 2017 | 30% | 3% | 26% | 10% | 61% |
| Sep 2017 | 10% | 19% | 72% | 4% | 5% |
| Sep 2017 | 20% | 5% | 54% | 12% | 29% |
| Sep 2017 | 30% | 2% | 25% | 11% | 61% |
| Dec 2017 | 10% | 19% | 73% | 3% | 4% |
| Dec 2017 | 20% | 5% | 54% | 11% | 31% |
| Dec 2017 | 30% | 3% | 24% | 12% | 62% |
| Mar 2018 | 10% | 20% | 72% | 4% | 3% |
| Mar 2018 | 20% | 6% | 53% | 11% | 30% |
| Mar 2018 | 30% | 3% | 26% | 10% | 61% |
| Jun 2018 | 10% | 18% | 75% | 3% | 4% |
| Jun 2018 | 20% | 5% | 52% | 12% | 30% |
| Jun 2018 | 30% | 2% | 23% | 9% | 65% |
| Sep 2018 | 10% | 18% | 73% | 4% | 4% |
| Sep 2018 | 20% | 5% | 49% | 13% | 33% |
| Sep 2018 | 30% | 3% | 21% | 8% | 68% |
| Dec 2018 | 10% | 19% | 74% | 3% | 4% |
| Dec 2018 | 20% | 6% | 50% | 12% | 32% |
| Dec 2018 | 30% | 2% | 21% | 9% | 68% |
| Mar 2019 | 10% | 19% | 73% | 4% | 4% |
| Mar 2019 | 20% | 7% | 51% | 10% | 32% |
| Mar 2019 | 30% | 2% | 22% | 7% | 69% |
| Jun 2019 | 10% | 18% | 74% | 4% | 4% |
| Jun 2019 | 20% | 6% | 50% | 12% | 33% |
| Jun 2019 | 30% | 2% | 21% | 7% | 70% |
| Sep 2019 | 10% | 23% | 71% | 3% | 4% |
| Sep 2019 | 20% | 5% | 52% | 10% | 32% |
| Sep 2019 | 30% | 1% | 22% | 7% | 69% |
| Dec 2019 | 10% | 23% | 70% | 4% | 3% |
| Dec 2019 | 20% | 5% | 56% | 9% | 30% |
| Dec 2019 | 30% | 2% | 22% | 6% | 70% |
| Mar 2020 | 10% | 29% | 66% | 2% | 3% |
| Mar 2020 | 20% | 7% | 58% | 8% | 28% |
| Mar 2020 | 30% | 3% | 25% | 7% | 65% |
| Jun 2020 | 10% | 47% | 49% | 1% | 3% |
| Jun 2020 | 20% | 11% | 58% | 6% | 24% |
| Jun 2020 | 30% | 4% | 30% | 5% | 61% |
| Sep 2020 | 10% | 43% | 52% | 1% | 4% |
| Sep 2020 | 20% | 12% | 59% | 5% | 24% |
| Sep 2020 | 30% | 4% | 31% | 5% | 59% |
| Dec 2020 | 10% | 52% | 44% | 2% | 3% |
| Dec 2020 | 20% | 17% | 58% | 5% | 19% |
| Dec 2020 | 30% | 5% | 39% | 7% | 49% |
| Mar 2021 | 10% | 59% | 38% | 1% | 2% |
| Mar 2021 | 20% | 20% | 58% | 6% | 15% |
| Mar 2021 | 30% | 7% | 45% | 7% | 42% |
| Jun 2021 | 10% | 57% | 40% | 1% | 2% |
| Jun 2021 | 20% | 22% | 60% | 6% | 13% |
| Jun 2021 | 30% | 7% | 47% | 8% | 39% |
| Sep 2021 | 10% | 59% | 38% | 1% | 2% |
| Sep 2021 | 20% | 27% | 57% | 5% | 11% |
| Sep 2021 | 30% | 9% | 49% | 8% | 34% |
| Dec 2021 | 10% | 57% | 40% | 2% | 1% |
| Dec 2021 | 20% | 23% | 61% | 5% | 11% |
| Dec 2021 | 30% | 8% | 49% | 8% | 34% |
| Mar 2022 | 10% | 48% | 48% | 2% | 1% |
| Mar 2022 | 20% | 19% | 61% | 7% | 13% |
| Mar 2022 | 30% | 6% | 47% | 11% | 36% |
| Jun 2022 | 10% | 32% | 62% | 4% | 2% |
| Jun 2022 | 20% | 11% | 60% | 10% | 19% |
| Jun 2022 | 30% | 4% | 37% | 13% | 47% |
| Sep 2022 | 10% | 24% | 68% | 5% | 3% |
| Sep 2022 | 20% | 8% | 56% | 12% | 24% |
| Sep 2022 | 30% | 3% | 32% | 13% | 53% |
| Dec 2022 | 10% | 19% | 72% | 6% | 3% |
| Dec 2022 | 20% | 6% | 53% | 14% | 26% |
| Dec 2022 | 30% | 2% | 29% | 12% | 56% |
| Mar 2023 | 10% | 25% | 69% | 5% | 2% |
| Mar 2023 | 20% | 7% | 57% | 13% | 23% |
| Mar 2023 | 30% | 3% | 30% | 13% | 54% |
| Jun 2023 | 10% | 22% | 70% | 5% | 2% |
| Jun 2023 | 20% | 5% | 56% | 13% | 26% |
| Jun 2023 | 30% | 2% | 29% | 11% | 58% |
| Sep 2023 | 10% | 23% | 69% | 5% | 3% |
| Sep 2023 | 20% | 6% | 52% | 13% | 28% |
| Sep 2023 | 30% | 2% | 27% | 11% | 61% |
| Dec 2023 | 10% | 25% | 67% | 5% | 3% |
| Dec 2023 | 20% | 7% | 53% | 13% | 28% |
| Dec 2023 | 30% | 3% | 27% | 12% | 58% |
| Mar 2024 | 10% | 26% | 67% | 4% | 3% |
| Mar 2024 | 20% | 7% | 52% | 13% | 28% |
| Mar 2024 | 30% | 2% | 27% | 11% | 60% |
| Jun 2024 | 10% | 24% | 67% | 5% | 4% |
| Jun 2024 | 20% | 7% | 50% | 12% | 31% |
| Jun 2024 | 30% | 3% | 26% | 10% | 62% |
| Sep 2024 | 10% | 28% | 66% | 3% | 3% |
| Sep 2024 | 20% | 8% | 54% | 11% | 28% |
| Sep 2024 | 30% | 3% | 27% | 10% | 60% |
| Dec 2024 | 10% | 27% | 66% | 4% | 2% |
| Dec 2024 | 20% | 7% | 50% | 12% | 31% |
| Dec 2024 | 30% | 4% | 23% | 9% | 65% |
| Mar 2025 | 10% | 29% | 64% | 4% | 3% |
| Mar 2025 | 20% | 7% | 53% | 11% | 29% |
| Mar 2025 | 30% | 3% | 23% | 9% | 64% |
| Jun 2025 | 10% | 25% | 68% | 4% | 3% |
| Jun 2025 | 20% | 6% | 52% | 11% | 31% |
| Jun 2025 | 30% | 3% | 23% | 9% | 66% |
| Sep 2025 | 10% | 28% | 66% | 3% | 3% |
| Sep 2025 | 20% | 7% | 53% | 10% | 30% |
| Sep 2025 | 30% | 3% | 23% | 9% | 65% |
| Dec 2025 | 10% | 29% | 65% | 3% | 3% |
| Dec 2025 | 20% | 7% | 52% | 11% | 30% |
| Dec 2025 | 30% | 3% | 24% | 8% | 65% |
| Mar 2026 | 10% | 30% | 65% | 3% | 3% |
| Mar 2026 | 20% | 8% | 53% | 11% | 29% |
| Mar 2026 | 30% | 3% | 25% | 8% | 64% |
| Jun 2026 | 10% | 28% | 66% | 3% | 3% |
| Jun 2026 | 20% | 7% | 51% | 11% | 31% |
| Jun 2026 | 30% | 3% | 23% | 8% | 66% |
| Sep 2026 | 10% | 27% | 67% | 3% | 3% |
| Sep 2026 | 20% | 7% | 51% | 9% | 33% |
| Sep 2026 | 30% | 3% | 21% | 8% | 68% |

</details>

Silicon Valley Bank, using its December 2022 report:

| Deposits leaving | How it pays | Equity left / assets |
| --- | --- | ---: |
| 5% | Pays from cash | 7.4% |
| 10% | Must sell liquid bonds | 7.4% |
| 15% | Must sell liquid bonds | 7.4% |
| 20% | Must sell liquid bonds | 7.4% |
| 21% | Must sell liquid bonds | 7.4% |
| 22% | Must realise hidden losses | 0.1% |
| 23% | Must realise hidden losses | 0.1% |
| 25% | Must realise hidden losses | 0.1% |
| 30% | Must realise hidden losses | 0.1% |
| 40% | Must realise hidden losses | 0.1% |
| 50% | Must realise hidden losses | 0.1% |

![Silicon Valley Bank equity after a run](results/figures/11_svb_stress.png)

Banks flagged because a 30% run would leave equity below 4% of assets:

| Report | Banks | Flagged | Failed within a year | Flagged and failed | Which |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dec 2022 | 975 | 17 | 3 | 1 | Silicon Valley Bank |
| Mar 2023 | 983 | 9 | 1 | 0 |  |
| Jun 2023 | 985 | 11 | 1 | 1 | Republic Bank |
| Sep 2023 | 992 | 22 | 1 | 0 |  |
| Dec 2023 | 984 | 8 | 1 | 1 | Republic Bank |
| Mar 2024 | 1018 | 6 | 0 | 0 |  |
| Jun 2024 | 1020 | 6 | 0 | 0 |  |
| Sep 2024 | 1025 | 3 | 0 | 0 |  |
| Dec 2024 | 1012 | 8 | 0 | 0 |  |
| Mar 2025 | 1032 | 5 | 0 | 0 |  |
| Jun 2025 | 1040 | 6 | 0 | 0 |  |
| Sep 2025 | 1047 | 3 | 0 | 0 |  |
| Dec 2025 | 1050 | 3 | 1 | 0 |  |
| Mar 2026 | 1042 | 2 | 1 | 0 |  |
| Jun 2026 | 1047 | 4 | 1 | 0 |  |

### Locked forecast for 31 December 2026

| | |
|---|---|
| Locked at | 30 December 2026, 15:04 UTC |
| Banks | 1,043 |
| Expected large losses | 8.7 |
| Expected in the top 50 | 6.1 |
| SHA-256 of the private list | `34f81cec2763019286e24c3910e0901d718f2f7f758a7f530f8b0e5494e1f74c` |

![Predicted chance for the top 50 banks, names withheld](results/figures/12_live_forecast.png)

### Ten Indian banks, June 2026

| Bank | Liquidity coverage ratio | Share of deposits covered | 10% run | 20% run | 30% run |
| --- | ---: | ---: | ---: | ---: | ---: |
| IDBI Bank | 120.9% | 29% | Yes | Yes | No |
| HDFC Bank | 115.0% | 26% | Yes | Yes | No |
| Kotak Mahindra Bank | 143.8% | 26% | Yes | Yes | No |
| State Bank of India | 125.9% | 24% | Yes | Yes | No |
| RBL Bank | 132.9% | 24% | Yes | Yes | No |
| IDFC First Bank | 116.1% | 22% | Yes | Yes | No |
| Punjab National Bank | 141.3% | 20% | Yes | Yes | No |
| Union Bank of India | 121.3% | 20% | Yes | Yes | No |
| Bank of Baroda | 126.3% | 20% | Yes | Yes | No |
| Canara Bank | 115.2% | 19% | Yes | No | No |

![Share of deposits covered by liquid assets at ten Indian banks](results/figures/13_india.png)

These figures are approximate. Liquid assets are quarterly averages while deposits are for the last
day, and some deposit totals come from secondary sources. The
[data file](data/india/india_lcr.csv) gives the source for each bank.

### Choosing the model on 2022 data

| Model | Settings | Average precision, 2022 |
| --- | --- | ---: |
| Logistic regression | `{'C': 0.003}` | 0.178 |
| Logistic regression | `{'C': 0.01}` | 0.187 |
| Logistic regression | `{'C': 0.03}` | 0.187 |
| Logistic regression | `{'C': 0.1}` | 0.187 |
| Logistic regression | `{'C': 1.0}` | 0.187 |
| XGBoost | `{'n_estimators': 150, 'learning_rate': 0.05, 'max_depth': 2}` | 0.194 |
| XGBoost | `{'n_estimators': 150, 'learning_rate': 0.05, 'max_depth': 3}` | 0.199 |
| XGBoost | `{'n_estimators': 150, 'learning_rate': 0.05, 'max_depth': 4}` | 0.193 |
| XGBoost | `{'n_estimators': 400, 'learning_rate': 0.03, 'max_depth': 2}` | 0.190 |
| XGBoost | `{'n_estimators': 400, 'learning_rate': 0.03, 'max_depth': 3}` | 0.196 |
| XGBoost | `{'n_estimators': 400, 'learning_rate': 0.03, 'max_depth': 4}` | 0.188 |

## Dashboard

![Dashboard watchlist with bank names hidden](results/figures/dashboard_watchlist.png)

![Dashboard stress test page](results/figures/dashboard_stress.png)

![Dashboard track record page](results/figures/dashboard_record.png)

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
