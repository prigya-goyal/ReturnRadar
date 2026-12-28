-- Question: which brands have the highest return rate?
SELECT
    pr.brand,
    COUNT(*)                             AS purchases,
    ROUND(100.0 * AVG(p.is_returned), 1) AS return_rate
FROM purchases p
JOIN products pr
    ON pr.period = p.period
   AND pr.variant_id = p.variant_id
GROUP BY pr.brand
ORDER BY return_rate DESC;
