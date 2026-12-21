# KPI definitions: TradeLens Retail BI

Owner of all KPIs: Merchandising Manager (business owner); definitions maintained by the data team (author).
Source of every KPI: `reporting.fact_sales_line` (SQL), the raw CSV files with rules C1-C4 (Python), `_Measures` (Power BI).
Grain of the source: one row per sale line. Currency: EGP. Period: 2025, months by `sale_date`.

## Line-level building blocks (same formula in SQL, Python and DAX source columns)
| Column | Formula |
|---|---|
| `net_price` | `unit_price * (1 - discount_pct)` |
| `net_sales_amount` | `(quantity - returned_qty) * net_price` |
| `gross_margin_amount` | `(quantity - returned_qty) * (net_price - unit_cost)` |
| `return_margin_lost` | `returned_qty * (net_price - unit_cost)` |

## KPI-1 Net Sales
| Field | Definition |
|---|---|
| Business question | Q1, Q2: how much revenue did we keep after discounts and returns? |
| Formula | `SUM(net_sales_amount)` |
| SQL | `round(SUM(net_sales_amount), 2)` |
| Python | `(net_qty * net_price).sum()` |
| DAX | `Net Sales = SUM ( FactSales[net_sales_amount] )` |
| Grain | sale line, aggregated to any filter |
| Format | `#,0.00` EGP |
| Edge cases | Returns reduce the month of the original sale. A filter with no sale lines shows **blank, not 0**. A fully returned line contributes 0. |

## KPI-2 Gross Margin %
| Field | Definition |
|---|---|
| Business question | Q1, Q2: what share of net sales is margin after product cost? |
| Formula | `SUM(gross_margin_amount) / SUM(net_sales_amount)` |
| SQL | `round(100 * SUM(gross_margin_amount) / NULLIF(SUM(net_sales_amount), 0), 2)` (percent) |
| DAX | `Gross Margin % = DIVIDE ( [Gross Margin], [Net Sales] )` (fraction, formatted `0.00%`) |
| Grain | ratio of sums, never an average of line percentages |
| Format | `0.00%` |
| Edge cases | Net Sales blank or 0 -> **blank** (safe divide). Standard cost assumed constant for 2025. Returned units go back to stock (no cost). SQL/Python give percent, DAX gives a fraction: multiply by 100 before comparing. |

## KPI-3 Return Rate %
| Field | Definition |
|---|---|
| Business question | Q3: what share of the units we sell come back? |
| Formula | `SUM(returned_qty) / SUM(quantity)` (units, not value) |
| SQL | `round(100.0 * SUM(returned_qty) / NULLIF(SUM(quantity), 0), 2)` |
| DAX | `Return Rate % = DIVIDE ( [Units Returned], [Units Sold] )` |
| Grain | sale line |
| Format | `0.00%` |
| Edge cases | Only valid returns count (4 rejected returns excluded, rule C4). Returns counted in the sale month. No units sold -> blank. |

## KPI-4 Average Basket Value
| Field | Definition |
|---|---|
| Business question | Q4: how much net revenue does one basket bring? |
| Formula | `Net Sales / COUNT(DISTINCT transaction_id)` |
| SQL | `round(SUM(net_sales_amount) / NULLIF(COUNT(DISTINCT transaction_id), 0), 2)` |
| DAX | `Avg Basket Value = DIVIDE ( [Net Sales], [Baskets] )` |
| Grain | basket = `transaction_id` (one store, one date: checks R28, Q09) |
| Format | `#,0.00` EGP |
| Edge cases | A basket that was fully returned still counts as a basket (its net sales are 0). Filtered by category, a basket counts in each category it contains, so category values do not add up to the total. No baskets -> blank. |

## KPI-5 Margin Lost to Returns
| Field | Definition |
|---|---|
| Business question | Q3: how much margin did returns give back? |
| Formula | `SUM(returned_qty * (net_price - unit_cost))` |
| DAX | `Margin Lost to Returns = SUM ( FactSales[return_margin_lost] )` |
| Format | `#,0.00` EGP |
| Edge cases | Assumes returned units are resold at standard cost (no write-off). Rejected returns excluded. |

## Supporting counts (reconciled exactly)
| KPI | Formula | DAX |
|---|---|---|
| Baskets | `COUNT(DISTINCT transaction_id)` | `DISTINCTCOUNT ( FactSales[transaction_id] )` |
| Units Sold | `SUM(quantity)` | `SUM ( FactSales[quantity] )` |

## Previous-period measures (Power BI)
| Measure | DAX | Edge case |
|---|---|---|
| Net Sales PM | `CALCULATE ( [Net Sales], DATEADD ( DimDate[date_key], -1, MONTH ) )` | January 2025 has no previous month -> blank |
| Net Sales MoM % | `IF ( NOT ISBLANK ( [Net Sales PM] ), DIVIDE ( [Net Sales] - [Net Sales PM], [Net Sales PM] ) )` | blank, not +100%, when no previous month |
| Gross Margin % Change | `[Gross Margin %] - [Gross Margin % PM]` when PM exists | shown in percentage points |

With all slicers cleared the previous-month measures are meaningless for the whole year, so they appear only in the monthly table, not on a card.

## Tolerance (fixed before reconciliation)
Counts: exact (0). Money and rates: absolute difference <= 0.01 (rates in percent units).
