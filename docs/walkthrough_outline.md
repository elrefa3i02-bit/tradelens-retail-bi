# Walkthrough outline (target 7 minutes, allowed 5-8)

**Video link:** _to be added by the author after recording_. The same link goes in `README.md`.

**Recording rules:**
- Power BI is saved with all slicers cleared.
- No password, connection dialog or environment variable value appears on screen.
- Every number spoken comes from `docs/reconciliation_log.md`.

| Time | Section | What to show | What to say (key numbers) |
|---|---|---|---|
| 0:00-0:45 | Problem and acceptance criteria | `docs/capstone_brief.md`, sections 3 and 6 | Sales are growing but margin is not. Four questions. Acceptance criteria are numeric: counts exact, money and rates within 0.01. Synthetic data only. |
| 0:45-2:00 | Data and pipeline | `data/raw` files, `run_pipeline.ps1` running, `logs/02_raw_validation.log` | 4 files: 8 stores, 48 products, 4,532 sales lines, 446 returns. Raw (text), then staging (typed, keys), then reporting views. 28 raw checks flag 4 duplicates, 15 blank discounts, 3 untidy categories and 4 invalid returns, each with a rule (C1-C4). |
| 2:00-2:45 | Quality gate | `output/data_quality_report.csv`, `docs/evidence/deliberate_failure_test.txt` | 12/12 checks PASS with exit 0. A broken discount cap gives Q07 FAIL (399 lines) and exit 1, then restore. Mention the DST date-table bug caught by the orphan check. |
| 2:45-4:45 | Dashboard demo (planned clicks) | `TradeLens_Retail.pbix` | 1) Cards with slicers cleared: Net Sales 3,499,301.95, GM 34.64%, Return rate 6.36%, Baskets 2,862, Avg basket 1,222.68, Margin lost 121,830.64. 2) Combo chart: November has the highest sales (348,970.51) and the lowest GM (31.82%). 3) Category bar: Fashion has lost 67,578.77. 4) Month slicer 2025-06: Net Sales 280,386.54, return rate 8.95%. 5) Region slicer Online: the basket is smaller. Clear the slicers. |
| 4:45-5:45 | Reconciliation | `docs/reconciliation_log.md`, `recon/reconciliation_results.csv` | Tolerance was written first. 7 KPIs × 2 periods × 3 tool pairs = 42/42 PASS with 0 difference. 96/96 monthly measure tests PASS. |
| 5:45-6:30 | Insights | `docs/case_study.md` | H2 sales +11.7% while GM fell from 35.55% to 33.82% and discounts rose from 4.94% to 8.03%. 20%+ discount lines earn 20.48% GM. Fashion is 55.5% of margin lost. Online return rate is 9.15%. These are associations, not causes. |
| 6:30-7:00 | AI use and limitations | `docs/ai_workflow_log.md`, README limitations | 6 entries: 3 accepted, 2 modified, 1 rejected. The AI's date table was wrong and was fixed. Limitations: synthetic data, standard cost, returns in the sale month. |

**Checklist after recording:**
- Length is between 5 and 8 minutes.
- Numbers spoken match the reconciliation log.
- No password or personal data appears on screen.
- The link opens in a private browser window.
