-- 04_raw_to_staging_recon.sql
-- Purpose: reconcile raw and staging row counts AND one numeric total per table, explaining every difference.
-- Expected: difference = rows removed by a documented rule (duplicates collapsed, returns rejected).
-- Read-only.  Run:  psql -d tradelens_retail -f sql/04_raw_to_staging_recon.sql

\set ON_ERROR_STOP on

WITH recon AS (
    SELECT 'stores' AS table_name,
           (SELECT COUNT(*) FROM raw.stores) AS raw_rows,
           (SELECT COUNT(*) FROM staging.stores) AS staging_rows,
           0::bigint AS documented_removed,
           'row count only' AS numeric_total_name,
           NULL::numeric AS raw_total, NULL::numeric AS staging_total, NULL::numeric AS documented_total_diff
    UNION ALL
    SELECT 'products',
           (SELECT COUNT(*) FROM raw.products), (SELECT COUNT(*) FROM staging.products), 0,
           'sum(list_price)',
           (SELECT SUM(trim(list_price)::numeric) FROM raw.products),
           (SELECT SUM(list_price) FROM staging.products), 0
    UNION ALL
    SELECT 'sales_lines',
           (SELECT COUNT(*) FROM raw.sales_lines), (SELECT COUNT(*) FROM staging.sales_lines),
           (SELECT COUNT(*) - COUNT(DISTINCT sale_line_id) FROM raw.sales_lines),          -- C2 duplicates
           'sum(quantity)',
           (SELECT SUM(trim(quantity)::numeric) FROM raw.sales_lines),
           (SELECT SUM(quantity) FROM staging.sales_lines),
           (SELECT SUM(q) FROM (SELECT trim(quantity)::numeric AS q,
                                       ROW_NUMBER() OVER (PARTITION BY sale_line_id) AS rn
                                FROM raw.sales_lines) d WHERE rn > 1)                       -- qty on duplicate rows
    UNION ALL
    SELECT 'returns',
           (SELECT COUNT(*) FROM raw.returns), (SELECT COUNT(*) FROM staging.returns),
           (SELECT COUNT(*) FROM staging.rejected_returns),                                 -- C4 rejected
           'sum(return_qty)',
           (SELECT SUM(trim(return_qty)::numeric) FROM raw.returns),
           (SELECT SUM(return_qty) FROM staging.returns),
           (SELECT SUM(return_qty) FROM staging.rejected_returns)
)
SELECT table_name, raw_rows, staging_rows, raw_rows - staging_rows AS rows_removed, documented_removed,
       numeric_total_name, raw_total, staging_total, raw_total - staging_total AS total_diff, documented_total_diff,
       CASE WHEN raw_rows - staging_rows = documented_removed
             AND COALESCE(raw_total - staging_total, 0) = COALESCE(documented_total_diff, 0)
            THEN 'PASS' ELSE 'FAIL' END AS status
FROM recon;
