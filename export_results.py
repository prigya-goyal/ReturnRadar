"""Adds up returns.db into small tables for the website.

Run it after build_database.py:  python export_results.py
The website needs only these totals, so the 2.8 million rows never leave your computer.
"""
import sqlite3
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).parent

# ASOS replaced brand names with letters but missed one. Use the letter that was left out.
BRAND = "CASE WHEN pr.brand LIKE 'Brand%' THEN REPLACE(pr.brand, '_', ' ') ELSE 'Brand H' END"
TYPE = "REPLACE(pr.product_type, 'productType_', 'Type ')"

PURCHASES = f"""
SELECT
    {BRAND} AS brand,
    {TYPE}  AS product_type,
    CASE
        WHEN pr.avg_price IS NULL THEN 'unknown'
        WHEN pr.avg_price < 10 THEN 'under 10'
        WHEN pr.avg_price < 20 THEN '10 to 20'
        WHEN pr.avg_price < 30 THEN '20 to 30'
        WHEN pr.avg_price < 50 THEN '30 to 50'
        ELSE '50 and more'
    END AS price_band,
    COUNT(*) AS purchases,
    SUM(p.is_returned) AS returns
FROM purchases p
JOIN products pr ON pr.period = p.period AND pr.variant_id = p.variant_id
GROUP BY 1, 2, 3
"""

REASONS = f"""
SELECT {BRAND} AS brand, {TYPE} AS product_type, r.reason, SUM(r.returns) AS returns
FROM return_reasons r
JOIN products pr ON pr.period = r.period AND pr.variant_id = r.variant_id
GROUP BY 1, 2, 3
"""

TOTALS = """
SELECT COUNT(*) AS purchases, SUM(is_returned) AS returns,
       SUM(NOT EXISTS (SELECT 1 FROM products pr
                       WHERE pr.period = p.period AND pr.variant_id = p.variant_id)) AS without_product
FROM purchases p
"""

if __name__ == "__main__":
    connection = sqlite3.connect(f"{(FOLDER / 'returns.db').resolve().as_uri()}?mode=ro", uri=True)
    (FOLDER / "results").mkdir(exist_ok=True)
    for name, query in (("purchases", PURCHASES), ("reasons", REASONS), ("totals", TOTALS)):
        table = pd.read_sql_query(query, connection)
        table.to_csv(FOLDER / "results" / f"{name}.csv", index=False)
        print(f"results/{name}.csv: {len(table):,} rows")
    connection.close()
