# AI workflow log: TradeLens Retail BI

## 1. Policy
- **AI as a drafting assistant:** AI drafts code and text. Nothing is kept until a real check passes, such as a SQL check, the Python gate, the reconciliation or a visual review.
- **No confidential data:** the dataset is synthetic. It was made by `data/generate_retail_data.py` (seed 2025) and contains no real customers, stores or prices, so there was no confidential data to share.
- **No secrets:** the AI never received, typed or stored the database password.
  - The author set `PGPASSWORD` as a user environment variable in their own PowerShell window.
  - The author typed the password in the Power BI credentials dialog themselves.
  - No file in this project contains the password or a connection string with a password.
- **Honest record:** entries include what was changed or rejected, not only what was accepted.
- **Tool used:** Claude Code (Anthropic, model Claude Opus) in the Claude desktop app, with permission to run commands on the author's machine. The author gave the task and approved access. The AI wrote the scripts, ran them and read their outputs.
- **When entries were written:** during the working session on 2026-12-08, as each stage finished. The evidence column points to files that the step produced.

## 2. Field explanation
| Field | Meaning |
|---|---|
| ID | Entry number (AI-01, AI-02, ...) |
| Date | Date the AI was used |
| Tool | AI tool and model |
| Stage | Project phase (plan, data, SQL, Python, Power BI, docs) |
| Purpose | Why the AI was used |
| Exact prompt | The instruction given to the AI, word for word. Agent steps that followed from an earlier prompt say so. |
| Data shared | What the AI could see |
| Output | What the AI produced |
| Verification | The real check used to test the output |
| Result | What the check showed |
| Decision | Accepted (used as is), Modified (used after changes) or Rejected (not used) |
| Evidence | File or log that proves the result |

## 3. Summary
| ID | Stage | Purpose | Decision | Evidence |
|---|---|---|---|---|
| AI-01 | Plan | Turn the brief PDF into business questions, requirements and acceptance criteria | Accepted | `docs/capstone_brief.md` |
| AI-02 | Data | Synthetic retail data generator with injected quality issues | Accepted | `data/generate_retail_data.py`, `logs/02_raw_validation.log` |
| AI-03 | SQL | Reporting views and the date dimension | Modified | `logs/06_reporting_checks.log`, validation log V-01 |
| AI-04 | Python | Quality gate with 12 checks and a deliberate failure test | Accepted | `output/data_quality_report.csv`, `docs/evidence/deliberate_failure_test.txt` |
| AI-05 | Power BI | Star schema, DAX measures and dashboard layout | Modified | `recon/monthly_measure_test_results.csv`, `docs/images/dashboard_overview.png` |
| AI-06 | Docs / review | Reuse of the earlier partial submission and a month-on-month card | Rejected | this entry |

Totals: **3 Accepted, 2 Modified, 1 Rejected.**

## 4. Entries

### AI-01: Brief and plan
| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Tool | Claude Code (Claude Opus) |
| Stage | Plan |
| Purpose | Read the project PDF and the author's unfinished earlier submission. Choose a brief and draft the business questions, FR/NFR, acceptance criteria and scope. |
| Exact prompt | "اعمل التاسك دا انا كنت كنت عملت جزء منه ومكملتش الباقي ف اعمله انت بقي وخد اكسيس ع الجهاز" (English: "Do this task. I had done part of it and didn't finish the rest, so you do it, and take access to the machine.") The project PDF, the course dataset ZIP and the earlier partial submission ZIP were attached. |
| Data shared | The project brief PDF; the course telecom dataset (only to confirm it must not be reused); the author's earlier partial submission. No personal or company data. |
| Output | Brief B (Retail) was chosen, with 4 business questions, FR1-FR11 and NFR1-NFR8 mapped to files, testable AC1-AC10 and a traceability table. |
| Verification | Each FR and NFR in the PDF was checked against the traceability table. Every acceptance criterion was checked for vague words ("correct", "good", "user friendly"). |
| Result | All 11 FR and 8 NFR are mapped to at least one file. Every acceptance criterion has a number or a file that can be checked. |
| Decision | **Accepted** |
| Evidence | `docs/capstone_brief.md` |

### AI-02: Synthetic data generator
| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Tool | Claude Code (Claude Opus) |
| Stage | Data |
| Purpose | Build 4 related source files, because the course dataset (telecom) is not allowed for this project. |
| Exact prompt | Agent step inside the AI-01 session. No separate prompt. |
| Data shared | None (the data is created by the script). |
| Output | `generate_retail_data.py`. It creates stores (8), products (48), sales_lines (4,532) and returns (446). It injects known issues: 4 duplicate lines, 15 blank discounts, 3 untidy categories, 2 orphan returns and 2 returns dated before the sale. |
| Verification | The raw validation script `sql/02_raw_validation.sql` was written to find the issues without using the generator's counts. Each FLAG count was then compared with the number injected. |
| Result | R07 = 4, R11 = 15, R14 = 3, R24 = 2 and R25 = 2, exactly as injected. All other checks PASS. A second run with seed 2025 gave identical files. |
| Decision | **Accepted** |
| Evidence | `data/generate_retail_data.py`, `logs/02_raw_validation.log`, `docs/data_plan.md` |

### AI-03: Reporting views and date dimension
| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Tool | Claude Code (Claude Opus) |
| Stage | SQL |
| Purpose | Draft `05_reporting_views.sql`: dim_date, dim_store, dim_product, fact_sales_line and kpi_monthly. |
| Exact prompt | Agent step inside the AI-01 session. No separate prompt. |
| Data shared | Table and column names of the staging layer. |
| Output | The first draft built `dim_date` with `generate_series(DATE, DATE, interval '1 day')::date`. |
| Verification | The reporting checks P01-P14 ran, then the Python gate. |
| Result | **FAIL.** P10 found 13 orphan fact rows and Q04 found 13. `dim_date` had 364 rows instead of 365. The timestamptz series lost one day at the daylight-saving change. |
| Decision | **Modified.** dim_date was rewritten with integer offsets (`DATE '2025-01-01' + i`) and a comment explains why. After the re-run, dim_date has 365 rows and P10 and Q04 are 0. The AI's first version looked right but was wrong, and only the orphan-key check caught it. |
| Evidence | `sql/05_reporting_views.sql` (comment), `logs/06_reporting_checks.log`, validation log V-01 |

### AI-04: Python quality gate
| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Tool | Claude Code (Claude Opus) |
| Stage | Python |
| Purpose | Write the gate: at least 6 checks, a KPI recalculation, exit code 1 on failure and a saved report. |
| Exact prompt | Agent step inside the AI-01 session. No separate prompt. |
| Data shared | Table and column names of the reporting views. |
| Output | `quality_checks.py` with 12 checks (Q01-Q12). Q11 and Q12 recalculate net sales and GM % in pandas and compare them with SQL. |
| Verification | 1) Normal run. 2) Deliberate failure: discount cap changed from 0.30 to 0.20. 3) Cap restored and run again. |
| Result | 1) 12/12 PASS, exit 0. 2) Q07 FAIL, actual 399, exit 1. 3) 12/12 PASS, exit 0. |
| Decision | **Accepted** |
| Evidence | `output/data_quality_report.csv`, `docs/evidence/deliberate_failure_test.txt` |

### AI-05: Power BI model, measures and layout
| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Tool | Claude Code (Claude Opus) |
| Stage | Power BI |
| Purpose | Generate the star schema, 14 DAX measures and the one-page dashboard as a PBIP project (`powerbi/build_pbip.py`), then save it as a `.pbix`. |
| Exact prompt | Agent step inside the AI-01 session. No separate prompt. |
| Data shared | Column names of the reporting views. |
| Output | The model (FactSales plus DimDate marked as a date table, DimStore, DimProduct and `_Measures`), the measures with descriptions, and 15 visuals with alt text. |
| Verification | 1) DAX queries against the open model were compared with SQL (`recon/`). 2) A screenshot of the dashboard was reviewed with all slicers cleared. |
| Result | Measures: 42/42 and 96/96 PASS. The layout review found problems: duplicate slicer titles, a meaningless Total row in the month-on-month table and cut-off column names. |
| Decision | **Modified.** Slicer headers were hidden, totals were turned off in the monthly table and columns got shorter display names and new widths. The model was rebuilt, refreshed and checked again. |
| Evidence | `recon/reconciliation_results.csv`, `recon/monthly_measure_test_results.csv`, `docs/images/dashboard_overview.png` |

### AI-06: Rejected suggestions
| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Tool | Claude Code (Claude Opus) |
| Stage | Docs / review |
| Purpose | Decide what to keep from the author's earlier partial submission, and whether to show a "Net Sales MoM %" KPI card. |
| Exact prompt | Agent step inside the AI-01 session. No separate prompt. |
| Data shared | The earlier partial submission files. |
| Output | Two items were proposed: (a) reuse the earlier documents, which said checks passed (for example "15/15 PASS") before any pipeline had been run; (b) a MoM % card on the dashboard. |
| Verification | (a) Each claim was checked against the logs of a fresh run. (b) The DAX was tested with all slicers cleared. |
| Result | (a) No run produced those results, so the claims could not be supported. (b) With no month selected, the previous-month measure is not meaningful for a full year, and the card showed a misleading value. |
| Decision | **Rejected.** (a) All documents were rewritten from real outputs of this run. (b) MoM % is shown only in the monthly table, where each row has a previous month and January is blank. |
| Evidence | `logs/`, `docs/kpi_definitions.md` (previous-period section), `docs/images/dashboard_overview.png` |
