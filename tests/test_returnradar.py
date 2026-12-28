import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from alarm.detect import daily_rates, first_days, likely_cause
from alarm.simulate import make_store
from analysis import avoidable, by_price, compare, reason_shares, with_expected


@pytest.fixture
def purchases():
    return with_expected(pd.DataFrame(
        [("X", "Dress", "under 10", 100, 80), ("Y", "Dress", "under 10", 100, 60), ("X", "Mug", "unknown", 200, 20)],
        columns=["brand", "product_type", "price_band", "purchases", "returns"]))


def test_brand_is_compared_with_its_own_product_types(purchases):
    x, y = compare(purchases, "brand").itertuples()
    assert (x.brand, x.extra_returns, y.extra_returns) == ("X", pytest.approx(10), pytest.approx(-10))
    assert x.expected_rate == pytest.approx(30)  # (100 * 70% + 200 * 10%) / 300


def test_price_comparison(purchases):
    table = by_price(purchases, "X", "Dress").set_index("who")["return_rate"]
    assert table.to_dict() == {"X": 80, "All other brands": 60}


def test_avoidable_returns(purchases):
    prices = by_price(purchases, "X", "Dress")
    assert avoidable(prices, "X").to_dict() == {"under 10": pytest.approx(20)}
    assert avoidable(by_price(purchases, "Y", "Dress"), "Y")["under 10"] == pytest.approx(-20)


def test_reason_shares_add_up_to_100():
    reasons = pd.DataFrame([("X", "Dress", "A", 3), ("X", "Dress", "B", 1), ("Y", "Dress", "A", 5)],
                           columns=["brand", "product_type", "reason", "returns"])
    table = reason_shares(reasons, "X", "Dress")
    assert table.groupby("who")["share"].sum().tolist() == [100, 100]


def flat_store(jump_from=None):
    """One brand, 200 items a day, 20% returned; 45% of style 1 if there is a jump."""
    rows = []
    for day in range(80):
        for item in range(200):
            style = item % 4
            jump = jump_from is not None and day >= jump_from and style == 1
            returned = item // 4 % 20 < (9 if jump else 4)
            rows.append((day, "X", style, "Pune", 1, "COD", int(returned), "Size or fit" if jump else "Quality"))
    table = pd.DataFrame(rows, columns=["day", "brand", "style", "city", "warehouse", "payment", "returned", "reason"])
    table.loc[table["returned"] == 0, "reason"] = None
    return table


def test_no_alarm_when_nothing_changes():
    assert first_days(daily_rates(flat_store())).empty


def test_alarm_names_the_right_style():
    orders = flat_store(jump_from=50)
    alarms = first_days(daily_rates(orders))
    assert len(alarms) == 1 and 50 <= alarms["day"][0] <= 57
    assert likely_cause(orders, "X", 56) == ("style", "1", "Size or fit")


def test_same_seed_gives_the_same_store():
    assert make_store(3)[1].equals(make_store(3)[1])
