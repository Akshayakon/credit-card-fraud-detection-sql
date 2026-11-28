"""Export result tables as small CSVs for Power BI:  python run.py && python export_powerbi.py
Reads fraud.db (built by run.py) and writes CSVs to powerbi/.
"""
import csv
import sqlite3
from pathlib import Path

root = Path(__file__).parent
out = root / "powerbi"
out.mkdir(exist_ok=True)
con = sqlite3.connect(root / "fraud.db")


def write(name, header, rows):
    with open(out / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("wrote", out / name, f"({len(rows)} rows)")


n_fraud = con.execute("SELECT SUM(is_fraud) FROM tx").fetchone()[0]

# 1. How well each rule works
rules = [
    ("V14 |z|>3", "SELECT COUNT(*), SUM(is_fraud) FROM z WHERE ABS(z_v14) > 3"),
    ("V17 |z|>3", "SELECT COUNT(*), SUM(is_fraud) FROM z WHERE ABS(z_v17) > 3"),
    ("Small then large (LAG)", "SELECT SUM(small_then_large), SUM(small_then_large*is_fraud) FROM flags"),
    ("Amount spike", "SELECT SUM(spike), SUM(spike*is_fraud) FROM flags"),
]
rows = []
for name, sql in rules:
    flagged, caught = con.execute(sql).fetchone()
    rows.append((name, flagged, caught, round(100 * caught / flagged, 2), round(100 * caught / n_fraud, 2)))
write("rule_performance.csv", ["rule", "flagged", "fraud_caught", "precision_pct", "recall_pct"], rows)

# 2. Fraud rate by gap since previous transaction (sort_order keeps buckets in the right order)
rows = con.execute("""
    SELECT CASE WHEN gap_s <= 1 THEN '0-1s' WHEN gap_s <= 5 THEN '2-5s' ELSE '6s+' END AS gap_bucket,
           CASE WHEN gap_s <= 1 THEN 1 WHEN gap_s <= 5 THEN 2 ELSE 3 END AS sort_order,
           COUNT(*), SUM(is_fraud), ROUND(100.0 * SUM(is_fraud) / COUNT(*), 3)
    FROM flags WHERE gap_s IS NOT NULL GROUP BY 1, 2 ORDER BY 2""").fetchall()
write("fraud_by_gap.csv", ["gap_bucket", "sort_order", "transactions", "fraud", "fraud_rate_pct"], rows)

# 3. Fraud rate by hour
rows = con.execute("""
    SELECT CAST(time_sec / 3600 AS INTEGER) % 24 AS hour, COUNT(*), SUM(is_fraud),
           ROUND(100.0 * SUM(is_fraud) / COUNT(*), 3)
    FROM tx GROUP BY 1 ORDER BY 1""").fetchall()
write("fraud_by_hour.csv", ["hour", "transactions", "fraud", "fraud_rate_pct"], rows)

# 4. V14 histogram (1-unit bins) for fraud vs legit
rows = con.execute("""
    SELECT CAST(FLOOR_V AS INTEGER) AS bin, CASE is_fraud WHEN 1 THEN 'Fraud' ELSE 'Legit' END AS class, COUNT(*)
    FROM (SELECT is_fraud, CASE WHEN v14 < 0 AND v14 != CAST(v14 AS INTEGER) THEN CAST(v14 AS INTEGER) - 1
                                ELSE CAST(v14 AS INTEGER) END AS FLOOR_V FROM tx)
    GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
write("v14_histogram.csv", ["v14_bin", "class", "transactions"], rows)
