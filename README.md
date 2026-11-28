# Credit Card Fraud Detection (SQL)

Finding fraud in 284,807 credit-card transactions using only SQL (SQLite window functions).

**Data:** [ULB Credit Card Fraud dataset (Kaggle)](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) - 492 frauds out of 284,807 transactions (0.173%).

**SQL skills:** `LAG`/`LEAD` anomaly flags · z-score outliers with window functions · time-gap analysis · partial indexing on a large table.

## Run it

1. Download `creditcard.csv` from the Kaggle link and put it in `data/` (it is not in this repo - 150 MB).
2. `python run.py` (Python 3.8+, no extra packages)

If `data/creditcard.csv` is missing, the script generates a small synthetic file so it still runs.
All SQL is in [`sql/fraud_detection.sql`](sql/fraud_detection.sql).

## Results (real data)

| Technique | Finding |
|---|---|
| Z-score outliers | `V14` with `\|z\|>3` flags 3,380 transactions and catches **411 of 492 frauds (84% recall)** at 12.2% precision, about 70x the base rate. `V17` catches 369 at 14.7% precision. |
| LAG/LEAD flags | **Weak.** "Small charge then large charge" caught 19 of 9,116 flags; "amount spike vs trailing 20-tx average" caught 37 of 8,398. Barely better than chance on this dataset. |
| Time gaps | Fraud rate rises with the gap since the previous transaction: 0.15% (0-1 s), 0.36% (2-5 s), **0.96% (6 s+)**. |
| Time of day | Hour 2 of the 48-hour window has the highest fraud rate: **1.7%** (57 of 3,328). |
| Indexing | A partial index on fraud rows cut a filtered query from 46 ms to 0.08 ms (**~590x**). Plan changed from `SCAN` to `SEARCH ... COVERING INDEX`. |

## Charts

Generate with `pip install matplotlib` then `python run.py && python charts.py` (writes to `charts/`).

![V14 distribution](charts/1_v14_distribution.png)
![Rule performance](charts/2_rule_performance.png)
![Fraud rate by gap](charts/3_fraud_rate_by_gap.png)
![Fraud rate by hour](charts/4_fraud_rate_by_hour.png)

### Power BI

Prefer a dashboard? Run `python export_powerbi.py` to export result CSVs into `powerbi/`, then follow the beginner-friendly [Power BI guide](POWERBI_GUIDE.md).

## Limitations

- No card ID in the data, so LAG/LEAD compares adjacent transactions in time, not the same cardholder's history.
- `V1-V28` are anonymised PCA features; V14/V17 were chosen because they separate fraud well, and results are scored on the same labels (no train/test split), so precision/recall are optimistic.
- "Hour" is hours since the first transaction, not clock time.
- SQLite syntax; MySQL/Postgres would use `STDDEV_POP() OVER` and `GREATEST()` instead of the manual std-dev and multi-arg `MAX`.
