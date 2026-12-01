SET TimeZone = 'UTC';

CREATE OR REPLACE TEMP VIEW clean_events AS
SELECT * FROM read_parquet(__PARQUET_PATH__);

-- Session identity includes user_id because session tokens are not assumed
-- globally unique. Session attributes come from the first view, falling back
-- to the first event when no view exists.
CREATE OR REPLACE TEMP TABLE session_facts AS
WITH rollup AS (
    SELECT user_id,
           user_session,
           min(event_time) AS first_event,
           min(event_time) FILTER (WHERE event_type = 'view') AS first_view,
           min(event_time) FILTER (WHERE event_type = 'cart') AS first_cart,
           min(event_time) FILTER (WHERE event_type = 'purchase') AS first_purchase,
           first(event_week ORDER BY event_time, event_type, product_id) AS event_week,
           coalesce(
               first(category_main ORDER BY event_time, product_id) FILTER (WHERE event_type = 'view'),
               first(category_main ORDER BY event_time, event_type, product_id)
           ) AS category_main,
           coalesce(
               first(brand ORDER BY event_time, product_id) FILTER (WHERE event_type = 'view'),
               first(brand ORDER BY event_time, event_type, product_id)
           ) AS brand,
           coalesce(
               first(price ORDER BY event_time, product_id) FILTER (WHERE event_type = 'view'),
               first(price ORDER BY event_time, event_type, product_id)
           ) AS session_price
    FROM clean_events
    GROUP BY user_id, user_session
)
SELECT *,
       first_view IS NOT NULL AS has_view,
       first_cart IS NOT NULL AS has_cart,
       first_purchase IS NOT NULL AS has_purchase,
       first_view IS NOT NULL AND first_cart IS NOT NULL
           AND first_view < first_cart AS strict_cart,
       first_view IS NOT NULL AND first_cart IS NOT NULL AND first_purchase IS NOT NULL
           AND first_view < first_cart AND first_cart < first_purchase AS strict_purchase
FROM rollup;

CREATE OR REPLACE TEMP TABLE price_quartile_bounds AS
SELECT count(*)::BIGINT AS sessions_with_price,
       quantile_cont(session_price, 0.25) AS p25,
       quantile_cont(session_price, 0.50) AS p50,
       quantile_cont(session_price, 0.75) AS p75
FROM session_facts;

CREATE OR REPLACE TEMP TABLE top_categories AS
SELECT category_main, count(*)::BIGINT AS session_count
FROM session_facts
GROUP BY category_main
ORDER BY session_count DESC, category_main
LIMIT 8;

CREATE OR REPLACE TEMP TABLE top_brands AS
SELECT brand, count(*)::BIGINT AS session_count
FROM session_facts
GROUP BY brand
HAVING count(*) >= __MIN_BRAND_SESSIONS__
ORDER BY session_count DESC, brand
LIMIT 10;

CREATE OR REPLACE TEMP VIEW classified_sessions AS
SELECT s.*,
       CASE WHEN session_price <= q.p25 THEN 'Q1'
            WHEN session_price <= q.p50 THEN 'Q2'
            WHEN session_price <= q.p75 THEN 'Q3'
            ELSE 'Q4' END AS price_band
FROM session_facts AS s
CROSS JOIN price_quartile_bounds AS q;

CREATE OR REPLACE TEMP TABLE segment_membership AS
SELECT 'category_main' AS segment_type, s.category_main AS segment_value,
       s.user_id, s.user_session, s.has_view, s.has_cart, s.has_purchase,
       s.strict_cart, s.strict_purchase
FROM classified_sessions AS s
JOIN top_categories AS t USING (category_main)
UNION ALL
SELECT 'brand', s.brand, s.user_id, s.user_session, s.has_view, s.has_cart,
       s.has_purchase, s.strict_cart, s.strict_purchase
FROM classified_sessions AS s
JOIN top_brands AS t USING (brand)
UNION ALL
SELECT 'price_band', s.price_band, s.user_id, s.user_session, s.has_view,
       s.has_cart, s.has_purchase, s.strict_cart, s.strict_purchase
FROM classified_sessions AS s
UNION ALL
SELECT 'week', CAST(s.event_week AS VARCHAR), s.user_id, s.user_session,
       s.has_view, s.has_cart, s.has_purchase, s.strict_cart, s.strict_purchase
FROM classified_sessions AS s;

CREATE OR REPLACE TEMP VIEW all_membership AS
SELECT 'overall' AS segment_type, 'all_sessions' AS segment_value,
       user_id, user_session, has_view, has_cart, has_purchase,
       strict_cart, strict_purchase
FROM session_facts
UNION ALL
SELECT * FROM segment_membership;

CREATE OR REPLACE TEMP TABLE base_counts AS
SELECT segment_type, segment_value, count(*)::BIGINT AS base_sessions
FROM all_membership
GROUP BY segment_type, segment_value;

CREATE OR REPLACE TEMP TABLE funnel_stage_counts AS
SELECT segment_type, segment_value, 'any_order' AS funnel_type,
       1 AS stage_order, 'view' AS stage, count(*) FILTER (WHERE has_view)::BIGINT AS sessions
FROM all_membership GROUP BY segment_type, segment_value
UNION ALL
SELECT segment_type, segment_value, 'any_order', 2, 'cart',
       count(*) FILTER (WHERE has_cart)::BIGINT
FROM all_membership GROUP BY segment_type, segment_value
UNION ALL
SELECT segment_type, segment_value, 'any_order', 3, 'purchase',
       count(*) FILTER (WHERE has_purchase)::BIGINT
FROM all_membership GROUP BY segment_type, segment_value
UNION ALL
SELECT segment_type, segment_value, 'strict_order', 1, 'view',
       count(*) FILTER (WHERE has_view)::BIGINT
FROM all_membership GROUP BY segment_type, segment_value
UNION ALL
SELECT segment_type, segment_value, 'strict_order', 2, 'cart_after_view',
       count(*) FILTER (WHERE strict_cart)::BIGINT
FROM all_membership GROUP BY segment_type, segment_value
UNION ALL
SELECT segment_type, segment_value, 'strict_order', 3, 'purchase_after_order',
       count(*) FILTER (WHERE strict_purchase)::BIGINT
FROM all_membership GROUP BY segment_type, segment_value;

CREATE OR REPLACE TEMP TABLE funnel_results AS
WITH lagged AS (
    SELECT s.*, b.base_sessions,
           lag(s.sessions) OVER (
               PARTITION BY s.segment_type, s.segment_value, s.funnel_type
               ORDER BY s.stage_order
           ) AS previous_stage_sessions
    FROM funnel_stage_counts AS s
    JOIN base_counts AS b USING (segment_type, segment_value)
),
rates AS (
    SELECT *,
           CASE WHEN stage_order = 1 OR coalesce(previous_stage_sessions, 0) = 0
                THEN base_sessions ELSE previous_stage_sessions
           END AS conversion_denominator_sessions,
           CASE WHEN stage_order = 1 THEN 'segment_base'
                WHEN coalesce(previous_stage_sessions, 0) = 0 THEN 'segment_base_fallback'
                ELSE 'previous_stage'
           END AS conversion_basis
    FROM lagged
)
SELECT segment_type, segment_value, funnel_type, stage_order, stage,
       sessions, base_sessions, conversion_denominator_sessions, conversion_basis,
       sessions::DOUBLE / nullif(conversion_denominator_sessions, 0) AS conversion_from_previous,
       1.0 - conversion_from_previous AS dropoff_from_previous
FROM rates;

CREATE OR REPLACE TEMP TABLE purchase_sessions_without_view AS
SELECT count(*) FILTER (WHERE has_purchase AND NOT has_view)::BIGINT
           AS purchase_sessions_without_view,
       count(*) FILTER (WHERE has_purchase)::BIGINT AS all_purchase_sessions,
       count(*)::BIGINT AS total_sessions,
       count(*) FILTER (WHERE has_purchase AND NOT has_view)::DOUBLE
           / nullif(count(*) FILTER (WHERE has_purchase), 0)
           AS share_of_purchase_sessions_without_view
FROM session_facts;
