/*
05_retention_decision.sql
Dialect: SQLite. Input: telco_customer_churn_clean, one row per customer.

Decision: should a guided onboarding test exclude new month-to-month
fiber customers outside the four-criterion priority rule?

Priority = month-to-month fiber, electronic check, no technical support.
Early fiber = month-to-month fiber with 0-12 months of recorded tenure.
Churn is a snapshot flag. These comparisons describe the sample and
cannot measure future churn, prevented departures or a treatment effect.
*/

-- 1. Compare customers inside and outside the rule within the same pool.
-- The four pools overlap. Read each row separately.
WITH base AS (
    SELECT
        CAST(flag_priority_segment AS INTEGER) AS priority,
        CAST(flag_month_to_month AS INTEGER)
            * CAST(flag_fiber_optic AS INTEGER) AS monthly_fiber,
        CAST(tenure AS INTEGER) AS months,
        CAST(is_churned AS INTEGER) AS departed,
        CAST(ROUND(CAST(MonthlyCharges AS REAL) * 100) AS INTEGER) AS cents
    FROM telco_customer_churn_clean
),
pools(seq, pool) AS (
    VALUES (1, 'All customers'),
           (2, 'Monthly fiber'),
           (3, 'Monthly fiber, 0-12 months'),
           (4, 'Monthly fiber, 13+ months')
),
groups_by_pool AS (
    SELECT
        seq, pool, priority,
        COUNT(*) AS customers,
        SUM(departed) AS exits,
        AVG(departed) AS rate,
        SUM(departed * cents) / 100.0 AS exposure
    FROM pools
    JOIN base ON seq = 1
        OR (seq = 2 AND monthly_fiber = 1)
        OR (seq = 3 AND monthly_fiber = 1 AND months BETWEEN 0 AND 12)
        OR (seq = 4 AND monthly_fiber = 1 AND months >= 13)
    GROUP BY seq, pool, priority
)
SELECT
    p.pool,
    p.customers AS priority_customers,
    p.exits AS priority_exits,
    ROUND(100 * p.rate, 2) AS priority_churn_pct,
    p.exposure AS priority_exposed_mrr,
    o.customers AS other_customers,
    o.exits AS other_exits,
    ROUND(100 * o.rate, 2) AS other_churn_pct,
    o.exposure AS other_exposed_mrr,
    ROUND(100 * (p.rate - o.rate), 2) AS churn_gap_pp,
    ROUND(p.rate / NULLIF(o.rate, 0), 2) AS churn_rate_ratio,
    ROUND(100.0 * o.exits / NULLIF(p.exits + o.exits, 0), 2)
        AS pct_of_pool_exits_outside_rule
FROM groups_by_pool AS p
JOIN groups_by_pool AS o ON o.seq = p.seq AND o.priority = 0
WHERE p.priority = 1
ORDER BY p.seq;

-- In the 0-12 month pool, the rule misses 217 of 643 departures
-- (33.75%). Churn is 72.33% inside the rule and 66.36% outside it.

-- 2. Compare coverage of two rules and their union. Membership is
-- evaluated once per customer for each scenario. Never add rows.
WITH base AS (
    SELECT
        CAST(flag_priority_segment AS INTEGER) AS priority,
        CAST(flag_first_12m_mtm_fiber AS INTEGER) AS early,
        CAST(is_churned AS INTEGER) AS departed,
        CAST(ROUND(CAST(MonthlyCharges AS REAL) * 100) AS INTEGER) AS cents
    FROM telco_customer_churn_clean
),
totals AS (
    SELECT COUNT(*) AS customers, SUM(departed) AS exits,
           SUM(departed * cents) AS exposure_cents
    FROM base
),
rules(seq, scenario) AS (
    VALUES (1, 'Priority'),
           (2, 'Early fiber'),
           (3, 'Both rules'),
           (4, 'Additional early fiber outside priority'),
           (5, 'Either rule, counted once')
),
coverage AS (
    SELECT seq, scenario,
           COUNT(*) AS customers, SUM(departed) AS exits,
           SUM(departed * cents) AS exposure_cents
    FROM rules
    JOIN base ON (seq = 1 AND priority = 1)
        OR (seq = 2 AND early = 1)
        OR (seq = 3 AND priority = 1 AND early = 1)
        OR (seq = 4 AND priority = 0 AND early = 1)
        OR (seq = 5 AND (priority = 1 OR early = 1))
    GROUP BY seq, scenario
)
SELECT
    c.scenario,
    c.customers,
    c.exits,
    c.customers - c.exits AS active_in_snapshot,
    ROUND(100.0 * c.exits / c.customers, 2) AS churn_pct,
    ROUND(100.0 * c.customers / t.customers, 2) AS share_of_all_customers_pct,
    ROUND(100.0 * c.exits / NULLIF(t.exits, 0), 2) AS share_of_all_exits_pct,
    c.exposure_cents / 100.0 AS exposed_mrr,
    ROUND(100.0 * c.exposure_cents / NULLIF(t.exposure_cents, 0), 2)
        AS share_of_all_exposed_mrr_pct
FROM coverage AS c
CROSS JOIN totals AS t
ORDER BY c.seq;

-- Either rule: 1,465 customers, 933 departures, 532 active in this file.
-- The 933 departures represent 49.92% of all exits and $79,452.05
-- in monthly charges. The proposed pilot needs fresh eligibility data.
