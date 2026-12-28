-- Question: which product types cause the extra returns of one brand?
-- Change 'Brand_B' near the end to look inside another brand.
WITH items AS (
    SELECT pr.brand, pr.product_type, p.is_returned
    FROM purchases p
    JOIN products pr
        ON pr.period = p.period
       AND pr.variant_id = p.variant_id
),
type_rates AS (
    SELECT product_type, AVG(is_returned) AS normal_rate
    FROM items
    GROUP BY product_type
)
SELECT
    i.product_type,
    COUNT(*)                                  AS purchases,
    ROUND(100.0 * AVG(i.is_returned), 1)      AS actual_rate,
    ROUND(100.0 * AVG(t.normal_rate), 1)      AS normal_rate,
    ROUND(SUM(i.is_returned - t.normal_rate)) AS extra_returns
FROM items i
JOIN type_rates t
    ON t.product_type = i.product_type
WHERE i.brand = 'Brand_B'
GROUP BY i.product_type
ORDER BY extra_returns DESC;
