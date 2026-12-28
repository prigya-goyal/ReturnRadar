-- Question: how many items were bought in each period, and what share came back?
SELECT
    period,
    COUNT(*)                          AS purchases,
    SUM(is_returned)                  AS returns,
    ROUND(100.0 * AVG(is_returned), 1) AS return_rate
FROM purchases
GROUP BY period;
