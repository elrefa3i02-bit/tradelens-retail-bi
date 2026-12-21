# Case study: Why TradeLens Retail's sales grew but its margin did not

*This is a portfolio project built on synthetic, anonymized data. TradeLens Retail is a fictional company and the figures describe no real business.*
Author: Youssef Elrefaie

## The situation
TradeLens Retail has seven stores in four Egyptian cities and one online shop, and it sells 48 products in six categories.
In 2025 the managers saw sales rising but profit falling behind. The figures came from different spreadsheets that did not
agree, so no one trusted them enough to act.

The Merchandising Manager asked four questions:
1. Which stores and categories earn the most?
2. Do sales and margin move together?
3. Which categories lose the most margin to returns?
4. Where are baskets smallest?

## What I did
- **Built one trusted source.** I loaded the till sales, returns, product and store files into a PostgreSQL database in three layers (raw, cleaned, reporting).
- **Checked the data before using it.** I wrote 28 data checks. They found 4 duplicated sales lines, 15 lines with no discount entered, 3 products with untidy category names and 4 returns that could not be valid. Each fix is written down.
- **Added an automatic gate.** A Python script runs 12 quality checks after every rebuild and stops the process if one fails. I tested it by breaking a rule on purpose: it stopped as expected.
- **Built a one-page Power BI dashboard.** It has six headline figures, a monthly trend, margin lost by category, margin by store, and filters for month, region and category.
- **Proved the numbers.** SQL, Python and Power BI calculated seven key figures separately, for the full year and for June 2025. All 42 comparisons agreed exactly, and so did 96 monthly checks.

## What I found
2025 at a glance:

| Figure | Value |
|---|---|
| Net sales | EGP 3,499,301.95 |
| Gross margin | 34.64% |
| Units returned | 6.36% |
| Average basket | EGP 1,222.68 |
| Margin given back through returns | EGP 121,830.64 |

These are associations in the data. None of them has been tested as a cause.

### Finding 1: Sales grew in the second half, but margin fell
- **Observation:** Net sales were 11.7% higher in July-December (EGP 1,846,080) than in January-June (EGP 1,653,222). Gross margin fell from 35.55% to 33.82%.
- **Evidence:** Discounts given rose from 4.94% to 8.03% of gross sales over the same period. Monthly margin went from 37.62% in January to 31.82% in November, the month with the highest sales (EGP 348,971).
- **So what:** Part of the second-half growth came with deeper discounts. More sales did not bring the same share of profit.
- **Recommendation:** Review the November and Q4 promotions line by line, and set a margin floor for each promotion before it is approved.

### Finding 2: Deep discounts earn about half the margin of full-price sales
- **Observation:** Lines sold at a 20% discount or more earned a 20.48% gross margin. Full-price lines earned 39.09%.
- **Evidence:** There were 829 lines with a discount of 20% or more. Their return rate was also higher: 7.36%, against 5.92% for full-price lines.
- **So what:** The deepest discounts cost margin twice, once through the lower price and again through more returns.
- **Recommendation:** Limit 20%+ discounts to slow-moving stock, and test whether a 10-15% discount sells almost as many units.

### Finding 3: Fashion and Electronics cause most of the margin lost to returns
- **Observation:** Fashion lost EGP 67,579 to returns, which is 55.5% of all margin lost. Its return rate is 16.79%. Electronics lost EGP 21,402 (17.6%), with a 10.51% return rate.
- **Evidence:**
  - Fashion has the highest margin of any category, 49.68%, so every return costs a lot.
  - 52.3% of Fashion returns give the reason "Wrong size".
  - 41.4% of Electronics returns give the reason "Defective".
- **So what:** These are two different problems. Fashion's is about fit and size information. Electronics' is about product quality.
- **Recommendation:**
  - Fashion: add size guides and fitting advice, and track the return rate for 3 months.
  - Electronics: share defect returns by product with suppliers and ask for credits on the worst items.

### Finding 4: The online store has the smallest baskets and the most returns
- **Observation:**
  - The online store's average basket was EGP 1,094.63, against EGP 1,247.07 in physical stores.
  - Its return rate was 9.15%, against 5.83% in physical stores.
- **Evidence:** Online discounts were 8.11% of gross sales, above the company average of 6.59%. Its gross margin was 33.81%, against 34.78% in physical stores. Among physical stores, the Tanta outlet had the lowest margin, 32.87%.
- **So what:** Online sales bring in less per basket and give more back. The return policy and the discount level both matter more there.
- **Recommendation:** Test a minimum order value for free delivery or a bundle offer online. Show size and specification details more clearly on product pages.

## What I recommend
| Priority | Action | Measure to watch in the dashboard |
|---|---|---|
| 1 | Margin floor on promotions; cap 20%+ discounts | Gross Margin %, Gross Margin % Change by month |
| 2 | Fashion size guides; Electronics supplier defect review | Return Rate % and Margin Lost to Returns by category |
| 3 | Online basket test (minimum order or bundles) | Avg Basket Value with the online region selected |

## What I learned
- **Checks find real errors.** The date table first missed one day because of a daylight-saving time change. Only the "no orphan rows" check caught it. Without that check, one day of sales would have disappeared from the monthly figures.
- **Write the tolerance before comparing.** Deciding "counts must match exactly, money within one cent" before running the comparison made the result a real test.
- **AI helps most when every output is checked.** I used an AI assistant for drafting. Its first date table was wrong, and I rejected a dashboard card it suggested. The AI workflow log records both.
