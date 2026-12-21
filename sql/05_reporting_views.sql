-- 05_reporting_views.sql
-- Purpose: reporting schema for Power BI and Python: one fact view + three dimension views (star schema, FR4).
-- Declared grain of reporting.fact_sales_line: ONE ROW PER SALE LINE (sale_line_id = one product on one till
-- transaction). Returns are aggregated to the sale line BEFORE the join, so the grain never multiplies.
-- Returns are attributed to the month of the ORIGINAL SALE (sale_date), not the return_date.
-- Money rules (see docs/kpi_definitions.md):
--   gross_amount        = quantity * unit_price
--   discount_amount     = gross_amount * discount_pct
--   sales_amount        = gross_amount - discount_amount                 (before returns)
--   return_amount       = returned_qty * unit_price * (1 - discount_pct) (refund at the price paid)
--   net_sales_amount    = sales_amount - return_amount
--   cogs_amount         = (quantity - returned_qty) * unit_cost          (returned units go back to stock)
--   gross_margin_amount = net_sales_amount - cogs_amount
--   return_margin_lost  = return_amount - returned_qty * unit_cost       (margin given back by returns)
-- Re-runnable.  Run:  psql -d tradelens_retail -f sql/05_reporting_views.sql

\set ON_ERROR_STOP on

DROP SCHEMA IF EXISTS reporting CASCADE;
CREATE SCHEMA reporting;

-- dim_date: one row per calendar day of the reporting year ----------------------------
CREATE VIEW reporting.dim_date AS
SELECT d::date                                   AS date_key,
       EXTRACT(YEAR FROM d)::int                 AS year_number,
       'Q' || EXTRACT(QUARTER FROM d)::int       AS quarter_label,
       EXTRACT(MONTH FROM d)::int                AS month_number,
       to_char(d, 'Mon')                         AS month_name,
       to_char(d, 'YYYY-MM')                     AS year_month,
       date_trunc('month', d)::date              AS month_start,
       EXTRACT(ISODOW FROM d)::int               AS day_of_week_number,
       to_char(d, 'Dy')                          AS day_name,
       (EXTRACT(ISODOW FROM d) IN (5, 6))        AS is_weekend      -- Friday/Saturday weekend
-- Integer day offsets, NOT generate_series(date, date, interval): that returns timestamptz and the
-- daylight-saving change in the server time zone dropped one calendar day (found by check P10 / Q04).
FROM (SELECT DATE '2025-01-01' + i AS d
      FROM generate_series(0, DATE '2025-12-31' - DATE '2025-01-01') AS g(i)) AS days;

-- dim_store: one row per store ---------------------------------------------------------
CREATE VIEW reporting.dim_store AS
SELECT store_id,
       store_name,
       store_id || ' ' || store_name             AS store_label,
       city,
       region,
       store_format,
       CASE WHEN store_format = 'Online' THEN 'Online' ELSE 'Physical' END AS channel,
       open_date
FROM staging.stores;

-- dim_product: one row per product -----------------------------------------------------
CREATE VIEW reporting.dim_product AS
SELECT product_id,
       product_name,
       category,
       unit_cost,
       list_price,
       CASE WHEN list_price < 100 THEN '1 Under 100'
            WHEN list_price < 500 THEN '2 100-499'
            ELSE '3 500 and over' END            AS price_band,
       round((list_price - unit_cost) / NULLIF(list_price, 0), 4) AS list_margin_pct
FROM staging.products;

-- fact_sales_line: one row per sale line -------------------------------------------------
CREATE VIEW reporting.fact_sales_line AS
WITH ret AS (                                     -- aggregate returns to sale-line grain first
    SELECT sale_line_id, SUM(return_qty)::int AS returned_qty, COUNT(*)::int AS return_events
    FROM staging.returns
    GROUP BY sale_line_id
), base AS (
    SELECT s.sale_line_id,
           s.transaction_id,
           s.sale_date                            AS date_key,
           s.store_id,
           s.product_id,
           s.quantity,
           s.unit_price,
           p.unit_cost,
           s.discount_pct,
           COALESCE(r.returned_qty, 0)            AS returned_qty,
           COALESCE(r.return_events, 0)           AS return_events
    FROM staging.sales_lines s
    JOIN staging.products p ON p.product_id = s.product_id
    LEFT JOIN ret r         ON r.sale_line_id = s.sale_line_id
)
SELECT sale_line_id,
       transaction_id,
       date_key,
       store_id,
       product_id,
       quantity,
       returned_qty,
       quantity - returned_qty                                            AS net_qty,
       unit_price,
       unit_cost,
       discount_pct,
       CASE WHEN discount_pct > 0 THEN 1 ELSE 0 END                       AS is_discounted,
       CASE WHEN returned_qty > 0 THEN 1 ELSE 0 END                       AS is_returned,
       quantity * unit_price                                              AS gross_amount,
       quantity * unit_price * discount_pct                               AS discount_amount,
       quantity * unit_price * (1 - discount_pct)                         AS sales_amount,
       returned_qty * unit_price * (1 - discount_pct)                     AS return_amount,
       (quantity - returned_qty) * unit_price * (1 - discount_pct)        AS net_sales_amount,
       (quantity - returned_qty) * unit_cost                              AS cogs_amount,
       (quantity - returned_qty) * (unit_price * (1 - discount_pct) - unit_cost) AS gross_margin_amount,
       returned_qty * (unit_price * (1 - discount_pct) - unit_cost)       AS return_margin_lost
FROM base;

-- reporting.kpi_monthly: SQL-side monthly KPIs used for the dashboard cross-check -------
CREATE VIEW reporting.kpi_monthly AS
SELECT to_char(date_key, 'YYYY-MM')                                       AS year_month,
       COUNT(DISTINCT transaction_id)                                     AS baskets,
       SUM(quantity)                                                      AS units_sold,
       round(SUM(net_sales_amount), 2)                                    AS net_sales,
       round(SUM(gross_margin_amount), 2)                                 AS gross_margin,
       round(100 * SUM(gross_margin_amount) / NULLIF(SUM(net_sales_amount), 0), 2) AS gross_margin_pct,
       round(100.0 * SUM(returned_qty) / NULLIF(SUM(quantity), 0), 2)     AS return_rate_pct,
       round(SUM(net_sales_amount) / NULLIF(COUNT(DISTINCT transaction_id), 0), 2) AS avg_basket_value,
       round(SUM(return_margin_lost), 2)                                  AS return_margin_lost
FROM reporting.fact_sales_line
GROUP BY to_char(date_key, 'YYYY-MM');

SELECT 'reporting.dim_date' AS view_name, COUNT(*) AS row_count FROM reporting.dim_date
UNION ALL SELECT 'reporting.dim_store', COUNT(*) FROM reporting.dim_store
UNION ALL SELECT 'reporting.dim_product', COUNT(*) FROM reporting.dim_product
UNION ALL SELECT 'reporting.fact_sales_line', COUNT(*) FROM reporting.fact_sales_line;
