-- 02_raw_validation.sql
-- Purpose: read-only validation checks on the RAW layer (FR3). Every check returns expected, actual and PASS/FLAG.
-- "FLAG" means a known, documented issue that the staging rules in 03_staging.sql handle (see docs/validation_log.md).
-- Expected row counts = data rows in each CSV file (file lines minus header), counted outside the database.
-- Re-runnable, changes nothing.  Run:  psql -d tradelens_retail -f sql/02_raw_validation.sql

\set ON_ERROR_STOP on

WITH checks AS (
    -- R01-R04 row count against the source file
    SELECT 'R01' AS check_id, 'row count raw.stores = file rows' AS check_name, 8::bigint AS expected,
           (SELECT COUNT(*) FROM raw.stores) AS actual
    UNION ALL SELECT 'R02', 'row count raw.products = file rows', 48, (SELECT COUNT(*) FROM raw.products)
    UNION ALL SELECT 'R03', 'row count raw.sales_lines = file rows', 4532, (SELECT COUNT(*) FROM raw.sales_lines)
    UNION ALL SELECT 'R04', 'row count raw.returns = file rows', 446, (SELECT COUNT(*) FROM raw.returns)

    -- R05-R08 duplicate keys
    UNION ALL SELECT 'R05', 'duplicate store_id', 0,
        (SELECT COUNT(*) FROM (SELECT store_id FROM raw.stores GROUP BY store_id HAVING COUNT(*) > 1) d)
    UNION ALL SELECT 'R06', 'duplicate product_id', 0,
        (SELECT COUNT(*) FROM (SELECT product_id FROM raw.products GROUP BY product_id HAVING COUNT(*) > 1) d)
    UNION ALL SELECT 'R07', 'duplicate sale_line_id (extra rows)', 0,
        (SELECT COUNT(*) - COUNT(DISTINCT sale_line_id) FROM raw.sales_lines)
    UNION ALL SELECT 'R08', 'duplicate sale_line_id with DIFFERENT content', 0,
        (SELECT COUNT(*) FROM (SELECT sale_line_id FROM (SELECT DISTINCT * FROM raw.sales_lines) x
                               GROUP BY sale_line_id HAVING COUNT(*) > 1) d)
    UNION ALL SELECT 'R09', 'duplicate return_id', 0,
        (SELECT COUNT(*) - COUNT(DISTINCT return_id) FROM raw.returns)

    -- R10-R13 blank or missing values in required columns
    UNION ALL SELECT 'R10', 'blank required value in sales_lines (all columns except discount_pct)', 0,
        (SELECT COUNT(*) FROM raw.sales_lines
          WHERE COALESCE(trim(sale_line_id),'') = '' OR COALESCE(trim(transaction_id),'') = ''
             OR COALESCE(trim(sale_date),'') = '' OR COALESCE(trim(store_id),'') = ''
             OR COALESCE(trim(product_id),'') = '' OR COALESCE(trim(quantity),'') = ''
             OR COALESCE(trim(unit_price),'') = '')
    UNION ALL SELECT 'R11', 'blank discount_pct in sales_lines', 0,
        (SELECT COUNT(*) FROM raw.sales_lines WHERE COALESCE(trim(discount_pct),'') = '')
    UNION ALL SELECT 'R12', 'blank required value in products/stores', 0,
        (SELECT COUNT(*) FROM raw.products
          WHERE COALESCE(trim(product_id),'') = '' OR COALESCE(trim(category),'') = ''
             OR COALESCE(trim(unit_cost),'') = '' OR COALESCE(trim(list_price),'') = '')
      + (SELECT COUNT(*) FROM raw.stores WHERE COALESCE(trim(store_id),'') = '' OR COALESCE(trim(region),'') = '')
    UNION ALL SELECT 'R13', 'blank required value in returns', 0,
        (SELECT COUNT(*) FROM raw.returns
          WHERE COALESCE(trim(return_id),'') = '' OR COALESCE(trim(sale_line_id),'') = ''
             OR COALESCE(trim(return_date),'') = '' OR COALESCE(trim(return_qty),'') = '')

    -- R14-R16 allowed values
    UNION ALL SELECT 'R14', 'category not in allowed list (exact text)', 0,
        (SELECT COUNT(*) FROM raw.products
          WHERE category NOT IN ('Electronics','Fashion','Home','Beauty','Grocery','Sports'))
    UNION ALL SELECT 'R15', 'category not in allowed list after trim + initcap', 0,
        (SELECT COUNT(*) FROM raw.products
          WHERE initcap(trim(category)) NOT IN ('Electronics','Fashion','Home','Beauty','Grocery','Sports'))
    UNION ALL SELECT 'R16', 'store_format not in allowed list', 0,
        (SELECT COUNT(*) FROM raw.stores WHERE store_format NOT IN ('Mall','High Street','Outlet','Online'))
    UNION ALL SELECT 'R17', 'return_reason not in allowed list', 0,
        (SELECT COUNT(*) FROM raw.returns WHERE return_reason NOT IN
            ('Wrong size','Defective','Changed mind','Not as described','Damaged in delivery'))

    -- R18-R21 numeric and date format
    UNION ALL SELECT 'R18', 'quantity / return_qty not a positive integer', 0,
        (SELECT COUNT(*) FROM raw.sales_lines WHERE trim(quantity) !~ '^[1-9][0-9]*$')
      + (SELECT COUNT(*) FROM raw.returns WHERE trim(return_qty) !~ '^[1-9][0-9]*$')
    UNION ALL SELECT 'R19', 'price / cost / discount not a decimal number', 0,
        (SELECT COUNT(*) FROM raw.sales_lines
          WHERE trim(unit_price) !~ '^[0-9]+(\.[0-9]{1,2})?$'
             OR (COALESCE(trim(discount_pct),'') <> '' AND trim(discount_pct) !~ '^0(\.[0-9]{1,4})?$|^1(\.0+)?$'))
      + (SELECT COUNT(*) FROM raw.products
          WHERE trim(unit_cost) !~ '^[0-9]+(\.[0-9]{1,2})?$' OR trim(list_price) !~ '^[0-9]+(\.[0-9]{1,2})?$')
    UNION ALL SELECT 'R20', 'date not in YYYY-MM-DD format', 0,
        (SELECT COUNT(*) FROM raw.sales_lines WHERE trim(sale_date) !~ '^\d{4}-\d{2}-\d{2}$')
      + (SELECT COUNT(*) FROM raw.returns WHERE trim(return_date) !~ '^\d{4}-\d{2}-\d{2}$')
      + (SELECT COUNT(*) FROM raw.stores WHERE trim(open_date) !~ '^\d{4}-\d{2}-\d{2}$')
    UNION ALL SELECT 'R21', 'sale_date outside reporting year 2025', 0,
        (SELECT COUNT(*) FROM raw.sales_lines WHERE trim(sale_date) NOT BETWEEN '2025-01-01' AND '2025-12-31')

    -- R22-R27 retail-specific checks (reference integrity, date order, business rules)
    UNION ALL SELECT 'R22', 'sales line store_id missing from stores', 0,
        (SELECT COUNT(*) FROM raw.sales_lines s WHERE NOT EXISTS
            (SELECT 1 FROM raw.stores t WHERE trim(t.store_id) = trim(s.store_id)))
    UNION ALL SELECT 'R23', 'sales line product_id missing from products', 0,
        (SELECT COUNT(*) FROM raw.sales_lines s WHERE NOT EXISTS
            (SELECT 1 FROM raw.products p WHERE trim(p.product_id) = trim(s.product_id)))
    UNION ALL SELECT 'R24', 'return sale_line_id missing from sales_lines (orphan return)', 0,
        (SELECT COUNT(*) FROM raw.returns r WHERE NOT EXISTS
            (SELECT 1 FROM raw.sales_lines s WHERE trim(s.sale_line_id) = trim(r.sale_line_id)))
    UNION ALL SELECT 'R25', 'return_date earlier than sale_date', 0,
        (SELECT COUNT(*) FROM raw.returns r
           JOIN (SELECT DISTINCT trim(sale_line_id) AS sale_line_id, trim(sale_date) AS sale_date FROM raw.sales_lines) s
             ON s.sale_line_id = trim(r.sale_line_id)
          WHERE trim(r.return_date)::date < s.sale_date::date)
    UNION ALL SELECT 'R26', 'return_qty greater than quantity sold on the line', 0,
        (SELECT COUNT(*) FROM raw.returns r
           JOIN (SELECT DISTINCT trim(sale_line_id) AS sale_line_id, trim(quantity)::int AS quantity FROM raw.sales_lines) s
             ON s.sale_line_id = trim(r.sale_line_id)
          WHERE trim(r.return_qty)::int > s.quantity)
    UNION ALL SELECT 'R27', 'unit_cost greater than list_price (negative margin product)', 0,
        (SELECT COUNT(*) FROM raw.products WHERE trim(unit_cost)::numeric > trim(list_price)::numeric)
    UNION ALL SELECT 'R28', 'one transaction spread over more than one store or date', 0,
        (SELECT COUNT(*) FROM (SELECT transaction_id FROM (SELECT DISTINCT transaction_id, store_id, sale_date FROM raw.sales_lines) x
                               GROUP BY transaction_id HAVING COUNT(*) > 1) d)
)
SELECT check_id, check_name, expected, actual,
       CASE WHEN actual = expected THEN 'PASS' ELSE 'FLAG' END AS status
FROM checks
ORDER BY check_id;
