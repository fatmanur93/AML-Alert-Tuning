-- Rule 2, rapid movement: a large payment arrives and most of it leaves within 48 hours.
-- The self-join matches each incoming payment to what the same customer sent out afterwards.
CREATE OR REPLACE VIEW rapid_movement_activity AS
SELECT
    i.customer_id,
    i.transaction_id,
    i.transaction_ts,
    i.amount_gbp                                 AS amount_in,
    SUM(o.amount_gbp)                            AS amount_out_48h,
    SUM(o.amount_gbp) / i.amount_gbp             AS share_out_48h
FROM transactions AS i
JOIN transactions AS o
  ON  o.customer_id = i.customer_id
  AND o.direction = 'OUT'
  AND o.transaction_ts >  i.transaction_ts
  AND o.transaction_ts <= i.transaction_ts + INTERVAL 48 HOURS
WHERE i.direction = 'IN'
  AND i.amount_gbp >= 2000
GROUP BY i.customer_id, i.transaction_id, i.transaction_ts, i.amount_gbp;

CREATE OR REPLACE VIEW alerts_rapid_movement AS
SELECT customer_id, 'Rapid movement' AS rule_name, MIN(transaction_ts) AS first_alert_ts, MAX(share_out_48h) AS strength
FROM rapid_movement_activity
WHERE share_out_48h >= 0.7
GROUP BY customer_id;
