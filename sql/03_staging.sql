-- 03_staging.sql
-- Purpose: convert the raw text tables into TYPED staging tables with primary keys (FR2).
-- Cleaning rules (each one is logged in docs/validation_log.md):
--   C1 trim every text column; category -> initcap(trim()) so 'fashion ' / ' HOME' map to the allowed list
--   C2 sales_lines: exact duplicate rows (same sale_line_id, same content) are collapsed to one row
--   C3 sales_lines: blank discount_pct -> 0 (no discount captured at the till = no discount)
--   C4 returns: rows whose sale_line_id does not exist, whose return_date is before the sale_date,
--      or whose return_qty exceeds the quantity sold are EXCLUDED and kept in staging.rejected_returns
-- Re-runnable: drops and rebuilds the staging schema.  Run:  psql -d tradelens_retail -f sql/03_staging.sql

\set ON_ERROR_STOP on

DROP SCHEMA IF EXISTS reporting CASCADE;
DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;

-- stores ------------------------------------------------------------------
CREATE TABLE staging.stores (
    store_id      VARCHAR(10)  PRIMARY KEY,
    store_name    VARCHAR(60)  NOT NULL,
    city          VARCHAR(40)  NOT NULL,
    region        VARCHAR(40)  NOT NULL,
    store_format  VARCHAR(20)  NOT NULL,
    open_date     DATE         NOT NULL
);
INSERT INTO staging.stores
SELECT trim(store_id), trim(store_name), trim(city), trim(region), trim(store_format), trim(open_date)::date
FROM raw.stores;

-- products ----------------------------------------------------------------
CREATE TABLE staging.products (
    product_id    VARCHAR(10)    PRIMARY KEY,
    product_name  VARCHAR(60)    NOT NULL,
    category      VARCHAR(30)    NOT NULL,
    unit_cost     NUMERIC(12,2)  NOT NULL CHECK (unit_cost >= 0),
    list_price    NUMERIC(12,2)  NOT NULL CHECK (list_price >= 0)
);
INSERT INTO staging.products
SELECT trim(product_id), trim(product_name), initcap(trim(category)),
       trim(unit_cost)::numeric(12,2), trim(list_price)::numeric(12,2)
FROM raw.products;

-- sales lines -------------------------------------------------------------
CREATE TABLE staging.sales_lines (
    sale_line_id    VARCHAR(12)    PRIMARY KEY,
    transaction_id  VARCHAR(12)    NOT NULL,
    sale_date       DATE           NOT NULL,
    store_id        VARCHAR(10)    NOT NULL REFERENCES staging.stores (store_id),
    product_id      VARCHAR(10)    NOT NULL REFERENCES staging.products (product_id),
    quantity        INTEGER        NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(12,2)  NOT NULL CHECK (unit_price >= 0),
    discount_pct    NUMERIC(5,4)   NOT NULL CHECK (discount_pct BETWEEN 0 AND 1)
);
INSERT INTO staging.sales_lines
SELECT DISTINCT                                   -- C2: exact duplicates collapse to one row
       trim(sale_line_id),
       trim(transaction_id),
       trim(sale_date)::date,
       trim(store_id),
       trim(product_id),
       trim(quantity)::integer,
       trim(unit_price)::numeric(12,2),
       COALESCE(NULLIF(trim(discount_pct), ''), '0')::numeric(5,4)   -- C3
FROM raw.sales_lines;

-- returns -----------------------------------------------------------------
CREATE TABLE staging.returns (
    return_id      VARCHAR(12)  PRIMARY KEY,
    sale_line_id   VARCHAR(12)  NOT NULL REFERENCES staging.sales_lines (sale_line_id),
    return_date    DATE         NOT NULL,
    return_qty     INTEGER      NOT NULL CHECK (return_qty > 0),
    return_reason  VARCHAR(40)  NOT NULL
);

CREATE TABLE staging.rejected_returns (
    return_id      VARCHAR(12)  PRIMARY KEY,
    sale_line_id   VARCHAR(12),
    return_date    DATE,
    return_qty     INTEGER,
    return_reason  VARCHAR(40),
    reject_reason  VARCHAR(60)  NOT NULL
);

WITH typed AS (
    SELECT trim(r.return_id) AS return_id, trim(r.sale_line_id) AS sale_line_id,
           trim(r.return_date)::date AS return_date, trim(r.return_qty)::integer AS return_qty,
           trim(r.return_reason) AS return_reason,
           s.sale_date, s.quantity
    FROM raw.returns r
    LEFT JOIN staging.sales_lines s ON s.sale_line_id = trim(r.sale_line_id)
), judged AS (
    SELECT *,
           CASE WHEN sale_date IS NULL          THEN 'orphan: sale_line_id not in sales_lines'
                WHEN return_date < sale_date    THEN 'return_date before sale_date'
                WHEN return_qty > quantity      THEN 'return_qty greater than quantity sold'
           END AS reject_reason
    FROM typed
), ins_rej AS (
    INSERT INTO staging.rejected_returns
    SELECT return_id, sale_line_id, return_date, return_qty, return_reason, reject_reason
    FROM judged WHERE reject_reason IS NOT NULL
)
INSERT INTO staging.returns
SELECT return_id, sale_line_id, return_date, return_qty, return_reason
FROM judged WHERE reject_reason IS NULL;

SELECT 'staging.stores' AS table_name, COUNT(*) AS row_count FROM staging.stores
UNION ALL SELECT 'staging.products', COUNT(*) FROM staging.products
UNION ALL SELECT 'staging.sales_lines', COUNT(*) FROM staging.sales_lines
UNION ALL SELECT 'staging.returns', COUNT(*) FROM staging.returns
UNION ALL SELECT 'staging.rejected_returns', COUNT(*) FROM staging.rejected_returns;
