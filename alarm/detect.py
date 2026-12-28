"""Finds return spikes and the most likely place they come from."""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ALARM_SQL = (Path(__file__).parent.parent / "sql" / "07_spike_alarm.sql").read_text(encoding="utf-8")
MIN_POINTS, MIN_Z = 4.0, 3.0  # chosen on practice stores, see evaluate.py
QUIET_DAYS = 14  # alarms for one brand closer together than this count as one


def daily_rates(orders, min_points=MIN_POINTS, min_z=MIN_Z):
    daily = orders.groupby(["day", "brand"], as_index=False).agg(items=("returned", "size"), returned=("returned", "sum"))
    connection = sqlite3.connect(":memory:")
    daily.to_sql("daily", connection, index=False)
    result = pd.read_sql_query(ALARM_SQL, connection, params={"min_points": min_points, "min_z": min_z})
    connection.close()
    return result


def first_days(rates):
    """One row per alarm: the first day of each group of alarm days."""
    days = rates[rates["is_alarm"] == 1]
    new = days.groupby("brand")["day"].diff().fillna(np.inf) > QUIET_DAYS
    return days[new].reset_index(drop=True)


def likely_cause(orders, brand, day):
    """The style, city, warehouse or payment type with the most unusual jump, and the reason that grew most."""
    rows = orders[orders["brand"] == brand]
    recent = rows[rows["day"].between(day - 6, day)]
    normal = rows[rows["day"].between(day - 34, day - 7)]
    best = (-np.inf, None, None)
    for column in ("style", "city", "warehouse", "payment"):
        now, before = (part.groupby(column)["returned"].agg(["mean", "size"]) for part in (recent, normal))
        rate = before["mean"].clip(0.02, 0.98)
        z = (now["mean"] - before["mean"]) / np.sqrt(rate * (1 - rate) * (1 / now["size"] + 1 / before["size"]))
        if z.max() > best[0]:
            best = (z.max(), column, z.idxmax())
    # fill_value=0: a reason may be new and missing from the normal days
    growth = (recent["reason"].value_counts() / len(recent)).sub(normal["reason"].value_counts() / len(normal), fill_value=0)
    return best[1], str(best[2]), growth.idxmax()
