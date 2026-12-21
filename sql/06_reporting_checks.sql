-- 06_reporting_checks.sql
-- Purpose: prove the reporting views (FR4): totals equal staging, 0 duplicate keys at the declared grain,
-- 0 orphan keys between fact and dimensions.  Read-only.
-- Run:  psql -d tradelens_retail -f sql/06_reporting_checks.sql

\set ON_ERROR_STOP on

WITH checks AS (
    -- totals: fact vs staging
    SELECT 'P01' AS check_id, 'fact rows = staging.sales_lines rows' AS check_name,
           (SELECT COUNT(*) FROM staging.sales_lines)::numeric AS expected,
           (SELECT COUNT(*) FROM reporting.fact_sales_line)::numeric AS actual
    UNION ALL SELECT 'P02', 'fact sum(quantity) = staging sum(quantity)',
           (SELECT SUM(quantity) FROM staging.sales_lines), (SELECT SUM(quantity) FROM reporting.fact_sales_line)
    UNION ALL SELECT 'P03', 'fact sum(returned_qty) = staging.returns sum(return_qty)',
           (SELECT SUM(return_qty) FROM staging.returns), (SELECT SUM(returned_qty) FROM reporting.fact_sales_line)
    UNION ALL SELECT 'P04', 'fact sum(gross_amount) = staging sum(quantity*unit_price)',
           (SELECT SUM(quantity * unit_price) FROM staging.sales_lines), (SELECT SUM(gross_amount) FROM reporting.fact_sales_line)
    UNION ALL SELECT 'P05', 'net_sales + return_amount = sales_amount (rows that break it)',
           0, (SELECT COUNT(*) FROM reporting.fact_sales_line WHERE net_sales_amount + return_amount <> sales_amount)
    -- duplicate keys at the declared grain
    UNION ALL SELECT 'P06', 'duplicate sale_line_id in fact', 0,
           (SELECT COUNT(*) - COUNT(DISTINCT sale_line_id) FROM reporting.fact_sales_line)
    UNION ALL SELECT 'P07', 'duplicate date_key in dim_date', 0,
           (SELECT COUNT(*) - COUNT(DISTINCT date_key) FROM reporting.dim_date)
    UNION ALL SELECT 'P08', 'duplicate store_id in dim_store', 0,
           (SELECT COUNT(*) - COUNT(DISTINCT store_id) FROM reporting.dim_store)
    UNION ALL SELECT 'P09', 'duplicate product_id in dim_product', 0,
           (SELECT COUNT(*) - COUNT(DISTINCT product_id) FROM reporting.dim_product)
    -- orphan keys
    UNION ALL SELECT 'P10', 'fact date_key not in dim_date', 0,
           (SELECT COUNT(*) FROM reporting.fact_sales_line f WHERE NOT EXISTS
               (SELECT 1 FROM reporting.dim_date d WHERE d.date_key = f.date_key))
    UNION ALL SELECT 'P11', 'fact store_id not in dim_store', 0,
           (SELECT COUNT(*) FROM reporting.fact_sales_line f WHERE NOT EXISTS
               (SELECT 1 FROM reporting.dim_store d WHERE d.store_id = f.store_id))
    UNION ALL SELECT 'P12', 'fact product_id not in dim_product', 0,
           (SELECT COUNT(*) FROM reporting.fact_sales_line f WHERE NOT EXISTS
               (SELECT 1 FROM reporting.dim_product d WHERE d.product_id = f.product_id))
    -- monthly view adds up to the total
    UNION ALL SELECT 'P13', 'sum of kpi_monthly.baskets = distinct transactions in fact',
           (SELECT COUNT(DISTINCT transaction_id) FROM reporting.fact_sales_line),
           (SELECT SUM(baskets) FROM reporting.kpi_monthly)
    UNION ALL SELECT 'P14', 'months in kpi_monthly', 12, (SELECT COUNT(*) FROM reporting.kpi_monthly)
)
SELECT check_id, check_name, expected, actual,
       CASE WHEN expected = actual THEN 'PASS' ELSE 'FAIL' END AS status
FROM checks
ORDER BY check_id;
