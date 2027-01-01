# TD21 - Has winter wind really changed?

**Short answer: there is no evidence of it.** For the same installed capacity, French wind farms produced 3.6 % less in
winter 2025-2026 than in the average of the 13 previous winters. Luck alone easily explains this gap.

![Load factor by winter](reports/figures/load_factor_by_winter.png)

## Context

A (fictional) electricity supplier buys wind power in advance for the winter. Its finance department says that "winters are
getting less and less windy" and wants to reduce the wind volumes. This claim relies on last winter only.

## Goal

Say whether winter 2025 differs from the previous winters by more than the luck of the wind, and give a clear
recommendation to the head of purchasing.

## Results

| | Value |
|---|---|
| Load factor, winter 2025 | 31.4 % |
| Average, winters 2012 to 2024 | 32.5 % |
| Gap | -3.6 % |
| 95 % interval of the gap | -33.3 % to +26.1 % |
| p-value | 0.80 |

- Two other definitions of winter give the same answer.
- **Recommendation:** keep the wind volumes planned, and run the analysis again after each winter.

Read more: [note for the head of purchasing](reports/note_purchasing.md) and [method note](reports/note_method.md).
The interactive chart is in `reports/dashboard.html` (download it, then open it in a browser).

## Method

- **Winter** = 15 November to 15 February, named after its start year.
- **Load factor** = average production / average installed capacity. Production alone is misleading, because the wind
  fleet was multiplied by about 3.7 since 2012.
- **Test:** one winter counts as one observation (13 reference winters), with a 95 % interval based on the Student
  distribution.
- **Checks:** annual totals within 2 % of the official SDES values (4 years), and a simulation where the interval contains
  the true gap 94.4 % of the time.

## Architecture

| Notebook | Role |
|---|---|
| `00_scope` | dates of winter, constants, decisions |
| `01_source_eco2mix`, `01_source_rte_capacity` | download and first look |
| `02_bronze_raw` | frozen and dated copies of the raw files |
| `03_silver_clean` | clean wind data, daily installed capacity |
| `04_gold_kpis` | load factor per winter (SQL with DuckDB) |
| `05_model_test` | statistical test and simulation |
| `06_report` | main figure and the two notes |
| `07_dashboard` | interactive chart |
| `08_run_all` | runs everything, twice, and compares the results |

Data: [RTE eCO2mix](https://odre.opendatasoft.com/explore/dataset/eco2mix-national-cons-def/) and the national register of
installations (31/12/2025), both from ODRE. The data are not stored in this repository.

## How to run

1. Install Python 3.13, then `pip install -r requirements.txt`.
2. Open `notebooks/08_run_all.ipynb` and click **Run All**.

The first run downloads about 130 MB. RTE may have corrected some values since the original download (25 December 2026),
so the numbers can move slightly.

## Limitations

- With 13 reference winters, only very large gaps (about 30 %) can be detected: a real drop of 10 % could go unnoticed.
- The test compares one winter with the others. It does not measure a slow decline over many years.
- Part of the data of winter 2025 is not final yet.
- 22 wind farms without a commissioning date (409 MW) are not counted, and dismantled farms may be missing.
