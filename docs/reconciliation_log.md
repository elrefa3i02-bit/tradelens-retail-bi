# Reconciliation log: TradeLens Retail BI

## 1. Tolerance (written before any comparison was run)
| KPI type | KPIs | Tolerance |
|---|---|---|
| Counts | Baskets, Units Sold | **0** (exact) |
| Money (EGP, 2 decimals) | Net Sales, Avg Basket Value, Margin Lost to Returns | **0.01** absolute |
| Rates (percent units, 2 decimals) | Gross Margin %, Return Rate % | **0.01** percentage point |

Reason: all three tools round to 2 decimals only at the end, so any difference above one cent or 0.01 pp is a logic
difference, not rounding. The tolerance is in code: `TOLERANCE` in `checks/reconcile_kpis.py`.

## 2. Scope
- **KPIs:** 7 (Baskets, Units Sold, Net Sales, Gross Margin %, Return Rate %, Avg Basket Value, Margin Lost to Returns).
  This is more than the required 4.
- **Periods:** full year 2025 (overall) and the test month **2025-06**. June was chosen because it has the highest return rate, so the return logic is tested hardest.
- **Three independent sources:**
  - **SQL:** `sql/07_recon_sql_kpis.sql` over `reporting.fact_sales_line`, giving `recon/sql_kpis.csv`.
  - **Python:** `checks/python_kpis.py` recalculates from the raw CSV files with the documented cleaning rules C1-C4. It does not read the database. Output: `recon/python_kpis.csv`.
  - **Power BI:** `powerbi/dax/recon_kpis.dax` runs the report's own measures against the open model through the local Analysis Services port. Output: `recon/powerbi_kpis.csv`.
- **Comparisons:** each KPI and period is compared three ways (SQL vs Python, SQL vs Power BI, Python vs Power BI). That gives 7 × 2 × 3 = **42 comparisons**.

## 3. Results (`recon/reconciliation_results.csv`)
| KPI | Overall SQL | Overall Python | Overall Power BI | 2025-06 SQL | 2025-06 Python | 2025-06 Power BI | Max abs diff | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Baskets | 2,862 | 2,862 | 2,862 | 228 | 228 | 228 | 0 | PASS |
| Units Sold | 10,308 | 10,308 | 10,308 | 816 | 816 | 816 | 0 | PASS |
| Net Sales (EGP) | 3,499,301.95 | 3,499,301.95 | 3,499,301.95 | 280,386.54 | 280,386.54 | 280,386.54 | 0.00 | PASS |
| Gross Margin % | 34.64 | 34.64 | 34.64 | 33.30 | 33.30 | 33.30 | 0.00 | PASS |
| Return Rate % | 6.36 | 6.36 | 6.36 | 8.95 | 8.95 | 8.95 | 0.00 | PASS |
| Avg Basket Value (EGP) | 1,222.68 | 1,222.68 | 1,222.68 | 1,229.77 | 1,229.77 | 1,229.77 | 0.00 | PASS |
| Margin Lost to Returns (EGP) | 121,830.64 | 121,830.64 | 121,830.64 | 14,256.54 | 14,256.54 | 14,256.54 | 0.00 | PASS |

**42 of 42 comparisons PASS.**

### Measure tests by month (`recon/monthly_measure_test_results.csv`)
Eight Power BI measures were compared with `reporting.kpi_monthly` for each of the 12 months, giving 96 tests:

- Net Sales, Gross Margin, Gross Margin %, Units Sold, Return Rate %, Baskets, Avg Basket Value, Margin Lost.

**96 of 96 PASS**, with a maximum difference of 0.

This also checks that the DimDate relationship and month filter behave the same as the SQL `date_trunc('month', ...)`.

## 4. Differences found and how they were resolved
| ID | Difference | Cause | Resolution |
|---|---|---|---|
| D1 | Found before reconciliation. The first build had 13 fact rows with no date in `dim_date`. Power BI would have shown 13 lines (one day) under a blank date, and a monthly total would have been short by that day. | `generate_series` on `timestamptz` skipped a day at the daylight-saving change. | Fixed in `sql/05_reporting_views.sql` with integer day offsets. Gate checks P10 and Q04 now protect it. See validation log V-01. |
| D2 | Rate units differ: SQL and Python return percent (34.64), while DAX returns a fraction (0.3464). | This is a design choice and not an error. | The DAX query multiplies rates by 100 before export, so they are compared in the same unit. |
| — | No rounding differences were seen. | All tools sum unrounded line values and round once at the end. | None needed. |

## 5. How to re-run
1. Run `.\run_pipeline.ps1` to rebuild the database, run the gate and write `recon/sql_kpis.csv` and `recon/python_kpis.csv`.
2. Open `powerbi/TradeLens_Retail.pbix` (or the `.pbip` project) in Power BI Desktop and click **Refresh**.
3. Run `.\powerbi\run_dax_queries.ps1` while Power BI Desktop is open. It writes `recon/powerbi_kpis.csv` and `recon/powerbi_monthly_measure_tests.csv`.
4. Run `python checks/reconcile_kpis.py`. It prints the table and exits with 1 if any comparison is outside tolerance.
