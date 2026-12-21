# Definition of done: final check (2026-12-08)

| # | Item | Evidence | Status |
|---|---|---|---|
| 1 | Rebuild from an empty database | `run_pipeline.ps1` drops and recreates `tradelens_retail` and runs scripts 01-07. Logs are in `logs/`. | Done |
| 2 | Raw, staging and reporting checks pass (flags explained) | `logs/02_raw_validation.log`, `logs/04_raw_to_staging_recon.log`, `logs/06_reporting_checks.log` | Done |
| 3 | Python quality gate: 0 failures | `output/data_quality_report.csv` 12/12 PASS, exit 0 | Done |
| 4 | Deliberate failure test stops the gate | `docs/evidence/deliberate_failure_test.txt` (exit 1, then exit 0) | Done |
| 5 | Power BI refreshed with all slicers cleared; cards equal the reconciliation log | `docs/images/dashboard_overview.png`, `recon/powerbi_kpis.csv` | Done |
| 6 | 7 KPIs reconciled across the 3 tools within the stated tolerance | `recon/reconciliation_results.csv` 42/42 PASS | Done |
| 7 | Measures tested for every month | `recon/monthly_measure_test_results.csv` 96/96 PASS | Done |
| 8 | No password, connection string with credentials or personal data in any file | Text search for password-like strings and e-mail addresses: 0 hits. The data is synthetic. | Done |
| 9 | No placeholders in README and case study | Text search for "TODO", "TBD" and "placeholder": 0 hits. The only open item is the video link, which is listed here. | Done |
| 10 | AI workflow log has 4 or more complete entries and a matching summary | `docs/ai_workflow_log.md`: 6 entries (3 Accepted, 2 Modified, 1 Rejected) | Done |
| 11 | Walkthrough video (5-8 min) recorded and linked in the README and outline; link opens in a private window | `docs/walkthrough_outline.md` | **Open: the author records it and adds the link** |
