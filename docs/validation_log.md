# Validation log: TradeLens Retail BI

Every check has an expected value, the actual result and the action taken. Run date: 2026-12-08, full rebuild on an
empty database with `run_pipeline.ps1`. Output of each script is saved in `logs/`.

## 1. Raw layer (`sql/02_raw_validation.sql`)
Row-count expectations come from counting data lines in each CSV file outside the database (file lines minus header).

| Check | Description | Expected | Actual | Status | Action / decision |
|---|---|---:|---:|---|---|
| R01 | raw.stores rows = file rows | 8 | 8 | PASS | none |
| R02 | raw.products rows = file rows | 48 | 48 | PASS | none |
| R03 | raw.sales_lines rows = file rows | 4,532 | 4,532 | PASS | none |
| R04 | raw.returns rows = file rows | 446 | 446 | PASS | none |
| R05 | duplicate store_id | 0 | 0 | PASS | none |
| R06 | duplicate product_id | 0 | 0 | PASS | none |
| R07 | duplicate sale_line_id (extra rows) | 0 | 4 | FLAG | **Fix (C2):** R08 shows all 4 are exact copies, so they are collapsed to one row (double export). |
| R08 | duplicate sale_line_id with different content | 0 | 0 | PASS | confirms C2 is safe |
| R09 | duplicate return_id | 0 | 0 | PASS | none |
| R10 | blank required value in sales_lines | 0 | 0 | PASS | none |
| R11 | blank discount_pct | 0 | 15 | FLAG | **Fix (C3):** blank = no discount keyed = 0. Kept, not excluded (sales did happen). |
| R12 | blank required value in products/stores | 0 | 0 | PASS | none |
| R13 | blank required value in returns | 0 | 0 | PASS | none |
| R14 | category not in allowed list (exact text) | 0 | 3 | FLAG | **Fix (C1):** `fashion `, ` HOME`, `Sports  ` are spacing/case variants |
| R15 | category not allowed after trim + initcap | 0 | 0 | PASS | proves C1 maps all 3 rows |
| R16 | store_format not allowed | 0 | 0 | PASS | none |
| R17 | return_reason not allowed | 0 | 0 | PASS | none |
| R18 | quantity / return_qty not a positive integer | 0 | 0 | PASS | none |
| R19 | price / cost / discount not a decimal | 0 | 0 | PASS | none |
| R20 | date not YYYY-MM-DD | 0 | 0 | PASS | none |
| R21 | sale_date outside 2025 | 0 | 0 | PASS | none |
| R22 | sales line store missing from stores | 0 | 0 | PASS | none |
| R23 | sales line product missing from products | 0 | 0 | PASS | none |
| R24 | return for a sale line that does not exist | 0 | 2 | FLAG | **Exclude (C4):** cannot be valued; kept in `staging.rejected_returns` |
| R25 | return_date before sale_date | 0 | 2 | FLAG | **Exclude (C4):** impossible order of events; kept in `staging.rejected_returns` |
| R26 | return_qty above quantity sold | 0 | 0 | PASS | rule C4 kept for future loads |
| R27 | unit_cost above list_price | 0 | 0 | PASS | none |
| R28 | one transaction in more than one store or date | 0 | 0 | PASS | baskets are valid for Avg Basket Value |

## 2. Raw to staging reconciliation (`sql/04_raw_to_staging_recon.sql`)
| Table | Raw rows | Staging rows | Removed | Documented removed | Numeric total | Raw | Staging | Diff | Documented diff | Status |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
| stores | 8 | 8 | 0 | 0 | row count | | | | | PASS |
| products | 48 | 48 | 0 | 0 | sum(list_price) | 22,909.52 | 22,909.52 | 0.00 | 0 | PASS |
| sales_lines | 4,532 | 4,528 | 4 | 4 (duplicates) | sum(quantity) | 10,319 | 10,308 | 11 | 11 (units on duplicate rows) | PASS |
| returns | 446 | 442 | 4 | 4 (rejected) | sum(return_qty) | 660 | 656 | 4 | 4 (units on rejected returns) | PASS |

## 3. Reporting views (`sql/06_reporting_checks.sql`)
| Check | Description | Expected | Actual | Status |
|---|---|---:|---:|---|
| P01 | fact rows = staging.sales_lines | 4,528 | 4,528 | PASS |
| P02 | fact sum(quantity) = staging | 10,308 | 10,308 | PASS |
| P03 | fact returned units = staging.returns | 656 | 656 | PASS |
| P04 | fact gross amount = staging qty x price | 4,126,841.92 | 4,126,841.92 | PASS |
| P05 | net sales + return amount = sales amount (rows breaking it) | 0 | 0 | PASS |
| P06-P09 | duplicate keys in fact, dim_date, dim_store, dim_product | 0 | 0 | PASS |
| P10-P12 | orphan keys fact -> dim_date / dim_store / dim_product | 0 | 0 | PASS |
| P13 | sum of monthly baskets = distinct baskets | 2,862 | 2,862 | PASS |
| P14 | months in kpi_monthly | 12 | 12 | PASS |

### Defect found and fixed during the first run (V-01)
| Item | Detail |
|---|---|
| Symptom | First run: P10 = **13** orphan fact rows (FAIL); Python gate Q04 = 13 (FAIL, exit 1); `dim_date` had 364 rows, not 365. |
| Cause | `generate_series(date, date, interval '1 day')` returns `timestamptz`; the server time zone has a daylight-saving change, so one calendar day was skipped after the cast to date. |
| Fix | `dim_date` now adds integer day offsets to a DATE (`DATE '2025-01-01' + i`). |
| Evidence after fix | dim_date 365 rows, P10 = 0, Q04 = 0, all checks PASS. KPIs did not change (the fact view never depended on dim_date). |

## 4. Python quality gate (`checks/quality_checks.py`)
Final run: **12 of 12 PASS, exit code 0**, report `output/data_quality_report.csv`.
Checks: Q01 row count vs staging, Q02 key unique, Q03 no missing keys/measures, Q04 orphan keys, Q05 allowed values,
Q06 returned units <= sold, Q07 discount within promotion cap 0.30, Q08 no negative net sales, Q09 one store and date per basket,
Q10 all 12 months present, Q11 net sales recalculated in pandas vs SQL, Q12 gross margin % recalculated in pandas vs SQL.

### Deliberate failure test (AC3)
| Step | Change | Result |
|---|---|---|
| Break | `MAX_DISCOUNT_PCT = 0.30` changed to `0.20` | Q07 FAIL, actual 399 lines; "ERROR: quality gate FAILED on Q07"; **exit code 1** |
| Restore | set back to `0.30` | 12/12 PASS, exit code 0 |
Full before/after output: `docs/evidence/deliberate_failure_test.txt`.

## 5. Cleaning rules summary
| Rule | Decision | Rows affected | Effect on numbers |
|---|---|---:|---|
| C1 | trim text; category initcap | 3 products | products land in the right category |
| C2 | collapse exact duplicate sales lines | 4 rows removed | -11 units, avoids double-counted sales |
| C3 | blank discount = 0 | 15 lines | lines valued at full price |
| C4 | exclude orphan / impossible returns | 4 returns (4 units) | return rate and margin lost exclude them |
