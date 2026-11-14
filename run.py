"""Run the project:  python run.py
Uses data/creditcard.csv (real Kaggle file) if present, otherwise creates a small synthetic one.
"""
import csv, random, re, sqlite3, time
from pathlib import Path

root = Path(__file__).parent
csv_path = root / "data" / "creditcard.csv"

# 1. data -------------------------------------------------------------
if not csv_path.exists():
    random.seed(1)
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Time", "V14", "V17", "Amount", "Class"])
        for i in range(50_000):
            fraud = random.random() < 0.003
            w.writerow([i * 3 + random.randint(0, 2),
                        round(random.gauss(-6 if fraud else 0, 1.5 if fraud else 1), 4),
                        round(random.gauss(-6 if fraud else 0, 2 if fraud else 1), 4),
                        round(random.lognormvariate(3, 1.4), 2) if not fraud else round(random.lognormvariate(4, 1.8), 2),
                        int(fraud)])
    print("(no real data found - made synthetic data/creditcard.csv)\n")

# 2. load -------------------------------------------------------------
db = root / "fraud.db"
db.unlink(missing_ok=True)
con = sqlite3.connect(db)
con.execute("CREATE TABLE tx (time_sec INTEGER, amount REAL, v14 REAL, v17 REAL, is_fraud INTEGER)")
with open(csv_path, newline="") as f:
    r = csv.DictReader(f)
    con.executemany("INSERT INTO tx VALUES (?,?,?,?,?)",
                    ((int(float(x["Time"])), float(x["Amount"]), float(x["V14"]), float(x["V17"]), int(x["Class"])) for x in r))
con.commit()

# 3. run SQL blocks ---------------------------------------------------
text = (root / "sql" / "fraud_detection.sql").read_text()
for m in re.finditer(r"^-- name: ([^\n]+)\n(.*?)(?=^-- name: |\Z)", text, re.S | re.M):
    print("==", m.group(1))
    body, cur = m.group(2), ""
    for line in body.splitlines(keepends=True):
        cur += line
        if sqlite3.complete_statement(cur):
            c = con.execute(cur)
            if c.description:
                print("  ", [d[0] for d in c.description])
                for row in c.fetchall():
                    print("  ", row)
            cur = ""
    print()

# 4. indexing demo ----------------------------------------------------
q = "SELECT COUNT(*) FROM tx WHERE is_fraud = 1 AND amount > 100"
def ms():
    t = time.perf_counter()
    for _ in range(200): con.execute(q).fetchall()
    return (time.perf_counter() - t) * 1000 / 200
before = ms()
print("== Indexing demo:", q)
print("   plan before:", con.execute("EXPLAIN QUERY PLAN " + q).fetchall()[0][3])
con.execute("CREATE INDEX ix_fraud ON tx (amount) WHERE is_fraud = 1")  # partial index: only fraud rows
after = ms()
print("   plan after: ", con.execute("EXPLAIN QUERY PLAN " + q).fetchall()[0][3])
print(f"   {before:.3f} ms -> {after:.3f} ms per query ({before / after:.0f}x faster)")
