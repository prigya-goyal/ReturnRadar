"""Puts the ASOS files into one SQLite database, returns.db.

Run it once:  python build_database.py
It is safe to run again: the database is rebuilt from the start.
"""
import sqlite3
from pathlib import Path

from check_files import read_table

FOLDER = Path(__file__).parent
DATABASE = FOLDER / "returns.db"
PERIODS = {1: "training", 2: "testing"}  # 1 = Sep-Oct 2021, 2 = Oct-Nov 2021

SCHEMA = """
CREATE TABLE customers (
    period        INTEGER NOT NULL,   -- 1 = Sep-Oct 2021, 2 = Oct-Nov 2021
    customer_id   INTEGER NOT NULL,
    year_of_birth INTEGER,
    is_male       INTEGER,            -- 1 = male, 0 = not
    country       TEXT,
    is_premier    INTEGER,            -- 1 = pays for the premier delivery service
    PRIMARY KEY (period, customer_id)
);
CREATE TABLE products (
    period       INTEGER NOT NULL,
    variant_id   INTEGER NOT NULL,    -- one size and colour of a product
    product_id   INTEGER NOT NULL,
    product_type TEXT,
    brand        TEXT,
    avg_price    REAL,                -- in British pounds
    avg_discount REAL,
    PRIMARY KEY (period, variant_id)
);
-- One row for every item bought.
CREATE TABLE purchases (
    purchase_id INTEGER PRIMARY KEY,
    period      INTEGER NOT NULL,
    variant_id  INTEGER NOT NULL,
    customer_id INTEGER NOT NULL,
    is_returned INTEGER NOT NULL      -- 1 = returned, 0 = kept
);
-- How many returns each variant had for each reason. ASOS hid what the letters mean.
CREATE TABLE return_reasons (
    period     INTEGER NOT NULL,
    variant_id INTEGER NOT NULL,
    reason     TEXT NOT NULL,
    returns    INTEGER NOT NULL,
    PRIMARY KEY (period, variant_id, reason)
);
"""


def pick(table, columns, period):
    """Keeps only the given columns, renames them, and adds the period in front."""
    result = table[list(columns)].rename(columns=columns)
    result.insert(0, "period", period)
    return result


def without_repeats(table, key, name):
    """Two rows with one id would make a JOIN count the same purchase twice."""
    repeats = int(table.duplicated(key).sum())
    if repeats:
        print(f"  {name}: dropped {repeats:,} rows with a repeated {key}")
    return table.drop_duplicates(key)


def reason_rows(table, period):
    """Turns 13 reason columns into rows, and shares into numbers of returns."""
    reasons = table.filter(like="_return_code_").copy()
    # The file has two columns called D. Keep both, as D1 and D2.
    letters, names = [c.rsplit("_", 1)[1] for c in reasons.columns], []
    for letter in letters:
        names.append(f"{letter}{names_count(names, letter) + 1}" if letters.count(letter) > 1 else letter)
    reasons.columns = names
    reasons = reasons.mul(table["returnsPerProduct"], axis=0).fillna(0).round().astype(int)
    reasons.insert(0, "variant_id", table["hash(variantID)"])
    rows = reasons.melt("variant_id", var_name="reason", value_name="returns")
    rows = rows[rows["returns"] > 0]
    rows.insert(0, "period", period)
    return rows


def names_count(names, letter):
    return sum(1 for name in names if name.startswith(letter))


def save(connection, table, name):
    table.to_sql(name, connection, if_exists="append", index=False, chunksize=100_000)
    print(f"  {name}: {len(table):,} rows")


def main():
    DATABASE.unlink(missing_ok=True)
    connection = sqlite3.connect(DATABASE)
    connection.executescript(SCHEMA)
    for period, suffix in PERIODS.items():
        print(f"Period {period}")
        customers = read_table(FOLDER / "data" / f"customer_nodes_{suffix}.p")
        customers = without_repeats(customers, "hash(customerId)", "customers")
        save(connection, pick(customers, {
            "hash(customerId)": "customer_id", "yearOfBirth": "year_of_birth", "isMale": "is_male",
            "shippingCountry": "country", "premier": "is_premier"}, period), "customers")

        products = read_table(FOLDER / "data" / f"product_nodes_{suffix}.p")
        products = without_repeats(products, "hash(variantID)", "products")
        save(connection, pick(products, {
            "hash(variantID)": "variant_id", "hash(productID)": "product_id", "productType": "product_type",
            "brandDesc": "brand", "avgGbpPrice": "avg_price", "avgDiscountValue": "avg_discount"}, period), "products")
        save(connection, reason_rows(products, period), "return_reasons")

        events = read_table(FOLDER / "data" / f"event_table_{suffix}.p")
        save(connection, pick(events, {
            "hash(variantID)": "variant_id", "hash(customerId)": "customer_id",
            "isReturned": "is_returned"}, period), "purchases")

    connection.execute("CREATE INDEX purchases_variant ON purchases (period, variant_id)")
    connection.execute("CREATE INDEX purchases_customer ON purchases (period, customer_id)")
    connection.commit()

    print("Checks (all should be 0)")
    for table, key in (("products", "variant_id"), ("customers", "customer_id")):
        missing = connection.execute(
            f"SELECT COUNT(*) FROM purchases p LEFT JOIN {table} t ON t.period = p.period AND t.{key} = p.{key} "
            f"WHERE t.{key} IS NULL").fetchone()[0]
        print(f"  purchases without a match in {table}: {missing:,}")
    connection.close()
    print("Done. The database is returns.db")


if __name__ == "__main__":
    main()
