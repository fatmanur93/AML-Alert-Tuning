-- Rule 1, structuring: several cash deposits just under 10,000 within 7 days.
-- For each deposit, the window looks back 7 days and counts similar deposits.
CREATE OR REPLACE VIEW structuring_activity AS
SELECT
    customer_id,
    transaction_ts,
    COUNT(*) OVER last_7_days        AS deposits_7d,
    SUM(amount_gbp) OVER last_7_days AS amount_7d
FROM transactions
WHERE channel = 'Cash'
  AND direction = 'IN'
  AND amount_gbp BETWEEN 7500 AND 9999.99
WINDOW last_7_days AS (
    PARTITION BY customer_id
    ORDER BY transaction_ts
    RANGE BETWEEN INTERVAL 7 DAYS PRECEDING AND CURRENT ROW
);

CREATE OR REPLACE VIEW alerts_structuring AS
SELECT customer_id, 'Structuring' AS rule_name, MIN(transaction_ts) AS first_alert_ts, MAX(deposits_7d) AS strength
FROM structuring_activity
WHERE deposits_7d >= 3
GROUP BY customer_id;
