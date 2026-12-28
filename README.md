# ReturnRadar

[![Tests](https://github.com/prigya-goyal/ReturnRadar/actions/workflows/tests.yml/badge.svg)](https://github.com/prigya-goyal/ReturnRadar/actions/workflows/tests.yml)

**Live website:** [returnradar-prigya.streamlit.app](https://returnradar-prigya.streamlit.app/). If it is asleep, press the button to wake it up.

Finds where fashion returns come from, and what to look at first. It uses SQL on 2.8 million real purchases, and an alarm for sudden return spikes that is tested on simulated stores.

![Extra returns by brand](images/brands.png)

## What the real data shows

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

## The daily alarm

The real data has no dates, so the alarm runs on simulated stores with hidden problems, such as a wrong size chart or a warehouse mix-up. The limits were chosen on 10 practice stores and tested on 20 others.

| Result on 20 test stores | |
|---|---|
| Hidden problems found | 183 of 200 |
| Median time from start to alarm | 4 days |
| Right style, city or warehouse named | 175 of 183 |
| Right return reason named | 180 of 183 |
| False alarms | 20 |

A monthly review, if it notices everything on the last day of the month, would see half of the problems at least 5 days after the alarm. For 44 of the 183 found problems it would have been earlier, because the problem started shortly before the end of a month.

## Run it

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

## Limits

- 55% of the purchases in the data were returned. That is not the real ASOS rate, because the first period includes only customers with at least one return.
- A third of the purchases have no product details in the dataset and are missing from the brand comparison.
- ASOS replaced return reasons with letters, so the real data shows where returns happen, not why.
- The simulated stores are simpler than a real one, so the alarm would probably do worse on real daily data.

## Data

[ASOS GraphReturns](https://osf.io/c793h/) by ASOS, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), described in [McGowan et al., 2023](https://arxiv.org/abs/2302.14096). The files in `results` are totals calculated from it. This project is not connected to ASOS.
