-- Credit Card Fraud Detection (SQL). Table: tx(time_sec, amount, v14, v17, is_fraud)
-- Each "-- name:" block is run by run.py and printed.

-- name: 1. Class balance
SELECT is_fraud, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 3) AS pct
FROM tx GROUP BY is_fraud;

-- name: 2. LAG/LEAD flags - tiny charge followed by a big one (card testing), or amount spike
CREATE TABLE flags AS
SELECT time_sec, amount, is_fraud,
       LAG(amount)  OVER w AS prev_amount,
       LEAD(amount) OVER w AS next_amount,
       time_sec - LAG(time_sec) OVER w AS gap_s,
       CASE WHEN LAG(amount) OVER w < 2 AND amount >= 100 THEN 1 ELSE 0 END AS small_then_large,
       CASE WHEN amount > 8 * AVG(amount) OVER (ORDER BY time_sec ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING)
             AND amount >= 200 THEN 1 ELSE 0 END AS spike
FROM tx
WINDOW w AS (ORDER BY time_sec);

SELECT 'small_then_large' AS flag, SUM(small_then_large) AS flagged,
       SUM(small_then_large * is_fraud) AS caught FROM flags
UNION ALL
SELECT 'spike', SUM(spike), SUM(spike * is_fraud) FROM flags;

-- name: 3. Z-score outliers with window functions (V14 and V17)
CREATE TABLE z AS
SELECT time_sec, is_fraud,
       (v14 - AVG(v14) OVER ()) / SQRT(AVG(v14 * v14) OVER () - AVG(v14) OVER () * AVG(v14) OVER ()) AS z_v14,
       (v17 - AVG(v17) OVER ()) / SQRT(AVG(v17 * v17) OVER () - AVG(v17) OVER () * AVG(v17) OVER ()) AS z_v17
FROM tx;

SELECT 'V14 |z|>3' AS rule, COUNT(*) AS flagged, SUM(is_fraud) AS fraud_caught,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 1) AS precision_pct
FROM z WHERE ABS(z_v14) > 3
UNION ALL
SELECT 'V17 |z|>3', COUNT(*), SUM(is_fraud), ROUND(100.0 * SUM(is_fraud) / COUNT(*), 1)
FROM z WHERE ABS(z_v17) > 3;

-- name: 4. Time-gap analysis - gap since previous transaction, fraud rate by gap bucket
SELECT CASE WHEN gap_s <= 1 THEN '0-1s' WHEN gap_s <= 5 THEN '2-5s' ELSE '6s+' END AS gap_bucket,
       COUNT(*) AS n, SUM(is_fraud) AS fraud,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 3) AS fraud_rate_pct
FROM flags WHERE gap_s IS NOT NULL
GROUP BY 1 ORDER BY MIN(gap_s);

-- name: 5. Time-gap analysis - hours with highest fraud rate
SELECT CAST(time_sec / 3600 AS INTEGER) % 24 AS hour, COUNT(*) AS n, SUM(is_fraud) AS fraud,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 3) AS fraud_rate_pct
FROM tx GROUP BY 1 ORDER BY fraud_rate_pct DESC LIMIT 5;

-- name: 6. Indexing - query plan before and after (see run.py for timing)
SELECT COUNT(*) AS fraud_rows, ROUND(AVG(amount), 2) AS avg_amount FROM tx WHERE is_fraud = 1;
