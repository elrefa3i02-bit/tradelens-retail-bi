# Capstone brief: TradeLens Retail BI

**Chosen brief: B, Retail.** A multi-store retailer's sales are growing but profit is not.
Portfolio project on **synthetic, anonymized data**. No real customers, staff, suppliers or accounts are involved.
Author: Youssef Elrefaie. Date: 2026-12-08.

## 1. Business context
TradeLens Retail runs 7 physical stores in 4 Egyptian cities and 1 online store, selling 48 products in 6 categories.
Sales in 2025 kept rising month after month, but management sees that profit does not rise with them.
The Merchandising Manager needs one trusted view of net sales, gross margin and returns by store, category and month,
and wants to know which categories give back the most margin through returns.

## 2. Stakeholders
| Stakeholder | Role | Decision they take with this solution |
|---|---|---|
| Merchandising Manager (primary) | Owns assortment, pricing and promotions | Which categories and promotions to change, where to act on returns |
| Store Operations Lead | Runs the 8 stores | Which stores need a margin or returns action plan |
| Finance Controller | Signs off the figures | Accepts the numbers only if SQL, Python and Power BI agree |
| Data team (author) | Builds and maintains the pipeline | Re-runs and reconciles the pipeline each refresh |

## 3. Business questions
| ID | Business question |
|---|---|
| Q1 | Which stores and product categories generate the most net sales, and what gross margin % does each earn? |
| Q2 | Do net sales and gross margin % move together month by month in 2025, or does margin fall while sales grow? |
| Q3 | Which product categories lose the most margin to returns, and what is their return rate? |
| Q4 | What is the average basket value, and which store formats and channels have the lowest basket value? |

## 4. Functional requirements (as built)
| ID | Requirement | Where it is met |
|---|---|---|
| FR1 | Questions Q1-Q4 each map to a requirement and acceptance criterion (traceability, section 8) | this file |
| FR2 | 4 related source files loaded to schema `raw` (all TEXT), then typed schema `staging` with primary keys | `sql/01_raw_load.sql`, `sql/03_staging.sql` |
| FR3 | 28 raw validation checks: row count, duplicate keys, blanks, allowed values, numeric/date format + 7 retail-specific checks | `sql/02_raw_validation.sql` |
| FR4 | Reporting views: 1 fact view at sale-line grain + 3 dimension views, proved by totals, duplicate and orphan checks | `sql/05_reporting_views.sql`, `sql/06_reporting_checks.sql` |
| FR5 | Python quality gate with 12 checks incl. 2 KPI recalculations vs SQL, writes CSV report, exits 1 on failure | `checks/quality_checks.py` |
| FR6 | Power BI star schema: FactSales + DimDate (marked) + DimStore + DimProduct, many-to-one single direction, `_Measures` table | `powerbi/TradeLens_Retail.pbix` |
| FR7 | 14 explicit DAX measures incl. safe-divide ratios, monetary measures, previous-month comparison, tested per month | `powerbi/dax/*.dax`, `recon/monthly_measure_test_results.csv` |
| FR8 | One-page dashboard: 6 KPI cards, 2 driver charts, 3 slicers, monthly table, category detail table | `docs/images/dashboard_overview.png` |
| FR9 | 7 KPIs reconciled across SQL, Python, Power BI for overall + test month 2025-06, tolerance written first | `docs/reconciliation_log.md` |
| FR10 | 4 insights as observation, evidence, so what, recommendation | `docs/case_study.md` |
| FR11 | AI workflow log, README, case study, walkthrough outline linked to each other | `README.md`, `docs/` |

## 5. Non-functional requirements
| ID | Requirement | How it is met |
|---|---|---|
| NFR1 Reproducibility | Scripts numbered 01-07, safe to re-run on an empty database; `run_pipeline.ps1` drops and rebuilds everything | Rebuild run on 2026-12-08 gave identical KPIs |
| NFR2 Refresh | Power BI imports the `reporting` views through parameters `DatabaseServer` / `DatabaseName`; Refresh needs no manual data edits | Refresh tested on 2026-12-08 |
| NFR3 Data protection | Synthetic data only, no names of people, phone numbers or account numbers; store names are invented location labels | Privacy scan, `docs/definition_of_done.md` |
| NFR4 Security | Password only in the `PGPASSWORD` environment variable and the Power BI credentials dialog; never in code, docs, screenshots | Scan for password strings: 0 hits |
| NFR5 Accuracy | Every published figure checked in at least two independent ways; tolerance fixed before comparison | `docs/reconciliation_log.md` |
| NFR6 Maintainability | snake_case for schemas, tables, views and columns; PascalCase for Power BI tables; Title Case for measures; every script starts with a purpose comment | all scripts |
| NFR7 Documentation | Every cleaning rule and excluded row written in the validation log or KPI definitions | `docs/validation_log.md` |
| NFR8 Accessibility | Alt text on all 15 visuals, data labels so colour is never the only cue, report saved with all slicers cleared | `powerbi/TradeLens_Retail.Report` |

## 6. Acceptance criteria (testable)
| ID | Criterion | Pass condition |
|---|---|---|
| AC1 | Raw row counts equal source file rows | stores 8, products 48, sales_lines 4,532, returns 446 (checks R01-R04) |
| AC2 | Full rebuild on an empty database gives the same KPIs | `run_pipeline.ps1` exit code 0 and `recon/sql_kpis.csv` unchanged |
| AC3 | Python gate reports 0 failures and a deliberately broken rule stops it | 12/12 PASS exit 0; broken rule gives exit 1 (`docs/evidence/deliberate_failure_test.txt`) |
| AC4 | At least 4 KPIs defined with question, formula, grain, source, format, owner, edge cases | 7 KPIs in `docs/kpi_definitions.md` |
| AC5 | Overall and 2025-06 KPIs match across 3 tools | counts difference = 0; money and rates difference <= 0.01; 42/42 PASS |
| AC6 | Every dashboard card comes from an explicit measure and equals the log with slicers cleared | 6/6 cards equal `docs/reconciliation_log.md` |
| AC7 | No personal data, password or connection string in any file, image or video | scan = 0 hits |
| AC8 | AI log has >= 4 complete entries and a matching summary | 6 entries, summary 3 Accepted / 2 Modified / 1 Rejected |
| AC9 | README and case study have no placeholders; video 5-8 min linked in README | checked at submission (video link added by author) |
| AC10 | Reporting views prove the declared grain | P06-P12 = 0 duplicate keys, 0 orphan keys |

## 7. Scope
**In scope:** 2025 sales lines, returns, product cost and store master; PostgreSQL raw/staging/reporting layers; Python quality gate and
independent KPI recalculation; Power BI import model and one-page dashboard; reconciliation, documentation and walkthrough.
**Out of scope:** forecasting or machine learning, customer-level analysis (no customer data exists), inventory and stock-outs,
supplier costs other than standard unit cost, tax, publishing to the Power BI service and scheduled refresh, return-on-investment estimates.

## 8. Traceability
| Question | Requirement(s) | Acceptance criterion | Dashboard element | Measure(s) |
|---|---|---|---|---|
| Q1 | FR4, FR6, FR8 | AC5, AC6, AC10 | Q1 store bar chart, category detail table, cards | Net Sales, Gross Margin % |
| Q2 | FR7, FR8 | AC5, AC6 | Q2 combo chart, Q2 month-over-month table | Net Sales, Gross Margin %, Net Sales MoM %, Gross Margin % Change |
| Q3 | FR3, FR4, FR8 | AC1, AC5 | Q3 bar chart, category detail table | Margin Lost to Returns, Return Rate % |
| Q4 | FR4, FR8, FR9 | AC5, AC6 | Avg Basket Value card, region slicer, category table | Avg Basket Value, Baskets |

## 9. Assumptions
- One row of `sales_lines.csv` is one product on one till transaction; `transaction_id` is the basket.
- `unit_cost` in the product master is the standard cost for all of 2025 (no cost history).
- Returned units go back to stock, so their cost is not part of cost of goods sold.
- A return is reported in the month of the original sale, not the month it came back.
- A blank discount means no discount was keyed at the till.

## 10. Definition of done
See `docs/definition_of_done.md` (final checklist with evidence, run on 2026-12-08).
