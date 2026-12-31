-- Keep one row per transaction and make the text values consistent.
CREATE OR REPLACE VIEW transactions AS
WITH numbered AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY transaction_id ORDER BY transaction_ts) AS row_num
    FROM raw_transactions
)
SELECT
    transaction_id,
    customer_id,
    transaction_ts,
    direction,
    CASE LOWER(channel)
        WHEN 'cash'           THEN 'Cash'
        WHEN 'card'           THEN 'Card'
        WHEN 'faster payment' THEN 'Faster Payment'
        WHEN 'international'  THEN 'International'
    END                          AS channel,
    amount_gbp,
    counterparty_id,
    COALESCE(country, 'UNKNOWN') AS country
FROM numbered
WHERE row_num = 1;
