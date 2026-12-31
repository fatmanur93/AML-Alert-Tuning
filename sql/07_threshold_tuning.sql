-- Question: what happens to each rule if we move its threshold?
WITH customer_strength AS (
    SELECT 'Structuring' AS rule_name, customer_id, MAX(deposits_7d) AS strength
    FROM structuring_activity GROUP BY customer_id
    UNION ALL
    SELECT 'Rapid movement', customer_id, MAX(share_out_48h)
    FROM rapid_movement_activity GROUP BY customer_id
    UNION ALL
    SELECT 'Many senders', customer_id, MAX(senders_7d)
    FROM many_senders_activity GROUP BY customer_id
),
thresholds(rule_name, threshold) AS (
    VALUES ('Structuring', 1), ('Structuring', 2), ('Structuring', 3), ('Structuring', 4), ('Structuring', 5),
           ('Rapid movement', 0.5), ('Rapid movement', 0.6), ('Rapid movement', 0.7), ('Rapid movement', 0.8), ('Rapid movement', 0.9),
           ('Many senders', 4), ('Many senders', 5), ('Many senders', 6), ('Many senders', 7), ('Many senders', 8), ('Many senders', 10)
)
SELECT
    t.rule_name,
    t.threshold,
    COUNT(*)                                          AS customers_alerted,
    SUM(c.is_suspicious)                              AS truly_suspicious,
    COUNT(*) - SUM(c.is_suspicious)                   AS false_positives,
    ROUND(100.0 * SUM(c.is_suspicious) / COUNT(*), 1) AS precision_pct
FROM thresholds AS t
JOIN customer_strength AS s
  ON  s.rule_name = t.rule_name
  AND s.strength >= t.threshold
JOIN customers AS c ON c.customer_id = s.customer_id
GROUP BY t.rule_name, t.threshold
ORDER BY t.rule_name, t.threshold;
