SET TimeZone = 'UTC';

CREATE OR REPLACE TEMP VIEW clean_events AS
SELECT * FROM read_parquet(__PARQUET_PATH__);

CREATE OR REPLACE TEMP TABLE coverage_bounds AS
WITH dates AS (
    SELECT min(event_date) AS coverage_start, max(event_date) AS coverage_end
    FROM clean_events
), weeks AS (
    SELECT coverage_start, coverage_end,
           CAST(date_trunc('week', coverage_start) AS DATE) AS first_week_start,
           CAST(date_trunc('week', coverage_end) AS DATE) AS last_week_start
    FROM dates
)
SELECT coverage_start, coverage_end, first_week_start, last_week_start,
       CAST(first_week_start + INTERVAL '7 days' AS DATE) AS first_complete_week,
       CAST(last_week_start - INTERVAL '7 days' AS DATE) AS last_complete_week
FROM weeks;

CREATE OR REPLACE TEMP TABLE user_first_event AS
SELECT user_id, min(event_week) AS cohort_week
FROM clean_events
GROUP BY user_id;

-- Exclude users whose cohort week is a partial edge week from headline cohorts.
CREATE OR REPLACE TEMP TABLE eligible_cohort_users AS
SELECT f.user_id, f.cohort_week
FROM user_first_event AS f
CROSS JOIN coverage_bounds AS b
WHERE f.cohort_week >= b.first_complete_week
  AND f.cohort_week <= b.last_complete_week;

CREATE OR REPLACE TEMP TABLE cohort_sizes AS
SELECT cohort_week, count(*)::BIGINT AS cohort_size
FROM eligible_cohort_users
GROUP BY cohort_week;

-- One row per user and fully observed calendar week; purchase retention counts
-- users with at least one purchase event during that week.
CREATE OR REPLACE TEMP TABLE user_week_activity AS
SELECT e.user_id, e.event_week,
       bool_or(e.event_type = 'purchase') AS purchased
FROM clean_events AS e
CROSS JOIN coverage_bounds AS b
WHERE e.event_week >= b.first_complete_week
  AND e.event_week <= b.last_complete_week
GROUP BY e.user_id, e.event_week;

CREATE OR REPLACE TEMP TABLE observed_cohort_activity AS
SELECT c.cohort_week,
       CAST(date_diff('day', c.cohort_week, a.event_week) / 7 AS INTEGER) AS week_number,
       count(*)::BIGINT AS active_users,
       count(*) FILTER (WHERE a.purchased)::BIGINT AS purchasing_users
FROM eligible_cohort_users AS c
JOIN user_week_activity AS a
  ON a.user_id = c.user_id
 AND a.event_week >= c.cohort_week
CROSS JOIN coverage_bounds AS b
WHERE a.event_week <= b.last_complete_week
GROUP BY c.cohort_week, week_number;

CREATE OR REPLACE TEMP TABLE cohort_week_grid AS
SELECT s.cohort_week, s.cohort_size, w.week_number
FROM cohort_sizes AS s
CROSS JOIN coverage_bounds AS b
CROSS JOIN UNNEST(range(0, 52)) AS w(week_number)
WHERE s.cohort_week + w.week_number * INTERVAL '7 days' <= b.last_complete_week;

CREATE OR REPLACE TEMP TABLE cohort_retention AS
SELECT g.cohort_week, g.week_number, g.cohort_size,
       coalesce(a.active_users, 0)::BIGINT AS active_users,
       coalesce(a.purchasing_users, 0)::BIGINT AS purchasing_users,
       coalesce(a.active_users, 0)::DOUBLE / nullif(g.cohort_size, 0) AS activity_retention,
       coalesce(a.purchasing_users, 0)::DOUBLE / nullif(g.cohort_size, 0) AS purchase_retention
FROM cohort_week_grid AS g
LEFT JOIN observed_cohort_activity AS a USING (cohort_week, week_number);

CREATE OR REPLACE TEMP TABLE cohort_headline AS
SELECT week_number,
       count(*)::BIGINT AS eligible_cohorts,
       sum(cohort_size)::BIGINT AS eligible_users,
       sum(active_users)::BIGINT AS active_users,
       sum(purchasing_users)::BIGINT AS purchasing_users,
       sum(active_users)::DOUBLE / nullif(sum(cohort_size), 0) AS activity_retention,
       sum(purchasing_users)::DOUBLE / nullif(sum(cohort_size), 0) AS purchase_retention
FROM cohort_retention
GROUP BY week_number
ORDER BY week_number;

CREATE OR REPLACE TEMP TABLE cohort_summary AS
SELECT 'coverage_start' AS metric, CAST(coverage_start AS VARCHAR) AS value FROM coverage_bounds
UNION ALL SELECT 'coverage_end', CAST(coverage_end AS VARCHAR) FROM coverage_bounds
UNION ALL SELECT 'first_incomplete_week_start', CAST(first_week_start AS VARCHAR) FROM coverage_bounds
UNION ALL SELECT 'last_incomplete_week_start', CAST(last_week_start AS VARCHAR) FROM coverage_bounds
UNION ALL SELECT 'first_complete_week_start', CAST(first_complete_week AS VARCHAR) FROM coverage_bounds
UNION ALL SELECT 'last_complete_week_start', CAST(last_complete_week AS VARCHAR) FROM coverage_bounds
UNION ALL SELECT 'complete_cohort_weeks', CAST(count(*) AS VARCHAR) FROM cohort_sizes
UNION ALL SELECT 'eligible_cohort_users', CAST(count(*) AS VARCHAR) FROM eligible_cohort_users
UNION ALL SELECT 'users_in_incomplete_cohort_weeks',
    CAST((SELECT count(*) FROM user_first_event) - (SELECT count(*) FROM eligible_cohort_users) AS VARCHAR);
