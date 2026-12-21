# python_kpis.py
# Purpose: INDEPENDENT KPI calculation for reconciliation (FR9). Starts from the RAW CSV files in data/raw/
# and applies the documented cleaning rules itself (C1-C4, docs/validation_log.md). It never reads the
# database, so a wrong SQL view cannot make Python agree by accident.
# Writes recon/python_kpis.csv in the same long format as recon/sql_kpis.csv (scope, kpi, value).
# Run from the project root:  python checks/python_kpis.py

import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw')
OUT = os.path.join(ROOT, 'recon', 'python_kpis.csv')
TEST_MONTH = '2025-06'

# read everything as text, exactly like the raw schema
sales = pd.read_csv(os.path.join(RAW, 'sales_lines.csv'), dtype=str, keep_default_na=False)
returns = pd.read_csv(os.path.join(RAW, 'returns.csv'), dtype=str, keep_default_na=False)
products = pd.read_csv(os.path.join(RAW, 'products.csv'), dtype=str, keep_default_na=False)

# C1 trim text
for df in (sales, returns, products):
    for c in df.columns:
        df[c] = df[c].str.strip()

# C2 exact duplicate sales lines collapse to one row
sales = sales.drop_duplicates()
assert sales['sale_line_id'].is_unique, 'duplicate sale_line_id with different content - rule C2 does not cover it'

# C3 blank discount -> 0 ; type conversion
sales['discount_pct'] = sales['discount_pct'].replace('', '0').astype(float)
sales['quantity'] = sales['quantity'].astype(int)
sales['unit_price'] = sales['unit_price'].astype(float)
sales['sale_date'] = pd.to_datetime(sales['sale_date'], format='%Y-%m-%d')
products['unit_cost'] = products['unit_cost'].astype(float)

# C4 returns: drop orphans, return_date before sale_date, return_qty above quantity sold
returns['return_qty'] = returns['return_qty'].astype(int)
returns['return_date'] = pd.to_datetime(returns['return_date'], format='%Y-%m-%d')
r = returns.merge(sales[['sale_line_id', 'sale_date', 'quantity']], on='sale_line_id', how='left')
valid = r['sale_date'].notna() & (r['return_date'] >= r['sale_date']) & (r['return_qty'] <= r['quantity'])
print(f'returns: {len(returns)} raw, {int((~valid).sum())} excluded by rule C4, {int(valid.sum())} kept')
ret_by_line = r[valid].groupby('sale_line_id', as_index=False)['return_qty'].sum()

# line-level amounts (same formulas as reporting.fact_sales_line)
f = sales.merge(products[['product_id', 'unit_cost']], on='product_id', how='left') \
         .merge(ret_by_line, on='sale_line_id', how='left')
f['returned_qty'] = f['return_qty'].fillna(0).astype(int)
f['net_qty'] = f['quantity'] - f['returned_qty']
f['net_price'] = f['unit_price'] * (1 - f['discount_pct'])
f['net_sales'] = f['net_qty'] * f['net_price']
f['gross_margin'] = f['net_qty'] * (f['net_price'] - f['unit_cost'])
f['return_margin_lost'] = f['returned_qty'] * (f['net_price'] - f['unit_cost'])
f['year_month'] = f['sale_date'].dt.strftime('%Y-%m')


def kpis(d):
    net = d['net_sales'].sum()
    baskets = d['transaction_id'].nunique()
    units = d['quantity'].sum()
    return [
        ('baskets', baskets),
        ('units_sold', int(units)),
        ('net_sales', round(net, 2)),
        ('gross_margin_pct', round(100 * d['gross_margin'].sum() / net, 2) if net else None),
        ('return_rate_pct', round(100 * d['returned_qty'].sum() / units, 2) if units else None),
        ('avg_basket_value', round(net / baskets, 2) if baskets else None),
        ('return_margin_lost', round(d['return_margin_lost'].sum(), 2)),
    ]


rows = [('overall', k, v) for k, v in kpis(f)] + \
       [(TEST_MONTH, k, v) for k, v in kpis(f[f['year_month'] == TEST_MONTH])]
out = pd.DataFrame(rows, columns=['scope', 'kpi', 'value'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
out.to_csv(OUT, index=False)
print(out.to_string(index=False))
print(f'Written: recon/python_kpis.csv ({len(f)} sale lines after cleaning)')
