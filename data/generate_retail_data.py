# generate_retail_data.py
# Purpose: deterministically generate the SYNTHETIC source files for TradeLens Retail BI (Brief B).
# Output (data/raw/): stores.csv, products.csv, sales_lines.csv, returns.csv
# No real customers, staff, suppliers or accounts. Store names are invented location labels.
# Deliberate quality issues are injected on purpose so the validation layer has something to catch:
#   - 4 exact duplicate sales lines (same sale_line_id)            -> removed in staging
#   - 15 blank discount_pct values                                  -> treated as 0 in staging
#   - 3 products with untidy category text (case / spaces)          -> trimmed + Initcap in staging
#   - 2 returns pointing at a sale_line_id that does not exist      -> excluded in staging
#   - 2 returns dated before the sale date                          -> excluded in staging
# Re-run:  python data/generate_retail_data.py   (same seed -> identical files)

import csv
import os
import random
from datetime import date, timedelta

SEED = 2025
rng = random.Random(SEED)
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'raw')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- stores
STORES = [
    # store_id, store_name, city, region, store_format, open_date, traffic weight
    ('ST01', 'Nasr City Mall', 'Cairo', 'Greater Cairo', 'Mall', '2019-03-01', 1.30),
    ('ST02', 'Maadi High Street', 'Cairo', 'Greater Cairo', 'High Street', '2020-06-15', 1.00),
    ('ST03', 'Dokki High Street', 'Giza', 'Greater Cairo', 'High Street', '2021-01-10', 0.85),
    ('ST04', 'Smouha Mall', 'Alexandria', 'North Coast', 'Mall', '2019-09-20', 1.15),
    ('ST05', 'Alexandria Downtown', 'Alexandria', 'North Coast', 'High Street', '2022-02-01', 0.75),
    ('ST06', 'Mansoura Center', 'Mansoura', 'Delta', 'High Street', '2021-07-05', 0.70),
    ('ST07', 'Tanta Outlet', 'Tanta', 'Delta', 'Outlet', '2023-04-12', 0.60),
    ('ST08', 'Online Store', 'Online', 'National', 'Online', '2020-01-01', 1.25),
]

# ---------------------------------------------------------------- products
# category -> (cost ratio of list price, price range, base return probability, max qty)
CATS = {
    'Electronics': (0.78, (350, 2400), 0.09, 2),
    'Fashion':     (0.46, (120, 900), 0.15, 3),
    'Home':        (0.55, (60, 750), 0.05, 3),
    'Beauty':      (0.50, (40, 380), 0.035, 4),
    'Grocery':     (0.80, (15, 140), 0.01, 6),
    'Sports':      (0.58, (90, 1100), 0.06, 3),
}
NAMES = {
    'Electronics': ['Wireless Earbuds', 'Smart Watch', 'Bluetooth Speaker', 'Power Bank', 'Phone Charger', 'Tablet 10in', 'Gaming Mouse', 'USB-C Hub'],
    'Fashion':     ['Denim Jeans', 'Cotton T-Shirt', 'Winter Jacket', 'Running Sneakers', 'Leather Belt', 'Summer Dress', 'Hoodie', 'Formal Shirt'],
    'Home':        ['Towel Set', 'Cookware Pan', 'Bed Sheet Set', 'Table Lamp', 'Water Bottle', 'Storage Box', 'Wall Clock', 'Cushion Cover'],
    'Beauty':      ['Face Cream', 'Shampoo 400ml', 'Perfume 50ml', 'Lip Balm', 'Hair Dryer', 'Body Lotion', 'Sunscreen', 'Nail Kit'],
    'Grocery':     ['Coffee Pack', 'Olive Oil 1L', 'Basmati Rice 5kg', 'Green Tea', 'Dark Chocolate', 'Honey Jar', 'Mixed Nuts', 'Pasta Pack'],
    'Sports':      ['Yoga Mat', 'Dumbbell Pair', 'Football', 'Tennis Racket', 'Cycling Helmet', 'Gym Bag', 'Resistance Bands', 'Water Flask'],
}
products = []
pid = 0
for cat, (cost_ratio, (lo, hi), _, _) in CATS.items():
    for name in NAMES[cat]:
        pid += 1
        price = round(rng.uniform(lo, hi) / 5) * 5 - 0.01
        cost = round(price * cost_ratio * rng.uniform(0.94, 1.06), 2)
        products.append({'product_id': f'P{pid:03d}', 'product_name': name, 'category': cat,
                         'unit_cost': f'{cost:.2f}', 'list_price': f'{price:.2f}'})
# untidy category text on purpose (3 products)
products[9]['category'] = 'fashion '
products[18]['category'] = ' HOME'
products[44]['category'] = 'Sports  '
prod_by_id = {p['product_id']: p for p in products}
prod_cat = {p['product_id']: p['category'].strip().title() for p in products}

# ---------------------------------------------------------------- sales lines
# Volume grows through 2025 while discounts deepen -> sales up, margin under pressure.
lines = []
tx = 0
line_no = 0
store_ids = [s[0] for s in STORES]
store_w = [s[6] for s in STORES]
cat_w = {'Electronics': 0.16, 'Fashion': 0.22, 'Home': 0.16, 'Beauty': 0.14, 'Grocery': 0.18, 'Sports': 0.14}
pids_by_cat = {c: [p['product_id'] for p in products if prod_cat[p['product_id']] == c] for c in CATS}
for month in range(1, 13):
    baskets = int(190 + month * 7 + rng.randint(-8, 8))
    if month in (11, 12):
        baskets += 25  # year-end season
    first = date(2025, month, 1)
    last = (date(2025, month + 1, 1) if month < 12 else date(2026, 1, 1)) - timedelta(days=1)
    for _ in range(baskets):
        tx += 1
        tx_id = f'TX{tx:05d}'
        d = first + timedelta(days=rng.randint(0, (last - first).days))
        store = rng.choices(store_ids, weights=store_w)[0]
        n_lines = rng.choices([1, 2, 3], weights=[0.55, 0.32, 0.13])[0]
        promo_p = 0.18 + 0.035 * month + (0.10 if store == 'ST08' else 0)
        for _ in range(n_lines):
            line_no += 1
            cat = rng.choices(list(cat_w), weights=list(cat_w.values()))[0]
            p = rng.choice(pids_by_cat[cat])
            qty = rng.randint(1, CATS[cat][3])
            price = float(prod_by_id[p]['list_price'])
            if rng.random() < promo_p:
                disc = rng.choices([0.05, 0.10, 0.15, 0.20, 0.25, 0.30],
                                   weights=[3, 4, 3, 2 + month * 0.25, 1 + month * 0.25, month * 0.15])[0]
            else:
                disc = 0.0
            lines.append({'sale_line_id': f'SL{line_no:06d}', 'transaction_id': tx_id,
                          'sale_date': d.isoformat(), 'store_id': store, 'product_id': p,
                          'quantity': str(qty), 'unit_price': f'{price:.2f}',
                          'discount_pct': f'{disc:.2f}'})

# blank discount on 15 rows that have no discount (blank means "not captured" = 0)
no_disc = [l for l in lines if l['discount_pct'] == '0.00']
for l in rng.sample(no_disc, 15):
    l['discount_pct'] = ''

# ---------------------------------------------------------------- returns
returns = []
rid = 0
REASONS = {
    'Fashion': ['Wrong size', 'Wrong size', 'Changed mind', 'Not as described'],
    'Electronics': ['Defective', 'Defective', 'Not as described', 'Changed mind'],
}
DEFAULT_REASONS = ['Changed mind', 'Damaged in delivery', 'Not as described', 'Defective']
for l in lines:
    cat = prod_cat[l['product_id']]
    p = CATS[cat][2]
    month = int(l['sale_date'][5:7])
    p *= 1 + month * 0.03                     # returns creep up over the year
    if l['store_id'] == 'ST08':
        p *= 1.7                              # online returns are more frequent
    if l['discount_pct'] not in ('', '0.00') and float(l['discount_pct']) >= 0.20:
        p *= 1.3                              # deep-discount items come back more often
    if rng.random() < p:
        rid += 1
        qty = int(l['quantity'])
        rq = rng.randint(1, qty)
        rd = date.fromisoformat(l['sale_date']) + timedelta(days=rng.randint(1, 28))
        reason = rng.choice(REASONS.get(cat, DEFAULT_REASONS))
        returns.append({'return_id': f'RT{rid:05d}', 'sale_line_id': l['sale_line_id'],
                        'return_date': rd.isoformat(), 'return_qty': str(rq), 'return_reason': reason})

# invalid returns on purpose
for bad in ('SL999901', 'SL999902'):                       # orphan sale lines
    rid += 1
    returns.append({'return_id': f'RT{rid:05d}', 'sale_line_id': bad, 'return_date': '2025-08-14',
                    'return_qty': '1', 'return_reason': 'Changed mind'})
for l in rng.sample([l for l in lines if l['sale_date'] > '2025-03-01'
                     and l['sale_line_id'] not in {r['sale_line_id'] for r in returns}], 2):
    rid += 1                                               # return dated before the sale
    rd = date.fromisoformat(l['sale_date']) - timedelta(days=5)
    returns.append({'return_id': f'RT{rid:05d}', 'sale_line_id': l['sale_line_id'], 'return_date': rd.isoformat(),
                    'return_qty': '1', 'return_reason': 'Not as described'})

# 4 exact duplicate sales lines appended (double export from the till system)
dups = [dict(l) for l in rng.sample(lines, 4)]
lines_out = lines + dups
rng.shuffle(lines_out)


def write(name, rows, cols):
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows(rows)


write('stores.csv', [dict(zip(['store_id', 'store_name', 'city', 'region', 'store_format', 'open_date'], s[:6]))
                     for s in STORES], ['store_id', 'store_name', 'city', 'region', 'store_format', 'open_date'])
write('products.csv', products, ['product_id', 'product_name', 'category', 'unit_cost', 'list_price'])
write('sales_lines.csv', lines_out, ['sale_line_id', 'transaction_id', 'sale_date', 'store_id', 'product_id',
                                     'quantity', 'unit_price', 'discount_pct'])
write('returns.csv', returns, ['return_id', 'sale_line_id', 'return_date', 'return_qty', 'return_reason'])
print(f'stores={len(STORES)} products={len(products)} sales_lines={len(lines_out)} '
      f'(unique {len(lines)}) returns={len(returns)} transactions={tx}')
