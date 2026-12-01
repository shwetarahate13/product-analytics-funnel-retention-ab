SET TimeZone = 'UTC';

CREATE OR REPLACE TEMP VIEW source_rows AS
__SOURCE_RELATION__;

-- Hash on the user identifier so every event for an included user is retained.
CREATE OR REPLACE TEMP TABLE sampled_raw AS
SELECT event_time, event_type, product_id, category_id, category_code,
       brand, price, user_id, user_session, source_file
FROM source_rows
WHERE user_id IS NOT NULL
  AND try_cast(user_id AS BIGINT) IS NOT NULL
  AND hash(user_id) % 20 = 0;

CREATE OR REPLACE TEMP VIEW valid_event_type AS
SELECT * FROM sampled_raw
WHERE lower(trim(event_type)) IN ('view', 'cart', 'remove_from_cart', 'purchase');

CREATE OR REPLACE TEMP VIEW valid_keys AS
SELECT * FROM valid_event_type
WHERE nullif(trim(product_id), '') IS NOT NULL
  AND nullif(trim(category_id), '') IS NOT NULL
  AND nullif(trim(user_id), '') IS NOT NULL
  AND nullif(trim(user_session), '') IS NOT NULL;

CREATE OR REPLACE TEMP VIEW valid_timestamp AS
SELECT *, try_cast(event_time AS TIMESTAMPTZ) AS event_ts
FROM valid_keys
WHERE try_cast(event_time AS TIMESTAMPTZ) IS NOT NULL;

CREATE OR REPLACE TEMP VIEW valid_price AS
SELECT *, try_cast(price AS DOUBLE) AS price_value
FROM valid_timestamp
WHERE try_cast(price AS DOUBLE) > 0
  AND isfinite(try_cast(price AS DOUBLE));

CREATE OR REPLACE TEMP TABLE clean_candidates AS
SELECT event_ts AS event_time,
       lower(trim(event_type)) AS event_type,
       trim(product_id) AS product_id,
       trim(category_id) AS category_id,
       coalesce(nullif(lower(trim(category_code)), ''), 'unknown') AS category_code,
       coalesce(nullif(lower(trim(brand)), ''), 'unknown') AS brand,
       price_value AS price,
       trim(user_id) AS user_id,
       trim(user_session) AS user_session,
       CAST(event_ts AS DATE) AS event_date,
       CAST(date_trunc('week', event_ts) AS DATE) AS event_week,
       split_part(coalesce(nullif(lower(trim(category_code)), ''), 'unknown'), '.', 1) AS category_main
FROM valid_price;

-- DISTINCT covers the event fields only; source-file provenance must not turn
-- otherwise identical source records into different events.
CREATE OR REPLACE TEMP TABLE cleaned_events AS
SELECT DISTINCT event_time, event_type, product_id, category_id, category_code,
       brand, price, user_id, user_session, event_date, event_week, category_main
FROM clean_candidates;

CREATE OR REPLACE TEMP TABLE cleaning_log AS
SELECT 'sampled_rows_before_cleaning' AS metric, count(*)::BIGINT AS row_count
FROM sampled_raw
UNION ALL
SELECT 'sampled_users', count(DISTINCT user_id)::BIGINT FROM sampled_raw
UNION ALL
SELECT 'dropped_invalid_event_type',
       (SELECT count(*) FROM sampled_raw) - (SELECT count(*) FROM valid_event_type)
UNION ALL
SELECT 'dropped_missing_keys',
       (SELECT count(*) FROM valid_event_type) - (SELECT count(*) FROM valid_keys)
UNION ALL
SELECT 'dropped_invalid_timestamp',
       (SELECT count(*) FROM valid_keys) - (SELECT count(*) FROM valid_timestamp)
UNION ALL
SELECT 'dropped_invalid_price',
       (SELECT count(*) FROM valid_timestamp) - (SELECT count(*) FROM valid_price)
UNION ALL
SELECT 'dropped_exact_duplicates',
       (SELECT count(*) FROM clean_candidates) - (SELECT count(*) FROM cleaned_events)
UNION ALL
SELECT 'cleaned_rows', count(*)::BIGINT FROM cleaned_events
UNION ALL
SELECT 'sampled_rows_' || source_file, count(*)::BIGINT
FROM sampled_raw
GROUP BY source_file;
