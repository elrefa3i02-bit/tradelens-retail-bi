-- 07_recon_sql_kpis.sql
-- Purpose: calculate the reconciliation KPIs from the REPORTING views for the overall period and the
-- test month 2025-06, and write them to recon/sql_kpis.csv (long format: scope, kpi, value).
-- Units: rates are PERCENT with 2 decimals (e.g. 31.25), money in EGP with 2 decimals, counts as integers.
-- Run from the project root:  psql -d tradelens_retail -f sql/07_recon_sql_kpis.sql

\set ON_ERROR_STOP on

CREATE TEMP VIEW sql_kpis AS
WITH scoped AS (
    SELECT 'overall' AS scope, f.* FROM reporting.fact_sales_line f
    UNION ALL
    SELECT '2025-06', f.* FROM reporting.fact_sales_line f WHERE to_char(f.date_key, 'YYYY-MM') = '2025-06'
), agg AS (
    SELECT scope,
           COUNT(DISTINCT transaction_id)::numeric                                     AS baskets,
           SUM(quantity)::numeric                                                      AS units_sold,
           round(SUM(net_sales_amount), 2)                                             AS net_sales,
           round(100 * SUM(gross_margin_amount) / NULLIF(SUM(net_sales_amount), 0), 2) AS gross_margin_pct,
           round(100.0 * SUM(returned_qty) / NULLIF(SUM(quantity), 0), 2)              AS return_rate_pct,
           round(SUM(net_sales_amount) / NULLIF(COUNT(DISTINCT transaction_id), 0), 2) AS avg_basket_value,
           round(SUM(return_margin_lost), 2)                                           AS return_margin_lost
    FROM scoped
    GROUP BY scope
)
SELECT scope, kpi, value
FROM agg
CROSS JOIN LATERAL (VALUES
    (1, 'baskets', baskets),
    (2, 'units_sold', units_sold),
    (3, 'net_sales', net_sales),
    (4, 'gross_margin_pct', gross_margin_pct),
    (5, 'return_rate_pct', return_rate_pct),
    (6, 'avg_basket_value', avg_basket_value),
    (7, 'return_margin_lost', return_margin_lost)
) AS k(sort_order, kpi, value)
ORDER BY scope DESC, sort_order;

SELECT * FROM sql_kpis;
\copy (SELECT * FROM sql_kpis) TO 'recon/sql_kpis.csv' WITH (FORMAT csv, HEADER true)

-- monthly KPIs, used to test every DAX measure for every month (recon/powerbi_monthly_measure_tests.csv)
\copy (SELECT year_month, baskets, units_sold, net_sales, gross_margin, gross_margin_pct, return_rate_pct, avg_basket_value, return_margin_lost FROM reporting.kpi_monthly ORDER BY year_month) TO 'recon/sql_kpi_monthly.csv' WITH (FORMAT csv, HEADER true)
