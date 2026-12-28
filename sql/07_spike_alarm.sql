-- Question: on which days does a brand return clearly more than it normally does?
-- Input:  daily (day, brand, items, returned), one row per brand and day, from the simulated store.
-- recent = the last 7 days.  normal = the 28 days before those 7.
-- An alarm needs all three: enough items, at least :min_points percentage points above
-- normal, and a jump too large to be chance (z-score above :min_z).
WITH sums AS (
    SELECT
        day, brand,
        SUM(items)    OVER recent AS recent_items,
        SUM(returned) OVER recent AS recent_returned,
        SUM(items)    OVER normal AS normal_items,
        SUM(returned) OVER normal AS normal_returned,
        COUNT(*)      OVER normal AS normal_days
    FROM daily
    WINDOW
        recent AS (PARTITION BY brand ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW),
        normal AS (PARTITION BY brand ORDER BY day ROWS BETWEEN 34 PRECEDING AND 7 PRECEDING)
),
rates AS (
    SELECT
        day, brand, recent_items, normal_items, normal_days,
        1.0 * recent_returned / recent_items AS recent_rate,
        1.0 * normal_returned / normal_items AS normal_rate
    FROM sums
)
SELECT
    day, brand, recent_rate, normal_rate,
    normal_days = 28
        AND recent_items >= 100
        AND recent_rate - normal_rate >= :min_points / 100.0
        -- (difference / standard error) > z, squared on both sides because SQLite may lack SQRT
        AND (recent_rate - normal_rate) * (recent_rate - normal_rate)
            > :min_z * :min_z * normal_rate * (1 - normal_rate) * (1.0 / recent_items + 1.0 / normal_items)
        AS is_alarm
FROM rates
ORDER BY brand, day;
