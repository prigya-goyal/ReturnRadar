"""The ReturnRadar website.  Run it with:  streamlit run app.py"""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from alarm.detect import daily_rates, first_days, likely_cause
from alarm.simulate import make_store
from analysis import avoidable, by_price, compare, reason_shares, with_expected

RESULTS = Path(__file__).parent / "results"
BLUE, ORANGE, GRAY, RED, INK, GRID = "#257de0", "#f47230", "#b4b4b4", "#dc3c3d", "#666666", "#e7e7e7"
PRICE_BANDS = ["under 10", "10 to 20", "20 to 30", "30 to 50", "50 and more"]
SMALL = 100  # groups with fewer purchases than this are not shown

st.set_page_config(page_title="ReturnRadar", page_icon=":package:", layout="wide")


@st.cache_data
def read(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


@st.cache_data
def store(seed):
    orders, key = make_store(seed)
    rates = daily_rates(orders)
    alarms = first_days(rates)
    causes = [likely_cause(orders, a.brand, a.day) for a in alarms.itertuples()]
    alarms[["column", "value", "reason"]] = pd.DataFrame(causes, index=alarms.index, columns=["column", "value", "reason"])
    return rates, alarms, key


def finish(chart, height):
    return chart.properties(height=height).configure_axis(
        gridColor=GRID, domainColor="#c2c2c2", tickColor="#c2c2c2", labelColor=INK, titleColor=INK, labelFontSize=12,
        labelLimit=220).configure_view(stroke=None).configure_legend(orient="top", title=None, labelFontSize=13)


def extra_returns_chart(table, column):
    """Bars to the right: more returns than expected. Bars to the left: fewer."""
    table = table.assign(side=table["extra_returns"].ge(0).map({True: "More than expected", False: "Fewer than expected"}))
    low, high = table["extra_returns"].min(), table["extra_returns"].max()
    room = 0.16 * (high - low)  # space for the numbers beside the bars
    base = alt.Chart(table).encode(
        y=alt.Y(f"{column}:N", sort=table[column].tolist(), title=None),
        x=alt.X("extra_returns:Q", title="Extra returns", axis=alt.Axis(tickCount=6),
                scale=alt.Scale(domain=[min(0, low) - room, max(0, high) + room], nice=False)),
        tooltip=[alt.Tooltip(f"{column}:N", title="Group"), alt.Tooltip("purchases:Q", format=","),
                 alt.Tooltip("actual_rate:Q", format=".1f", title="Return rate %"),
                 alt.Tooltip("expected_rate:Q", format=".1f", title="Expected %"),
                 alt.Tooltip("extra_returns:Q", format=",.0f", title="Extra returns")])
    bars = base.mark_bar(size=18, cornerRadiusEnd=4).encode(color=alt.Color(
        "side:N", scale=alt.Scale(domain=["More than expected", "Fewer than expected"], range=[ORANGE, BLUE])))
    right = base.transform_filter("datum.extra_returns >= 0").mark_text(align="left", dx=5, color=INK)
    left = base.transform_filter("datum.extra_returns < 0").mark_text(align="right", dx=-5, color=INK)
    label = alt.Text("extra_returns:Q", format=",.0f")
    return finish(bars + right.encode(text=label) + left.encode(text=label), 30 * len(table) + 60)


def pair_chart(table, brand, column, value, order, value_title):
    """Two bars per group: this brand, and all other brands."""
    chart = alt.Chart(table).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X(f"{column}:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("who:N", sort=[brand, "All other brands"]),
        y=alt.Y(f"{value}:Q", title=value_title),
        color=alt.Color("who:N", scale=alt.Scale(domain=[brand, "All other brands"], range=[BLUE, GRAY])),
        tooltip=[alt.Tooltip(f"{column}:N"), alt.Tooltip("who:N", title="Who"),
                 alt.Tooltip(f"{value}:Q", format=".1f", title=value_title), alt.Tooltip("returns:Q", format=",")])
    return finish(chart, 320)


def show_brands(purchases, totals):
    brands = compare(purchases, "brand")
    worst_rate = brands.loc[brands["actual_rate"].idxmax()]
    worst = brands.iloc[0]
    a, b, c = st.columns(3)
    a.metric("Purchases analysed", f"{totals['purchases'] / 1e6:.2f} million")
    b.metric("Highest return rate", worst_rate["brand"], f"{worst_rate['actual_rate']:.1f}% returned", delta_color="off", delta_arrow="off")
    c.metric("Most extra returns", worst["brand"], f"{worst['extra_returns']:,.0f} more than expected", delta_color="off", delta_arrow="off")

    st.subheader("Which brand should be fixed first?")
    st.write("Some products come back more often whoever sells them. So each brand is compared with the normal return "
             "rate of the product types it sells. **Extra returns** are the returns above that normal level.")
    if worst["brand"] != worst_rate["brand"]:
        other = brands[brands["brand"] == worst_rate["brand"]].iloc[0]
        st.info(f"{worst_rate['brand']} has the highest return rate, but {worst['brand']} causes "
                f"{worst['extra_returns']:,.0f} extra returns and {worst_rate['brand']} only {other['extra_returns']:,.0f}. "
                f"Fixing {worst['brand']} first would help more.")
    st.altair_chart(extra_returns_chart(brands, "brand"), width="stretch")
    with st.expander("See the numbers"):
        st.dataframe(brands.drop(columns=["returns", "expected"]).round(1), hide_index=True, width="stretch")


def show_one_brand(purchases, reasons):
    brands = compare(purchases, "brand")["brand"].tolist()
    left, right = st.columns(2)
    brand = left.selectbox("Brand", brands)
    types = compare(purchases[purchases["brand"] == brand], "product_type")
    types = types[types["purchases"] >= SMALL]
    product_type = right.selectbox("Product type", types["product_type"].tolist())

    st.subheader(f"Where do the extra returns of {brand} come from?")
    st.altair_chart(extra_returns_chart(types, "product_type"), width="stretch")

    st.subheader(f"{product_type}: is it only the price?")
    st.write("Expensive items can come back more often. This compares items in the same price range, in British pounds.")
    prices = by_price(purchases, brand, product_type)
    prices = prices[prices["purchases"] >= SMALL]
    st.altair_chart(pair_chart(prices, brand, "price_band", "return_rate", PRICE_BANDS, "Return rate %"), width="stretch")
    wide = prices.pivot(index="price_band", columns="who", values="return_rate").dropna()
    if brand in wide and len(wide):
        higher = int((wide[brand] > wide["All other brands"]).sum())
        st.write(f"{brand} has a higher return rate in **{higher} of {len(wide)}** price ranges.")

        st.subheader("What to check first")
        saved = avoidable(prices, brand)
        total = saved[saved > 0].sum()
        if total < 1:
            st.write(f"{brand} does not return more than the other brands here. Look at another product type.")
        else:
            cost = st.number_input("Cost of one return in pounds (your own assumption, not from the data)",
                                   min_value=0.0, value=5.0, step=1.0)
            st.write(f"At the return rate of the other brands in the same price range, {brand} would have had about "
                     f"**{total:,.0f} fewer returns** of {product_type}. At {cost:,.2f} pounds each, that is "
                     f"**{total * cost:,.0f} pounds**.")
            st.write(f"Start with the items priced **{saved.index[0]} pounds**: they make up {saved.iloc[0]:,.0f} of these "
                     f"returns. Check the size guide, the photos and the quality of the items returned most.")
            st.caption("This number is different from the extra returns in the first chart. There, the normal rate includes "
                       "all brands and all prices. Here, the brand is compared only with other brands at a similar price.")

    st.subheader(f"{product_type}: do customers give different reasons?")
    st.write("ASOS replaced the reasons with letters and did not publish what they mean. "
             "So this can show that a pattern is different, but not why.")
    shares = reason_shares(reasons, brand, product_type)
    st.altair_chart(pair_chart(shares, brand, "reason", "share", sorted(shares["reason"].unique()), "Share of returns %"),
                    width="stretch")


def show_alarm():
    st.warning("**This page uses simulated data.** The real data has no dates, so it cannot show a daily spike. "
               "This is a pretend store with ten hidden return problems.")
    test = json.loads((RESULTS / "alarm_test.json").read_text())
    a, b, c, d = st.columns(4)
    a.metric("Hidden problems found", f"{test['found']} of {test['problems']}")
    b.metric("Time to alarm", f"{test['median_days_to_alarm']:.0f} days", "median, after the problem started",
             delta_color="off", delta_arrow="off")
    c.metric("Right place named", f"{test['place_right']} of {test['found']}")
    d.metric("False alarms", f"{test['false_alarms']}", f"in {test['stores']} stores, 6 months each",
             delta_color="off", delta_arrow="off")
    st.caption(f"Measured on {test['stores']} simulated stores that were not used to choose the alarm limits.")

    seed = st.selectbox("Simulated store", range(20), format_func=lambda s: f"Store {s + 1}")
    rates, alarms, key = store(seed)
    names = sorted(rates["brand"].unique())
    alarmed = sorted(alarms["brand"].unique())
    brand = st.selectbox("Brand", alarmed + [n for n in names if n not in alarmed],
                         format_func=lambda n: f"{n} (alarm)" if n in alarmed else n)

    rows = rates[(rates["brand"] == brand) & (rates["day"] >= 34)].assign(
        recent=lambda t: 100 * t["recent_rate"], normal=lambda t: 100 * t["normal_rate"])
    long = rows.melt("day", ["recent", "normal"], "line", "rate").replace(
        {"line": {"recent": "Last 7 days", "normal": "Normal (28 days before)"}})
    lines = alt.Chart(long).mark_line(strokeWidth=2).encode(
        x=alt.X("day:Q", title="Day", axis=alt.Axis(tickCount=8), scale=alt.Scale(domain=[34, 179], nice=False)),
        y=alt.Y("rate:Q", title="Return rate %", scale=alt.Scale(zero=False)),
        color=alt.Color("line:N", scale=alt.Scale(domain=["Last 7 days", "Normal (28 days before)"], range=[BLUE, GRAY])),
        tooltip=["day:Q", "line:N", alt.Tooltip("rate:Q", format=".1f")])
    here = alarms[alarms["brand"] == brand].merge(rows[["day", "recent"]], on="day")
    here["label"] = "Alarm"
    marks = alt.Chart(here).encode(x="day:Q", y="recent:Q", tooltip=["day:Q", alt.Tooltip("recent:Q", format=".1f")])
    points = marks.mark_point(filled=True, size=130, color=RED, opacity=1)
    rule = alt.Chart(here).mark_rule(color=RED, strokeDash=[4, 4]).encode(x="day:Q")
    text = alt.Chart(here).mark_text(align="left", dx=6, color="#191919", fontWeight="bold").encode(
        x="day:Q", y=alt.value(8), text="label:N")
    st.altair_chart(finish(lines + rule + points + text, 340), width="stretch")

    for alarm in here.itertuples():
        st.write(f"**Day {alarm.day}:** returns rose from {alarm.normal_rate:.0%} to {alarm.recent_rate:.0%}. "
                 f"Look first at **{alarm.column} {alarm.value}**. "
                 f"The reason that grew most: **{alarm.reason.lower()}**.")
    if here.empty:
        st.write("No alarm for this brand.")
    with st.expander("Show the hidden problem"):
        hidden = key[key["brand"] == brand]
        if hidden.empty:
            st.write("Nothing was hidden in this brand.")
        for problem in hidden.itertuples():
            st.write(f"{problem.problem}: {problem.column} {problem.values}, from day {problem.start} to day {problem.end}.")


def show_about(totals):
    share = totals["without_product"] / totals["purchases"]
    st.markdown(f"""
**Real data.** {totals['purchases']:,.0f} purchases from the
[ASOS GraphReturns dataset](https://osf.io/c793h/), published by ASOS under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and described in
[McGowan et al., 2023](https://arxiv.org/abs/2302.14096). The totals here were calculated from it with SQL.
This project is not connected to ASOS.

**What to keep in mind**
- {totals['returns'] / totals['purchases']:.0%} of these purchases were returned. That is not the real ASOS rate:
  the first of the two periods includes only customers who returned at least one item. Brands can be compared with
  each other, but the level is too high.
- For {share:.0%} of the purchases the dataset has no product details, so they are missing from the brand comparison.
- The normal rate of a product type includes the brand itself, so the extra returns of large brands are a little too low.
- An unusual number shows where to look. It does not prove a cause.

**Simulated data.** Only the daily alarm page uses it. The code that makes it is in the project.
""")


st.title("ReturnRadar")
st.write("Finds where fashion returns come from, and what to look at first.")
if not (RESULTS / "purchases.csv").exists():
    st.error("The results are missing. Run build_database.py and then export_results.py.")
    st.stop()
purchase_table, total_row = with_expected(read("purchases")), read("totals").iloc[0]
first, second, third, fourth = st.tabs(["Brands", "Inside a brand", "Daily alarm (simulated)", "About the data"])
with first:
    show_brands(purchase_table, total_row)
with second:
    show_one_brand(purchase_table, read("reasons"))
with third:
    show_alarm()
with fourth:
    show_about(total_row)
