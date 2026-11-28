"""Make result charts:  python run.py && python charts.py
Reads fraud.db (built by run.py) and writes PNGs to charts/. Needs matplotlib.
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).parent
out = root / "charts"
out.mkdir(exist_ok=True)
con = sqlite3.connect(root / "fraud.db")
q = lambda sql: con.execute(sql).fetchall()

FRAUD, LEGIT, GREY = "#d1495b", "#4a6fa5", "#888888"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
total, n_fraud = q("SELECT COUNT(*), SUM(is_fraud) FROM tx")[0]
base = 100.0 * n_fraud / total


def save(fig, name):
    fig.tight_layout()
    fig.savefig(out / name, dpi=150)
    plt.close(fig)
    print("wrote", out / name)


# 1. V14 distribution, fraud vs legit ----------------------------------
fig, ax = plt.subplots(figsize=(8, 4.5))
for label, flag, color in (("Legit", 0, LEGIT), ("Fraud", 1, FRAUD)):
    vals = [r[0] for r in q(f"SELECT v14 FROM tx WHERE is_fraud = {flag}")]
    ax.hist(vals, bins=80, range=(-20, 12), color=color, alpha=0.75, label=f"{label} (n={len(vals):,})", density=True)
mean, var = q("SELECT AVG(v14), AVG(v14*v14) - AVG(v14)*AVG(v14) FROM tx")[0]
sd = var ** 0.5
for s in (-3, 3):
    ax.axvline(mean + s * sd, color="black", ls="--", lw=1)
ax.text(mean - 3 * sd, ax.get_ylim()[1] * 0.92, " |z| > 3 ", ha="right", fontsize=9)
ax.set_xlabel("V14"); ax.set_ylabel("Density")
ax.set_title("Fraud sits in the low tail of V14 (dashed = z-score of ±3)")
ax.legend(frameon=False)
save(fig, "1_v14_distribution.png")

# 2. Rule performance --------------------------------------------------
rules = {
    "V14 |z|>3": q("SELECT COUNT(*), SUM(is_fraud) FROM z WHERE ABS(z_v14) > 3")[0],
    "V17 |z|>3": q("SELECT COUNT(*), SUM(is_fraud) FROM z WHERE ABS(z_v17) > 3")[0],
    "Small→large\n(LAG)": q("SELECT SUM(small_then_large), SUM(small_then_large*is_fraud) FROM flags")[0],
    "Amount spike\n(trailing avg)": q("SELECT SUM(spike), SUM(spike*is_fraud) FROM flags")[0],
}
names = list(rules)
precision = [100.0 * c / f for f, c in rules.values()]
recall = [100.0 * c / n_fraud for f, c in rules.values()]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.5))
a1.bar(names, recall, color=FRAUD)
a1.set_ylabel("% of all frauds caught"); a1.set_title("Recall")
a2.bar(names, precision, color=LEGIT)
a2.axhline(base, color=GREY, ls="--", lw=1, label=f"base rate {base:.2f}%")
a2.legend(frameon=False, loc="upper right")
a2.set_ylabel("% of flagged that are fraud"); a2.set_title("Precision")
for ax, vals in ((a1, recall), (a2, precision)):
    ax.tick_params(axis="x", labelsize=8)
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.1f}%", ha="center", va="bottom", fontsize=9)
fig.suptitle("Z-score rules beat the LAG/LEAD rules")
save(fig, "2_rule_performance.png")

# 3. Fraud rate by time gap --------------------------------------------
rows = q("""SELECT CASE WHEN gap_s <= 1 THEN '0-1s' WHEN gap_s <= 5 THEN '2-5s' ELSE '6s+' END AS b,
                   COUNT(*), SUM(is_fraud), 100.0 * SUM(is_fraud) / COUNT(*)
            FROM flags WHERE gap_s IS NOT NULL GROUP BY 1 ORDER BY MIN(gap_s)""")
fig, ax = plt.subplots(figsize=(6, 4.5))
ax.bar([r[0] for r in rows], [r[3] for r in rows], color=FRAUD)
ax.axhline(base, color=GREY, ls="--", lw=1, label=f"base rate {base:.2f}%")
ax.legend(frameon=False, loc="upper left")
for i, r in enumerate(rows):
    ax.text(i, r[3], f"{r[3]:.2f}%\n({r[2]}/{r[1]:,})", ha="center", va="bottom", fontsize=8)
ax.set_ylim(0, max(r[3] for r in rows) * 1.3)
ax.set_xlabel("Gap since previous transaction"); ax.set_ylabel("Fraud rate (%)")
ax.set_title("Fraud rate rises with the gap")
save(fig, "3_fraud_rate_by_gap.png")

# 4. Fraud rate by hour -------------------------------------------------
rows = q("""SELECT CAST(time_sec / 3600 AS INTEGER) % 24 AS h, COUNT(*), SUM(is_fraud),
                   100.0 * SUM(is_fraud) / COUNT(*) FROM tx GROUP BY 1 ORDER BY 1""")
fig, ax = plt.subplots(figsize=(9, 4.5))
top = max(rows, key=lambda r: r[3])[0]
ax.bar([r[0] for r in rows], [r[3] for r in rows], color=[FRAUD if r[0] == top else LEGIT for r in rows])
ax.axhline(base, color=GREY, ls="--", lw=1, label=f"base rate {base:.2f}%")
ax.legend(frameon=False, loc="upper right")
ax.set_xticks(range(24))
ax.set_xlabel("Hour (hours since first transaction, mod 24)"); ax.set_ylabel("Fraud rate (%)")
ax.set_title(f"Fraud rate by hour (peak: hour {top})")
save(fig, "4_fraud_rate_by_hour.png")
