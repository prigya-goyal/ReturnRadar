-- Question: one third of the purchases have no matching product. Who are they?
-- "same period"  = the product is in the products table of its own period (what we want)
-- "other period" = it is only in the products table of the other period
-- "nowhere"      = it is in neither
SELECT
    p.period,
    CASE
        WHEN same.variant_id IS NOT NULL THEN 'same period'
        WHEN other.variant_id IS NOT NULL THEN 'other period'
        ELSE 'nowhere'
    END                                  AS product_found,
    COUNT(*)                             AS purchases,
    COUNT(DISTINCT p.variant_id)         AS variants,
    ROUND(100.0 * AVG(p.is_returned), 1) AS return_rate
FROM purchases p
LEFT JOIN products same
    ON same.period = p.period AND same.variant_id = p.variant_id
LEFT JOIN products other
    ON other.period = 3 - p.period AND other.variant_id = p.variant_id
GROUP BY p.period, product_found
ORDER BY p.period, purchases DESC;
