# reconcile_kpis.py
# Purpose: compare the same KPIs from SQL, Python and Power BI (FR9) for the overall period and the test month.
# Inputs : recon/sql_kpis.csv, recon/python_kpis.csv, recon/powerbi_kpis.csv (long format: scope, kpi, value)
# Output : recon/reconciliation_results.csv ; exit code 1 if any comparison is outside tolerance.
# TOLERANCES were written in docs/reconciliation_log.md BEFORE the first comparison and must not be changed
# after seeing a difference: counts exact (0), money and rates absolute difference <= 0.01
# (rates compared in PERCENT units on both sides).
# Run from the project root:  python checks/reconcile_kpis.py

import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECON = os.path.join(ROOT, 'recon')
TOLERANCE = {
    'baskets': 0, 'units_sold': 0,
    'net_sales': 0.01, 'gross_margin_pct': 0.01, 'return_rate_pct': 0.01,
    'avg_basket_value': 0.01, 'return_margin_lost': 0.01,
}
TOOLS = {'SQL': 'sql_kpis.csv', 'Python': 'python_kpis.csv', 'PowerBI': 'powerbi_kpis.csv'}

frames = []
for tool, fname in TOOLS.items():
    d = pd.read_csv(os.path.join(RECON, fname), dtype={'scope': str})
    d['tool'] = tool
    frames.append(d)
wide = pd.concat(frames).pivot_table(index=['scope', 'kpi'], columns='tool', values='value', aggfunc='first')

rows = []
for (scope, kpi), v in wide.iterrows():
    tol = TOLERANCE[kpi]
    for a, b in (('SQL', 'Python'), ('SQL', 'PowerBI'), ('Python', 'PowerBI')):
        diff = abs(float(v[a]) - float(v[b]))
        ok = diff <= tol + 1e-9
        rows.append({'scope': scope, 'kpi': kpi, 'comparison': f'{a} vs {b}', 'value_a': v[a], 'value_b': v[b],
                     'abs_difference': round(diff, 6), 'tolerance': tol, 'status': 'PASS' if ok else 'FAIL'})

res = pd.DataFrame(rows)
order = {k: i for i, k in enumerate(TOLERANCE)}
res['_s'] = (res['scope'] != 'overall').astype(int)
res['_k'] = res['kpi'].map(order)
res = res.sort_values(['_s', '_k'], kind='stable').drop(columns=['_s', '_k'])
res.to_csv(os.path.join(RECON, 'reconciliation_results.csv'), index=False)
print(res.to_string(index=False))
fails = int((res['status'] == 'FAIL').sum())
print(f'{len(res) - fails} of {len(res)} comparisons within tolerance')

# Measure tests for EVERY month: Power BI DAX (SUMMARIZECOLUMNS by month) vs SQL reporting.kpi_monthly
sql_m = pd.read_csv(os.path.join(RECON, 'sql_kpi_monthly.csv'), dtype={'year_month': str}).set_index('year_month')
pbi_m = pd.read_csv(os.path.join(RECON, 'powerbi_monthly_measure_tests.csv'), dtype={'year_month': str}).set_index('year_month')
mrows = []
for ym in sql_m.index:
    for kpi in ['baskets', 'units_sold', 'net_sales', 'gross_margin', 'gross_margin_pct', 'return_rate_pct',
                'avg_basket_value', 'return_margin_lost']:
        tol = TOLERANCE.get(kpi, 0.01)
        a, b = float(sql_m.loc[ym, kpi]), float(pbi_m.loc[ym, kpi])
        mrows.append({'year_month': ym, 'kpi': kpi, 'sql': a, 'powerbi': b, 'abs_difference': round(abs(a - b), 6),
                      'tolerance': tol, 'status': 'PASS' if abs(a - b) <= tol + 1e-9 else 'FAIL'})
mres = pd.DataFrame(mrows)
mres.to_csv(os.path.join(RECON, 'monthly_measure_test_results.csv'), index=False)
mfails = int((mres['status'] == 'FAIL').sum())
print(f'Monthly measure tests (SQL vs Power BI, 12 months x 8 measures): {len(mres) - mfails} of {len(mres)} PASS')
fails += mfails
if fails:
    print('ERROR: reconciliation differences outside tolerance - investigate, do not change the tolerance.', file=sys.stderr)
    sys.exit(1)
