-- Question: does a brand really have a returns problem,
-- or does it just sell product types that come back a lot?
WITH items AS (            -- step 1: every purchase with its brand and product type
    SELECT pr.brand, pr.product_type, p.is_returned
    FROM purchases p
    JOIN products pr
        ON pr.period = p.period
       AND pr.variant_id = p.variant_id
),
type_rates AS (            -- step 2: the normal return rate of each product type
    SELECT product_type, AVG(is_returned) AS normal_rate
    FROM items
    GROUP BY product_type
)
SELECT                     -- step 3: compare each brand with what is normal for its products
    i.brand,
    COUNT(*)                                                    AS purchases,
    ROUND(SUM(i.is_returned - t.normal_rate))                   AS extra_returns,
    ROUND(100.0 * AVG(i.is_returned), 1)                        AS actual_rate,
    ROUND(100.0 * AVG(t.normal_rate), 1)                        AS expected_rate,
    ROUND(100.0 * (AVG(i.is_returned) - AVG(t.normal_rate)), 1) AS difference
FROM items i
JOIN type_rates t
    ON t.product_type = i.product_type
GROUP BY i.brand
ORDER BY extra_returns DESC;
