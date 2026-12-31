-- Question: how good is each rule?
-- precision = share of alerted customers who are really suspicious
-- recall    = share of all suspicious customers the rule finds
WITH alerts AS (
    SELECT * FROM alerts_structuring
    UNION ALL
    SELECT * FROM alerts_rapid_movement
    UNION ALL
    SELECT * FROM alerts_many_senders
),
per_rule AS (
    SELECT rule_name, customer_id FROM alerts
    UNION ALL
    SELECT DISTINCT 'All rules together', customer_id FROM alerts
)
SELECT
    p.rule_name,
    COUNT(*)                                                    AS customers_alerted,
    SUM(c.is_suspicious)                                        AS truly_suspicious,
    COUNT(*) - SUM(c.is_suspicious)                             AS false_positives,
    ROUND(100.0 * SUM(c.is_suspicious) / COUNT(*), 1)           AS precision_pct,
    ROUND(100.0 * SUM(c.is_suspicious)
          / (SELECT SUM(is_suspicious) FROM customers), 1)      AS recall_pct
FROM per_rule AS p
JOIN customers AS c ON c.customer_id = p.customer_id
GROUP BY p.rule_name
ORDER BY p.rule_name = 'All rules together', p.rule_name;
