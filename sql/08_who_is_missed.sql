-- Question: which kinds of behaviour do the rules catch, and which do they miss?
WITH alerted AS (
    SELECT customer_id FROM alerts_structuring
    UNION
    SELECT customer_id FROM alerts_rapid_movement
    UNION
    SELECT customer_id FROM alerts_many_senders
)
SELECT
    c.behaviour,
    MAX(c.is_suspicious)                                                  AS is_suspicious,
    COUNT(*)                                                              AS customers,
    COUNT(a.customer_id)                                                  AS alerted,
    ROUND(100.0 * COUNT(a.customer_id) / COUNT(*), 1)                     AS alerted_pct
FROM customers AS c
LEFT JOIN alerted AS a ON a.customer_id = c.customer_id
GROUP BY c.behaviour
ORDER BY is_suspicious DESC, alerted_pct DESC, c.behaviour;
