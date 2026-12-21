# TradeLens Retail BI: from till data to a trusted margin dashboard

> **One line:** a PostgreSQL → Python → Power BI pipeline on synthetic retail data, with 7 KPIs reconciled across all three tools (42 of 42 comparisons, difference 0).
> Repository: `tradelens-retail-bi` · Topics: `power-bi` `dax` `postgresql` `sql` `python` `pandas` `data-validation` `star-schema` `portfolio`
> *Portfolio project (AMIT Course 5, Topic 13, Brief B: Retail) on synthetic data. It is not a real client engagement.*

![One-page TradeLens Retail dashboard for 2025 with all slicers cleared: net sales EGP 3,499,301.95, gross margin 34.64%, return rate 6.36%, 2,862 baskets, average basket EGP 1,222.68 and EGP 121,830.64 margin lost to returns.](docs/images/dashboard_overview.png)

## 1. Business Question
A fictional retailer (7 stores and 1 online shop, 48 products, 6 categories) saw sales rise in 2025 while profit did not. The Merchandising Manager asked: (Q1) which stores and categories earn the most, (Q2) do sales and margin move together, (Q3) which categories lose the most margin to returns, (Q4) where are baskets smallest? Full brief: `docs/capstone_brief.md`.

## 2. Data
Synthetic and anonymised, created by a seeded script (`data/generate_retail_data.py`, seed 2025). Four source files: stores (8 rows), products (48), sales lines (4,532) and returns (446). No real customers, staff or accounts; store names are invented location labels. Safe-data statement: nothing in the repository comes from a real person or company.

## 3. Approach
1. **PostgreSQL 16:** raw schema (all text) → typed staging with cleaning rules C1–C4 → reporting views (`dim_date`, `dim_store`, `dim_product`, `fact_sales_line` at sale-line grain).
2. **Python:** a 12-check quality gate that exits with an error on failure, plus an independent KPI recalculation from the raw CSVs.
3. **Power BI:** star schema with one fact table, 3 dimensions, a marked date table, a separate `_Measures` table with 14 DAX measures (ratios use `DIVIDE`) and a one-page dashboard with 3 slicers.
4. **Reconciliation:** 7 KPIs compared across SQL, Python and Power BI, for the whole year and for June 2025, with a tolerance written before the comparison (counts exact, money and rates within 0.01).

## 4. Results
| # | Result | Number | Comparison / context | Source |
|---|---|---|---|---|
| 1 | Net sales, December 2025 | EGP 307,300.41 | -11.9% against November (348,970.51) | `recon/sql_kpi_monthly.csv` |
| 2 | Sales grew but margin fell | Second-half net sales +11.7%; gross margin 35.55% → 33.82% | Discounts rose from 4.94% to 8.03% of gross sales | `docs/case_study.md` |
| 3 | Returns hit two categories hardest | Fashion lost EGP 67,579 = 55.5% of margin lost to returns (121,830.64 in total) | Electronics adds 17.6% | `docs/case_study.md`, `recon/reconciliation_results.csv` |
| 4 | Online has the smallest baskets | EGP 1,094.63 online | EGP 1,247.07 in physical stores | `docs/case_study.md` |

These are associations in sample data, not tested causes.

## 5. Validation Evidence
- **Raw → staging:** 4,532 → 4,528 sales lines (4 exact duplicates removed) and 446 → 442 returns (4 rejected: 2 for a missing sale line, 2 with return before sale). `docs/validation_log.md`
- **Quality gate:** 12 of 12 checks pass; a deliberately broken rule (promotion cap 0.30 → 0.20) made Q07 fail and the gate exit with code 1, then the rule was restored. `docs/evidence/deliberate_failure_test.txt`
- **Cross-tool reconciliation:** 42 of 42 comparisons pass with difference 0; 96 of 96 monthly measure tests pass. `docs/reconciliation_log.md`, `recon/reconciliation_results.csv`
- **A defect I found:** the first build had 13 fact rows with no date in `dim_date` because a daylight-saving change skipped a day. Fixed with integer day offsets. Validation log V-01.

## 6. AI Use and Verification
An AI coding agent (Claude Code) drafted code and documents. It ran with permission on my machine, so it could read the project files, including the synthetic data; there was no real or confidential data to protect. It never received my database password (set as an environment variable and typed in the Power BI dialog by me). Every output was checked before it was kept: 3 accepted, 2 modified (one was the date-table bug caught by the orphan-key check) and 1 rejected (unsupported "PASS" claims and a misleading month-on-month card). Full record with prompts: `docs/ai_workflow_log.md`.

## 7. Limitations and Next Steps
- Synthetic data, so results show what the pipeline can find, not facts about a real retailer.
- One standard unit cost for all of 2025; returns are reported in the month of the original sale.
- Import model refreshed in Power BI Desktop only; not published or scheduled.
- The 5–8 minute walkthrough video is not recorded yet.
- Next: record the walkthrough, add a weekly sales view and an Excel PivotTable cross-check.

## 8. Files and How to Reproduce
`sql/01–07_*.sql` (numbered scripts) · `checks/` (quality gate, Python KPIs, reconciliation) · `powerbi/` (`.pbix`, semantic model `model.bim`, DAX queries) · `recon/` · `docs/` (brief, plan, KPI definitions, logs, case study) · `output/data_quality_report.csv`.
To reproduce: set `PGPASSWORD` in your session (never in a file), run `run_pipeline.ps1` to rebuild the database and run the gate, open the `.pbix` and refresh, run `powerbi/run_dax_queries.ps1`, then `python checks/reconcile_kpis.py`.
