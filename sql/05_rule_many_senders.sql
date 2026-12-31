-- Rule 3, many senders: a personal account is paid by many different people within 7 days.
CREATE OR REPLACE VIEW many_senders_activity AS
SELECT
    a.customer_id,
    a.transaction_ts,
    COUNT(DISTINCT b.counterparty_id) AS senders_7d,
    SUM(b.amount_gbp)                 AS amount_7d
FROM transactions AS a
JOIN customers AS c
  ON  c.customer_id = a.customer_id
  AND c.customer_type = 'Personal'
JOIN transactions AS b
  ON  b.customer_id = a.customer_id
  AND b.direction = 'IN'
  AND b.channel = 'Faster Payment'
  AND b.transaction_ts BETWEEN a.transaction_ts - INTERVAL 7 DAYS AND a.transaction_ts
WHERE a.direction = 'IN'
  AND a.channel = 'Faster Payment'
GROUP BY a.customer_id, a.transaction_id, a.transaction_ts;

CREATE OR REPLACE VIEW alerts_many_senders AS
SELECT customer_id, 'Many senders' AS rule_name, MIN(transaction_ts) AS first_alert_ts, MAX(senders_7d) AS strength
FROM many_senders_activity
WHERE senders_7d >= 7
GROUP BY customer_id;
