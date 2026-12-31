-- Question: can we trust the extract before we build alerts on it?
SELECT
    COUNT(*)                                             AS total_rows,
    COUNT(DISTINCT transaction_id)                       AS unique_transactions,
    COUNT(*) - COUNT(DISTINCT transaction_id)            AS duplicate_rows,
    SUM(CASE WHEN country IS NULL THEN 1 ELSE 0 END)     AS missing_country,
    SUM(CASE WHEN channel = LOWER(channel) THEN 1 ELSE 0 END) AS channel_wrong_case,
    SUM(CASE WHEN amount_gbp <= 0 THEN 1 ELSE 0 END)     AS non_positive_amounts,
    SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS no_matching_customer
FROM raw_transactions AS t
LEFT JOIN customers AS c ON c.customer_id = t.customer_id;
