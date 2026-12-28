"""The sums behind the website. The same logic as sql/04 to sql/06, on the exported totals."""
import pandas as pd


def with_expected(purchases):
    """Adds the returns each row would have at the normal return rate of its product type."""
    types = purchases.groupby("product_type")[["purchases", "returns"]].transform("sum")
    return purchases.assign(expected=purchases["purchases"] * types["returns"] / types["purchases"])


def compare(rows, by):
    """Actual and expected return rate for each value of `by`, largest number of extra returns first."""
    table = rows.groupby(by)[["purchases", "returns", "expected"]].sum()
    table["actual_rate"] = 100 * table["returns"] / table["purchases"]
    table["expected_rate"] = 100 * table["expected"] / table["purchases"]
    table["extra_returns"] = table["returns"] - table["expected"]
    return table.sort_values("extra_returns", ascending=False).reset_index()


def by_price(purchases, brand, product_type):
    """Return rate of one brand and of all other brands, for items of one type at a similar price."""
    rows = purchases[(purchases["product_type"] == product_type) & (purchases["price_band"] != "unknown")]
    rows = rows.assign(who=rows["brand"].eq(brand).map({True: brand, False: "All other brands"}))
    table = rows.groupby(["price_band", "who"], as_index=False)[["purchases", "returns"]].sum()
    table["return_rate"] = 100 * table["returns"] / table["purchases"]
    return table


def avoidable(prices, brand):
    """Returns the brand would not have had at the rate of the other brands in the same price range.

    `prices` comes from by_price. A negative number means the brand is already better.
    """
    wide = prices.pivot(index="price_band", columns="who", values=["purchases", "returns"]).dropna()
    others = wide["returns"]["All other brands"] / wide["purchases"]["All other brands"]
    result = wide["returns"][brand] - wide["purchases"][brand] * others
    return result.sort_values(ascending=False)


def reason_shares(reasons, brand, product_type):
    """What share of returns has each reason, for one brand and for all other brands."""
    rows = reasons[reasons["product_type"] == product_type]
    rows = rows.assign(who=rows["brand"].eq(brand).map({True: brand, False: "All other brands"}))
    table = rows.groupby(["reason", "who"], as_index=False)["returns"].sum()
    table["share"] = 100 * table["returns"] / table.groupby("who")["returns"].transform("sum")
    return table
