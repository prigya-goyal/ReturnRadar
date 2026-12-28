"""Measures the alarm on pretend stores where we know every hidden problem.

Run it:  python alarm/evaluate.py
The limits were chosen on practice stores (seeds 100-109). The scores come from
20 other stores (seeds 0-19), so the alarm is not tested on what it was tuned on.
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from alarm.detect import MIN_POINTS, MIN_Z, daily_rates, first_days, likely_cause
from alarm.simulate import make_store

RESULTS = Path(__file__).parent.parent / "results"
PRACTICE, TEST = range(100, 110), range(20)
MONTH = 30


def check_store(seed, min_points=MIN_POINTS, min_z=MIN_Z, causes=True):
    orders, key = make_store(seed)
    alarms = first_days(daily_rates(orders, min_points, min_z))
    used, rows = set(), []
    for problem in key.itertuples():
        # The 7-day window still contains problem days for 6 days after the end.
        match = alarms[(alarms["brand"] == problem.brand) & alarms["day"].between(problem.start, problem.end + 6)]
        row = {**problem._asdict(), "found": not match.empty}
        used.update(match.index)
        if not match.empty:
            day = int(match["day"].iloc[0])
            row["alarm_day"] = day
            row["days_to_alarm"] = day - problem.start
            # A monthly review sees the problem at the end of the month in which it started.
            row["days_before_review"] = (problem.start // MONTH + 1) * MONTH - 1 - day
            if causes:
                column, value, reason = likely_cause(orders, problem.brand, day)
                row["place_right"] = column == problem.column and value in problem.values.split(", ")
                row["reason_right"] = reason == problem.reason
        rows.append(row)
    return pd.DataFrame(rows).drop(columns="Index"), len(alarms) - len(used)


def evaluate(seeds, **limits):
    checked = [check_store(seed, **limits) for seed in seeds]
    problems = pd.concat([rows for rows, _ in checked])
    found = problems[problems["found"]]
    summary = {
        "stores": len(checked), "problems": len(problems), "found": len(found),
        "false_alarms": sum(false for _, false in checked),
        "median_days_to_alarm": float(found["days_to_alarm"].median()),
        "median_days_before_review": float(found["days_before_review"].median()),
        "later_than_review": int((found["days_before_review"] < 0).sum()),
    }
    if "place_right" in found:
        summary["place_right"] = int(found["place_right"].sum())
        summary["reason_right"] = int(found["reason_right"].sum())
    return summary, problems


if __name__ == "__main__":
    if "--tune" in sys.argv:
        for points in (3.0, 4.0, 5.0, 6.0):
            for z in (2.5, 3.0, 3.5, 4.0):
                s, _ = evaluate(PRACTICE, min_points=points, min_z=z, causes=False)
                print(points, z, "found", s["found"], "of", s["problems"], "false", s["false_alarms"], "days", s["median_days_to_alarm"])
        sys.exit()
    summary, problems = evaluate(TEST)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "alarm_test.json").write_text(json.dumps(summary, indent=2) + "\n")
    problems.groupby("problem")["found"].agg(problems="size", found="sum").to_csv(RESULTS / "alarm_test_by_problem.csv")
    print(json.dumps(summary, indent=2))
