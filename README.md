# 📦 ReturnRadar

[![Tests](https://github.com/prigya-goyal/ReturnRadar/actions/workflows/tests.yml/badge.svg)](https://github.com/prigya-goyal/ReturnRadar/actions/workflows/tests.yml)

**Live website:** [returnradar-prigya.streamlit.app](https://returnradar-prigya.streamlit.app/). If it is asleep, press the button to wake it up.

Finds where fashion returns come from, and what to look at first. It uses SQL on 2.8 million real purchases, and an alarm for sudden return spikes that is tested on simulated stores.

![Extra returns by brand](images/brands.png)

---

# 🎯 The Problem

Online fashion stores lose money on returns. The brand with the highest return rate looks like the first one to fix, but that can be wrong: jeans come back more often than mugs, whoever sells them. ReturnRadar answers three questions:

1. Which brand returns more than it should, for the products it sells?
2. Where inside that brand does it happen?
3. Can a sudden rise be noticed within days?

---

# ✨ Features

- 🏷️ **Fair brand comparison:** each brand is compared with the normal return rate of its own product types
- 🔍 **Root cause drill-down:** from brand to product type, price range and return reason
- 💷 **What to check first:** how many returns could be avoided, and what they cost with your own cost per return
- 🚨 **Daily spike alarm:** finds sudden rises and names the likely style, city or warehouse
- 🧪 **Measured alarm:** tested on simulated stores with hidden problems
- 📗 **Excel version:** the same analysis with live formulas

---

# 🖼️ Screenshots

### Is it only the price?

![One brand compared with other brands at a similar price](images/inside-a-brand.png)

### Daily alarm (simulated data)

![An alarm on the day the return rate jumps](images/daily-alarm.png)

---

# 📊 What the Real Data Shows

| Brand | Return rate | Expected rate | Extra returns |
|---|---|---|---|
| Brand B | 57.4% | 54.9% | 14,321 |
| Brand C | 62.8% | 58.4% | 1,412 |
| Brand I | 60.2% | 59.9% | 114 |

- Brand C has the highest return rate, but Brand B causes about ten times as many extra returns. "Expected" is the normal return rate of the product types a brand sells.
- Brand I looked like a problem at first (60.2%). It only sells product types that come back often.
- About 80% of Brand B's extra returns come from one product type, J.
- The price does not explain it: Brand B's rate for type J is higher in all five price ranges, and the gap is largest above 50 pounds.
- Customers of Brand B give almost the same mix of return reasons as other customers. It has more returns, not one unusual reason.

**What to check first:** Brand B's type J items priced 20 to 30 pounds. The gap is larger above 50 pounds, but far more items are sold at 20 to 30, so they cause more than twice as many avoidable returns (about 5,500 against 2,500).

---

# 🧮 How It Works

**Extra returns** are the main idea. For every brand:

```text
expected returns = for each product type: purchases of the brand x normal return rate of that type
extra returns    = actual returns - expected returns
```

In SQL ([sql/04_brand_vs_expected.sql](sql/04_brand_vs_expected.sql)), shortened:

```sql
SELECT i.brand, ROUND(SUM(i.is_returned - t.normal_rate)) AS extra_returns
FROM items i
JOIN type_rates t ON t.product_type = i.product_type
GROUP BY i.brand
ORDER BY extra_returns DESC;
```

The queries build on each other:

| File | Question |
|---|---|
| `00_match_check.sql` | Why do a third of the purchases have no product details? |
| `01_overall.sql` | How many items came back in each period? |
| `02_by_brand.sql` | Which brands have the highest return rate? |
| `03_by_product_type.sql` | Which product types come back most? |
| `04_brand_vs_expected.sql` | Which brands return more than expected? |
| `05_inside_one_brand.sql` | Which product types cause it? |
| `06_type_j_by_price.sql` | Is it only the price? |
| `07_spike_alarm.sql` | On which days does the return rate jump? |

## 🗄️ Database

| Table | One row for | Rows |
|---|---|---|
| `purchases` | every item bought | 2,829,499 |
| `customers` | every customer in a period | 1,602,599 |
| `products` | every size and colour of a product in a period | 823,039 |
| `return_reasons` | every product and return reason | 3,131,892 |

---

# 🚨 The Daily Alarm

An alarm needs all three: at least 100 items in the last 7 days, a return rate at least 4 percentage points above the 28 days before, and a jump too large to be chance (z-score above 3).

The real data has no dates, so the alarm runs on simulated stores with hidden problems, such as a wrong size chart or a warehouse mix-up. The limits were chosen on 10 practice stores and tested on 20 others.

| Result on 20 test stores | |
|---|---|
| Hidden problems found | 183 of 200 |
| Median time from start to alarm | 4 days |
| Right style, city or warehouse named | 175 of 183 |
| Right return reason named | 180 of 183 |
| False alarms | 20 |

A monthly review, if it notices everything on the last day of the month, would see half of the problems at least 5 days after the alarm. For 44 of the 183 found problems it would have been earlier, because the problem started shortly before the end of a month.

---

# 🛠️ Tech Stack

| Part | Tools |
|---|---|
| Analysis | SQL (SQLite), Python, pandas |
| Website | Streamlit, Altair |
| Excel | openpyxl |
| Tests | pytest, GitHub Actions |
| Hosting | Streamlit Community Cloud |

# 📂 Project Structure

```text
ReturnRadar
├── app.py                # the website
├── analysis.py           # comparisons used by the website
├── build_database.py     # ASOS files -> returns.db
├── check_files.py        # reads the ASOS files safely
├── run_sql.py            # runs one SQL file, read-only
├── export_results.py     # small totals for the website
├── make_excel.py         # makes the Excel version
├── sql/                  # the eight queries
├── alarm/                # simulated stores, alarm and its test
├── results/              # exported totals
├── excel/                # ReturnRadar.xlsx
└── tests/
```

---

# ⚙️ Run It

Download the six files from [OSF](https://osf.io/c793h/) into `data`, then:

```bash
pip install -r requirements.txt
python build_database.py              # makes returns.db
python run_sql.py sql/02_by_brand.sql # runs any query from the sql folder
python export_results.py              # small totals for the website
streamlit run app.py
```

There is also an Excel version with live formulas: `excel/ReturnRadar.xlsx`, made by `make_excel.py`.

Tests: `pip install -r requirements-dev.txt`, then `python -m pytest`. Alarm test: `python alarm/evaluate.py`.

---

# ⚠️ Limits

- 55% of the purchases in the data were returned. That is not the real ASOS rate, because the first period includes only customers with at least one return.
- A third of the purchases have no product details in the dataset and are missing from the brand comparison.
- ASOS replaced return reasons with letters, so the real data shows where returns happen, not why.
- The simulated stores are simpler than a real one, so the alarm would probably do worse on real daily data.

---

# 🔮 Future Improvements

- Test the alarm on real daily data
- Compare the same customers across brands, to separate brand effects from customer effects
- Track the return rate before and after a fix

---

# 📚 Data and Credits

[ASOS GraphReturns](https://osf.io/c793h/) by ASOS, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), described in [McGowan et al., 2023](https://arxiv.org/abs/2302.14096). The files in `results` are totals calculated from it. This project is not connected to ASOS.

# 👩‍💻 Author

**Prigya Goyal**, B.E. Computer Engineering, Thapar Institute of Engineering and Technology
[GitHub](https://github.com/prigya-goyal) | [LinkedIn](https://www.linkedin.com/in/prigya-goyal-95aa79286/)
