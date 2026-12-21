# Data plan: how the synthetic data was generated

AMIT provided no dataset for Brief B (the course download contains the telecom ChurnLens files, which this project does not use),
so the data was created for this project. **All of it is synthetic.** No real customer, employee, supplier or account data is used.

## Generator
`data/generate_retail_data.py` (Python standard library only, random seed **2025**, so every run gives identical files).
Re-create the files with `python data/generate_retail_data.py`.

| File | Rows | Columns |
|---|---:|---|
| `data/raw/stores.csv` | 8 | store_id, store_name, city, region, store_format, open_date |
| `data/raw/products.csv` | 48 | product_id, product_name, category, unit_cost, list_price |
| `data/raw/sales_lines.csv` | 4,532 | sale_line_id, transaction_id, sale_date, store_id, product_id, quantity, unit_price, discount_pct |
| `data/raw/returns.csv` | 446 | return_id, sale_line_id, return_date, return_qty, return_reason |

## Generation rules (what shapes the data)
- 2,862 baskets across 2025; baskets per month grow from about 200 to about 300 (year-end season), 1-3 lines per basket.
- 6 categories with different standard cost ratios (Electronics and Grocery low margin, Fashion and Beauty high margin).
- Probability of a promotion and the depth of discount rise through the year; the online store discounts more.
- Return probability depends on category (Fashion highest), rises slowly through the year, is higher online and on deep discounts.
- Store names are invented location labels (for example "Maadi High Street"), not real businesses.

## Deliberate quality issues (so the checks have something to catch)
| Issue | Rows | Caught by | Rule |
|---|---:|---|---|
| Exact duplicate sales lines (double export) | 4 | R07 | C2 collapse to one row |
| Blank `discount_pct` | 15 | R11 | C3 blank = 0 |
| Untidy category text (`fashion `, ` HOME`, `Sports  `) | 3 | R14 | C1 trim + initcap |
| Return for a sale line that does not exist | 2 | R24 | C4 exclude |
| Return dated before the sale | 2 | R25 | C4 exclude |

Because the data is generated, findings describe **this synthetic company**, not real retail performance.
