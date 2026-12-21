# quality_checks.py
# Purpose: Python quality gate (FR5). Reads the PostgreSQL REPORTING views, runs 10 automated checks
# (including KPI recalculations compared with SQL aggregates), writes output/data_quality_report.csv
# and STOPS WITH EXIT CODE 1 when any check fails, so the Power BI refresh must not go ahead.
# Password: read from the PGPASSWORD environment variable by checks/db.py, never written in code.
# Run from the project root:  python checks/quality_checks.py

import os
import sys
from datetime import datetime

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import get_engine  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, 'output', 'data_quality_report.csv')

# Business rules (change only with a validation-log entry)
MAX_DISCOUNT_PCT = 0.30          # promotion policy cap: no line discount above 30 %
ALLOWED_CATEGORIES = {'Electronics', 'Fashion', 'Home', 'Beauty', 'Grocery', 'Sports'}
ALLOWED_FORMATS = {'Mall', 'High Street', 'Outlet', 'Online'}
EXPECTED_MONTHS = [f'2025-{m:02d}' for m in range(1, 13)]
MONEY_TOLERANCE = 0.01           # written before comparison, same as the reconciliation tolerance


def load(engine):
    with engine.connect() as con:
        fact = pd.read_sql(text('SELECT * FROM reporting.fact_sales_line'), con)
        dim_date = pd.read_sql(text('SELECT * FROM reporting.dim_date'), con)
        dim_store = pd.read_sql(text('SELECT * FROM reporting.dim_store'), con)
        dim_product = pd.read_sql(text('SELECT * FROM reporting.dim_product'), con)
        staging_rows = con.execute(text('SELECT COUNT(*) FROM staging.sales_lines')).scalar()
        sql_tot = con.execute(text(
            'SELECT SUM(net_sales_amount) AS net_sales, '
            '       100 * SUM(gross_margin_amount) / NULLIF(SUM(net_sales_amount), 0) AS gm_pct '
            'FROM reporting.fact_sales_line')).mappings().one()
    for c in ['unit_price', 'unit_cost', 'discount_pct', 'gross_amount', 'discount_amount', 'sales_amount',
              'return_amount', 'net_sales_amount', 'cogs_amount', 'gross_margin_amount', 'return_margin_lost']:
        fact[c] = fact[c].astype(float)
    fact['date_key'] = pd.to_datetime(fact['date_key'])
    dim_date['date_key'] = pd.to_datetime(dim_date['date_key'])
    return fact, dim_date, dim_store, dim_product, staging_rows, sql_tot


def run_checks(fact, dim_date, dim_store, dim_product, staging_rows, sql_tot):
    results = []

    def add(check_id, name, expected, actual, passed, detail):
        results.append({'check_id': check_id, 'check_name': name, 'expected': expected, 'actual': actual,
                        'status': 'PASS' if passed else 'FAIL', 'detail': detail})

    n = len(fact)
    add('Q01', 'fact row count equals staging.sales_lines', staging_rows, n, n == staging_rows,
        'grain: one row per sale line')

    dup = int(fact['sale_line_id'].duplicated().sum())
    add('Q02', 'sale_line_id unique in fact', 0, dup, dup == 0, 'declared grain key')

    key_cols = ['sale_line_id', 'transaction_id', 'date_key', 'store_id', 'product_id', 'quantity', 'unit_price']
    nulls = int(fact[key_cols].isna().sum().sum())
    add('Q03', 'no missing values in key and measure columns', 0, nulls, nulls == 0, ', '.join(key_cols))

    orphans = int((~fact['date_key'].isin(dim_date['date_key'])).sum()
                  + (~fact['store_id'].isin(dim_store['store_id'])).sum()
                  + (~fact['product_id'].isin(dim_product['product_id'])).sum())
    add('Q04', 'orphan keys fact -> dim_date / dim_store / dim_product', 0, orphans, orphans == 0,
        'every fact key must exist in its dimension')

    bad_cat = int((~dim_product['category'].isin(ALLOWED_CATEGORIES)).sum()
                  + (~dim_store['store_format'].isin(ALLOWED_FORMATS)).sum())
    add('Q05', 'allowed values: category and store_format', 0, bad_cat, bad_cat == 0,
        'categories: ' + '/'.join(sorted(ALLOWED_CATEGORIES)))

    bad_ret = int(((fact['returned_qty'] < 0) | (fact['returned_qty'] > fact['quantity'])).sum())
    add('Q06', 'returned_qty between 0 and quantity sold', 0, bad_ret, bad_ret == 0,
        'a line cannot return more units than it sold')

    bad_disc = int(((fact['discount_pct'] < 0) | (fact['discount_pct'] > MAX_DISCOUNT_PCT)).sum())
    add('Q07', f'discount_pct between 0 and promotion cap {MAX_DISCOUNT_PCT:.2f}', 0, bad_disc, bad_disc == 0,
        'promotion policy cap')

    neg = int((fact['net_sales_amount'] < -1e-9).sum())
    add('Q08', 'net_sales_amount not negative on any line', 0, neg, neg == 0, 'returns cannot exceed the sale')

    baskets = fact.groupby('transaction_id').agg(stores=('store_id', 'nunique'), dates=('date_key', 'nunique'))
    split = int(((baskets['stores'] > 1) | (baskets['dates'] > 1)).sum())
    add('Q09', 'each basket (transaction_id) has one store and one date', 0, split, split == 0,
        'needed for average basket value')

    months = sorted(fact['date_key'].dt.strftime('%Y-%m').unique().tolist())
    missing = [m for m in EXPECTED_MONTHS if m not in months]
    add('Q10', 'all 12 months of 2025 have sales', 12, len(EXPECTED_MONTHS) - len(missing),
        not missing, 'missing: ' + (','.join(missing) if missing else 'none'))

    # KPI recalculation in pandas from line-level components, compared with the SQL aggregate
    py_net = float(((fact['quantity'] - fact['returned_qty']) * fact['unit_price'] * (1 - fact['discount_pct'])).sum())
    sql_net = float(sql_tot['net_sales'])
    add('Q11', 'KPI recalculation: net sales pandas vs SQL (abs diff <= 0.01)', round(sql_net, 2), round(py_net, 2),
        abs(py_net - sql_net) <= MONEY_TOLERANCE, f'diff={abs(py_net - sql_net):.6f}')

    py_cogs = float(((fact['quantity'] - fact['returned_qty']) * fact['unit_cost']).sum())
    py_gm = 100 * (py_net - py_cogs) / py_net if py_net else float('nan')
    sql_gm = float(sql_tot['gm_pct'])
    add('Q12', 'KPI recalculation: gross margin % pandas vs SQL (abs diff <= 0.01 pp)', round(sql_gm, 2),
        round(py_gm, 2), abs(py_gm - sql_gm) <= MONEY_TOLERANCE, f'diff={abs(py_gm - sql_gm):.6f}')
    return results


def main():
    engine = get_engine()
    data = load(engine)
    results = run_checks(*data)
    run_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    df = pd.DataFrame(results)
    df.insert(0, 'run_at', run_at)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    df.to_csv(REPORT, index=False)

    for r in results:
        print(f"{r['status']}  {r['check_id']}  {r['check_name']}  expected={r['expected']}  actual={r['actual']}")
    failed = [r for r in results if r['status'] == 'FAIL']
    print(f'{len(results) - len(failed)} of {len(results)} checks passed. Report: output/data_quality_report.csv')
    if failed:
        print('ERROR: quality gate FAILED on ' + ', '.join(r['check_id'] for r in failed)
              + '. Stop: do not refresh Power BI until fixed.', file=sys.stderr)
        sys.exit(1)
    print('Quality gate passed (exit code 0).')


if __name__ == '__main__':
    main()
