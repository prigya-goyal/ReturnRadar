-- Question: product type J is very large, so it may mix cheap and expensive items.
-- Do Brand_B and Brand_C still have more returns when we compare items at a similar price?
WITH items AS (
    SELECT
        p.is_returned,
        pr.brand,
        CASE
            WHEN pr.avg_price < 10 THEN '1. under 10'
            WHEN pr.avg_price < 20 THEN '2. 10 to 20'
            WHEN pr.avg_price < 30 THEN '3. 20 to 30'
            WHEN pr.avg_price < 50 THEN '4. 30 to 50'
            ELSE '5. 50 and more'
        END AS price_band
    FROM purchases p
    JOIN products pr
        ON pr.period = p.period
       AND pr.variant_id = p.variant_id
    WHERE pr.product_type = 'productType_J'
      AND pr.avg_price IS NOT NULL
)
SELECT
    price_band,
    COUNT(*) AS purchases,
    ROUND(100.0 * AVG(CASE WHEN brand = 'Brand_B' THEN is_returned END), 1) AS brand_b_rate,
    ROUND(100.0 * AVG(CASE WHEN brand = 'Brand_C' THEN is_returned END), 1) AS brand_c_rate,
    ROUND(100.0 * AVG(CASE WHEN brand NOT IN ('Brand_B', 'Brand_C') THEN is_returned END), 1) AS other_brands_rate
FROM items
GROUP BY price_band
ORDER BY price_band;
