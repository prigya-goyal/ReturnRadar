"""Makes a pretend online store with return problems hidden in it.

The real ASOS data has no dates, so it cannot show a daily spike. This store can,
and because we hid the problems ourselves, we can check which ones the alarm finds.
"""
import numpy as np
import pandas as pd

DAYS = 180
BRANDS = [f"Store brand {n:02d}" for n in range(1, 13)]
STYLES, CITIES = 12, ["Delhi", "Mumbai", "Bengaluru", "Patiala", "Pune", "Kolkata"]
REASONS = ["Changed mind", "Size or fit", "Quality", "Looks different", "Wrong item"]
NORMAL_REASONS = [0.30, 0.35, 0.15, 0.12, 0.08]
SALE_DAYS = set(range(60, 66)) | set(range(130, 138))  # more orders, but no return problem

# kind of problem -> (column it sits in, reason customers give)
PROBLEMS = {
    "Wrong size chart": ("style", "Size or fit"),
    "Bad quality batch": ("style", "Quality"),
    "Misleading photo": ("style", "Looks different"),
    "Warehouse mix-up": ("warehouse", "Wrong item"),
    "Delivery damage in one city": ("city", "Quality"),
}


def make_store(seed, problem_count=10):
    """Returns (orders, answer_key). `day` is the day an item came back or was kept for good."""
    rng = np.random.default_rng(seed)
    volume = rng.integers(60, 200, len(BRANDS))
    base_rate = rng.uniform(0.18, 0.32, len(BRANDS))

    parts = []
    for brand in range(len(BRANDS)):
        per_day = rng.poisson([volume[brand] * (2.5 if day in SALE_DAYS else 1) for day in range(DAYS)])
        parts.append(pd.DataFrame({"day": np.repeat(np.arange(DAYS), per_day), "brand_no": brand}))
    orders = pd.concat(parts, ignore_index=True)
    size = len(orders)
    orders["style"] = rng.integers(1, STYLES + 1, size)
    orders["city"] = rng.choice(CITIES, size)
    orders["warehouse"] = rng.integers(1, 4, size)
    orders["payment"] = rng.choice(["COD", "Prepaid"], size)
    chance = base_rate[orders["brand_no"]] + np.where(orders["payment"] == "COD", 0.02, -0.02)
    problem_reason = np.full(size, "", dtype=object)
    extra = np.zeros(size)

    key = []
    for number, brand in enumerate(rng.permutation(len(BRANDS))[:problem_count]):
        kind = list(PROBLEMS)[number % len(PROBLEMS)]
        column, reason = PROBLEMS[kind]
        start = int(rng.integers(45, 150))
        end = min(DAYS - 1, start + int(rng.integers(14, 45)))
        if column == "style":
            values = rng.choice(np.arange(1, STYLES + 1), 2, replace=False).tolist()
        elif column == "city":
            values = [str(rng.choice(CITIES))]
        else:
            values = [int(rng.integers(1, 4))]
        strength = rng.uniform(0.20, 0.50)
        hit = (orders["brand_no"].eq(brand) & orders["day"].between(start, end) & orders[column].isin(values)).to_numpy()
        extra[hit] = strength
        problem_reason[hit] = reason
        key.append({"brand": BRANDS[brand], "problem": kind, "column": column,
                    "values": ", ".join(map(str, values)), "reason": reason, "start": start, "end": end})

    draw = rng.random(size)
    orders["returned"] = (draw < chance + extra).astype(int)
    normal_reason = rng.choice(REASONS, size, p=NORMAL_REASONS)
    orders["reason"] = np.where(draw < chance, normal_reason, problem_reason)
    orders.loc[orders["returned"] == 0, "reason"] = None
    orders["brand"] = np.array(BRANDS)[orders["brand_no"]]
    return orders.drop(columns="brand_no"), pd.DataFrame(key)
