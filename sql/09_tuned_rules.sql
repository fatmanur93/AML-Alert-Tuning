-- Tuned version of the rules, based on what 07 and 08 showed:
--   * Rapid movement: lower the share from 70% to 50% (mules often split the money),
--     but ignore payments to solicitors (house purchases caused most false positives).
--   * Many senders: also require 1,500 in total, so small club collections do not alert.
--   * Structuring: unchanged.
WITH rapid_tuned AS (
    SELECT i.customer_id, i.transaction_id
    FROM transactions AS i
    JOIN transactions AS o
      ON  o.customer_id = i.customer_id
      AND o.direction = 'OUT'
      AND o.counterparty_id <> 'SOLICITOR'
      AND o.transaction_ts >  i.transaction_ts
      AND o.transaction_ts <= i.transaction_ts + INTERVAL 48 HOURS
    WHERE i.direction = 'IN'
      AND i.amount_gbp >= 2000
    GROUP BY i.customer_id, i.transaction_id, i.amount_gbp
    HAVING SUM(o.amount_gbp) / i.amount_gbp >= 0.5
),
original AS (
    SELECT customer_id FROM alerts_structuring
    UNION
    SELECT customer_id FROM alerts_rapid_movement
    UNION
    SELECT customer_id FROM alerts_many_senders
),
tuned AS (
    SELECT customer_id FROM alerts_structuring
    UNION
    SELECT customer_id FROM rapid_tuned
    UNION
    SELECT customer_id FROM many_senders_activity WHERE senders_7d >= 7 AND amount_7d >= 1500
),
both_versions AS (
    SELECT 'Original' AS version, customer_id FROM original
    UNION ALL
    SELECT 'Tuned', customer_id FROM tuned
)
SELECT
    v.version,
    COUNT(*)                                          AS customers_alerted,
    SUM(c.is_suspicious)                              AS truly_suspicious,
    COUNT(*) - SUM(c.is_suspicious)                   AS false_positives,
    ROUND(100.0 * SUM(c.is_suspicious) / COUNT(*), 1) AS precision_pct,
    ROUND(100.0 * SUM(c.is_suspicious)
          / (SELECT SUM(is_suspicious) FROM customers), 1) AS recall_pct
FROM both_versions AS v
JOIN customers AS c ON c.customer_id = v.customer_id
GROUP BY v.version
ORDER BY v.version;
