-- 01_raw_load.sql
-- Purpose: create schema raw and load the four synthetic source files UNCHANGED, every column as TEXT.
-- Re-runnable: tables are dropped and recreated, then reloaded with \copy (client-side, no server file access needed).
-- Run from the project root:  psql -d tradelens_retail -f sql/01_raw_load.sql

\set ON_ERROR_STOP on

DROP SCHEMA IF EXISTS reporting CASCADE;   -- downstream objects are rebuilt by scripts 03 and 05
DROP SCHEMA IF EXISTS staging CASCADE;
DROP SCHEMA IF EXISTS raw CASCADE;
CREATE SCHEMA raw;

CREATE TABLE raw.stores (
    store_id      TEXT,
    store_name    TEXT,
    city          TEXT,
    region        TEXT,
    store_format  TEXT,
    open_date     TEXT
);

CREATE TABLE raw.products (
    product_id    TEXT,
    product_name  TEXT,
    category      TEXT,
    unit_cost     TEXT,
    list_price    TEXT
);

CREATE TABLE raw.sales_lines (
    sale_line_id    TEXT,
    transaction_id  TEXT,
    sale_date       TEXT,
    store_id        TEXT,
    product_id      TEXT,
    quantity        TEXT,
    unit_price      TEXT,
    discount_pct    TEXT
);

CREATE TABLE raw.returns (
    return_id      TEXT,
    sale_line_id   TEXT,
    return_date    TEXT,
    return_qty     TEXT,
    return_reason  TEXT
);

\copy raw.stores      FROM 'data/raw/stores.csv'      WITH (FORMAT csv, HEADER true)
\copy raw.products    FROM 'data/raw/products.csv'    WITH (FORMAT csv, HEADER true)
\copy raw.sales_lines FROM 'data/raw/sales_lines.csv' WITH (FORMAT csv, HEADER true)
\copy raw.returns     FROM 'data/raw/returns.csv'     WITH (FORMAT csv, HEADER true)

SELECT 'raw.stores' AS table_name, COUNT(*) AS row_count FROM raw.stores
UNION ALL SELECT 'raw.products', COUNT(*) FROM raw.products
UNION ALL SELECT 'raw.sales_lines', COUNT(*) FROM raw.sales_lines
UNION ALL SELECT 'raw.returns', COUNT(*) FROM raw.returns;
