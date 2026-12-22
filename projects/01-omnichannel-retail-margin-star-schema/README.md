# Omnichannel Retail Margin, Promo Erosion & Store Performance BI

> **Language:** **English** | [Español](./README.es.md)

![Track](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/T--SQL-CTEs%20%7C%20Window%20Functions-336791?style=flat)
![ETL](https://img.shields.io/badge/Power%20Query-M%20Loader-181717?style=flat)
![Sample](https://img.shields.io/badge/sample-1%2C080%20simulated%20lines%20%7C%205%20dimensions-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated dataset (`seed = 20261221` in [`verify_bi_model.py`](./verify_bi_model.py)) designed to simulate omnichannel retail operations in a controlled environment for practicing Star Schema design, T-SQL window functions, Power Query (`M`), and DAX measure reconciliation. Synthetic figures are not presented as actual company records.

## Problem Context

Omnichannel retail operators combining physical stores (`In-Store POS`, `BOPIS`), owned e-commerce (`Direct Web & App`), and `3P Marketplace` channels frequently suffer hidden profitability erosion when top-line sales growth is chased through stacked discount codes and commission-heavy marketplaces. This case engineers an end-to-end **Star Schema** (`5` conformed dimensions and `1` order-line fact table spanning **1,080 order lines / 829 orders** from `2026-04-01` to `2026-09-30`), paired with **T-SQL reconciliation queries**, a parameterized **Power Query (`M`)** ingestion script, and a **DAX measure library** to isolate promotional unit-margin erosion, channel fulfillment drag, and store operating profit after allocated rent.

---

## Star Schema Architecture & DAX Semantic Layer

```text
dim_date (183 days)          ──┐
dim_store (8 nodes)          ──┤
dim_product (16 SKUs)        ──┼──► fact_retail_sales (1,080 order lines)
dim_channel (4 channels)     ──┤    [Grain: 1 completed order line item]
dim_promotion (5 mechanics)  ──┘
```

- **Referential Integrity (`0` orphan keys):** Surrogate integer keys (`date_key`, `store_key`, `product_key`, `channel_key`, `promo_key`) enforce `1:*` single-direction relationships into `fact_retail_sales` ([`sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql)).
- **Highlighted DAX Measures ([`dax/kpi_measures.dax`](./dax/kpi_measures.dax)):**
  - `Contribution Margin % = DIVIDE([Contribution Margin $], [Net Sales $])`
  - `Full-Price Baseline CM per Unit $ = CALCULATE([CM per Unit $], REMOVEFILTERS('dim_promotion'), 'dim_promotion'[promo_code] = "PRM-NONE")`
  - `Promo Unit Margin Erosion $` — `SUMX` iterator comparing realized unit contribution margin on discounted mechanics against the full-price baseline (`$91.89/unit`).
  - `Store Operating Profit $ = [Contribution Margin $] - [Allocated Store Rent $]` (dynamically scaled by visible `DISTINCTCOUNT('dim_date'[year_month])`).

---

## Quantitative Results (SQL & DAX Reconciled)

### 1. Executive Gross-to-Net Waterfall (`n = 1,080` lines | `2,137` units)

Out of **`$462,598.00`** in gross list sales, promotional markdowns deducted **`$67,132.20`** (**`14.51%`** realized discount depth) and customer returns deducted **`$29,959.70`** (`8.89%` line return rate), yielding **`$365,506.10`** in net sales. After **`$215,468.17`** in net COGS (**`$150,037.93`** gross margin, **`41.05%`**) and **`$25,718.23`** in variable channel fulfillment fees, network contribution margin reached **`$124,319.70`** (**`34.01%`**). Deducting **`$98,700.00`** in 6-month store rent leaves **`$25,619.70`** in consolidated operating profit.

### 2. Promotional Mechanic Margin Erosion (`dim_promotion`)

| Promo Code & Mechanic | Lines (`Units`) | Gross Sales | Realized Depth | Net Sales | Contrib. Margin (`%`) | CM / Unit | Unit Margin Erosion vs. Baseline |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PRM-NONE` Full-Price Everyday** | `423` (`797`) | `$172,692.00` | `0.00%` | `$165,221.00` | **`$73,239.21` (`44.33%`)** | **`$91.89`** | `$0.00` *(Baseline)* |
| **`PRM-VIP10` Loyalty Tier 10%** | `168` (`311`) | `$70,198.00` | `10.38%` | `$57,783.86` | `$20,900.85` (`36.17%`) | `$67.21` | `$7,678.06` |
| **`PRM-BND15` Workspace Bundle 15%** | `180` (`378`) | `$81,861.00` | `15.34%` | `$66,543.88` | `$22,846.31` (`34.33%`) | `$60.44` | `$11,889.48` |
| **`PRM-FLS30` Flash Clearance 30%** | `187` (`399`) | `$82,505.00` | `30.35%` | `$49,681.38` | `$7,697.90` (`15.49%`) | `$19.29` | **`$28,967.65`** |
| **`PRM-CPN40` Stacked Influencer 40%** | `122` (`252`) | `$55,342.00` | `40.20%` | `$26,275.98` | **`-$364.57` (`-1.39%`)** | **`-$1.45`** | **`$23,521.76`** |

- Deep markdowns (`PRM-FLS30` + `PRM-CPN40`) account for **`72.84%`** (`$52,489.41` of `$72,056.95`) of total unit margin erosion relative to full-price sales; `Stacked Influencer 40%` destroys value on every unit sold (**`-$1.45/unit`** net contribution).

### 3. Channel Unit Economics (`dim_channel`)

| Channel | Lines (`Units`) | Net Sales (`Share`) | Return Rate | Fulfillment Cost | Contrib. Margin | CM (`%`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CHN-BOPIS` Buy Online Pick Up In-Store** | `186` (`383`) | `$66,595.43` (`18.22%`) | **`4.30%`** | `$2,255.48` | `$27,089.06` | **`40.68%`** |
| **`CHN-POS` In-Store POS** | `430` (`827`) | **`$153,233.31`** (`41.92%`) | `5.35%` | `$2,698.59` | **`$61,757.46`** | **`40.30%`** |
| **`CHN-WEB` Direct Web & App** | `284` (`569`) | `$95,646.59` (`26.17%`) | `8.10%` | `$8,430.45` | `$31,493.26` | `32.93%` |
| **`CHN-MKT` 3P Marketplace** | `180` (`358`) | `$50,030.77` (`13.69%`) | **`23.33%`** | **`$12,333.71`** | **`$3,979.92`** | **`7.95%`** |

- **`3P Marketplace`** generates `13.69%` of net revenue yet contributes just **`3.20%`** (`$3,979.92`) of network contribution margin due to an `18.50%` commission fee (`47.96%` of total fulfillment costs) compounded by a **`23.33%`** return rate (**5.43×** `BOPIS`).

### 4. Store Operating Profit Quartiles (`NTILE(4)`) & SKU Pareto (`SUM OVER`)

| Store (`store_code`) | Format (`Region`) | Net Sales | Sales / SqFt | Discount Depth | Contrib. Margin (`%`) | 6M Rent | Operating Profit (`Quartile`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`STR-04` Santiago Cibao Hub** | `Flagship` (`North`) | `$60,255.05` | `$10.21` | `13.97%` | `$21,969.83` (`36.46%`) | `$12,300` | **`+$9,669.83` (`Q1`)** |
| **`STR-02` SDQ BlueMall Anchor** | `Mall_Anchor` (`Metro`) | `$57,398.26` | `$10.63` | **`10.47%`** | `$22,667.10` (**`39.49%`**) | `$14,100` | **`+$8,567.10` (`Q1`)** |
| **`STR-01` SDQ Agora Flagship** | `Flagship` (`Metro`) | **`$66,928.46`** | `$9.84` | `14.07%` | **`$23,874.68`** (`35.67%`) | `$15,900` | `+$7,974.68` (`Q2`) |
| **`STR-06` San Isidro E-Fulfillment** | `Dark_Store` (`Metro`) | `$56,302.52` | `$7.51` | `14.13%` | `$16,647.57` (`29.57%`) | `$10,500` | `+$6,147.57` (`Q2`) |
| **`STR-05` Punta Cana Resort Plaza** | `Mall_Anchor` (`East`) | `$46,271.91` | `$9.64` | `12.85%` | `$16,378.29` (`35.40%`) | `$12,600` | `+$3,778.29` (`Q3`) |
| **`STR-03` Piantini Urban Express** | `Urban_Express` (`Metro`) | `$33,800.83` | **`$13.00`** | `14.41%` | `$11,444.21` (`33.86%`) | `$8,700` | `+$2,744.21` (`Q3`) |
| **`STR-07` La Romana Coastal Outlet** | `Urban_Express` (`East`) | `$20,587.01` | `$6.06` | `21.82%` | `$6,091.44` (`29.59%`) | `$11,700` | **`-$5,608.56` (`Q4`)** |
| **`STR-08` Puerto Plata Harbor Mall** | `Mall_Anchor` (`North`) | `$23,962.06` | `$5.21` | **`21.83%`** | `$5,246.58` (**`21.90%`**) | `$12,900` | **`-$7,653.42` (`Q4`)** |

- **ABC SKU Concentration:** Out of `16` SKUs, **`5` Class A products** (`SKU-102`, `SKU-101`, `SKU-105`, `SKU-104`, `SKU-103`) deliver **`68.86%`** (`$85,608.11`) of total contribution margin (`5` Class B = `20.99%`; `6` Class C = `10.15%`).
- **Monthly Trajectory:** Revenue peaked in `2026-07` at **`$72,160.97`** (`+32.75%` MoM, `$25,660.67` CM at `13.20%` discount depth), before heavy late-Q3 discounting (`16.29%–16.85%` depth in August–September) compressed CM% from `35.56%` down to `31.65%–33.90%`.

---

## Executive Dashboard Previews

![Promotional Margin Erosion and Channel Contribution Margins](./plots/01_promo_erosion_and_channel_margins.png)

![Store Operating Profit Quartiles and Monthly Margin Trend](./plots/02_store_profit_quartiles_and_monthly_trend.png)

---

## Technical Challenges Encountered & How I Fixed Them

1. **Multi-month store rent allocation fan-out:** Joining monthly store rent (`dim_store[monthly_rent_usd]`) directly onto the order-line fact table (`1,080` rows) over-counted fixed rent every time a store logged multiple orders in the same month. Fixed in both SQL (cross-joining `COUNT(DISTINCT year_month)` inside a store-grain CTE before subtracting rent) and DAX (`SUMX(VALUES('dim_store'[store_key]), MAX('dim_store'[monthly_rent_usd]) * DISTINCTCOUNT('dim_date'[year_month]))`).
2. **Weighted vs. simple-average discount depth:** Taking a plain `AVERAGE` of promo depth rates understated the dollar impact of `30%–40%` promotions on higher-ticket `Workspace` items (`$320–$540`). Switching to `DIVIDE([Promo Discount $], [Gross Sales $])` aligned the SQL and DAX figures at `14.51%`.
3. **SQLite vs. T-SQL `ORDER BY` alias scope:** During automated SQLite verification of Query 2, `ORDER BY a.contribution_margin_pct` failed because `contribution_margin_pct` was defined in the outer `SELECT` list while the CTE exposed `cm_pct`. Referencing `a.cm_pct` made the query run identically in both SQL Server and SQLite.

---

## Operational Recommendations

1. **Eliminate coupon stacking (`PRM-CPN40`) and restrict `3P Marketplace` assortment:** Enforce promo-engine mutual exclusion preventing influencer codes above `20%` off and remove low-margin SKUs from `CHN-MKT` (`7.95%` CM%), steering digital traffic toward **`BOPIS`** (`40.68%` CM%) and owned web (`32.93%` CM%).
2. **Turnaround plan for `Q4` deficit stores (`STR-07` & `STR-08`, `-$13,261.98` combined loss):** Cap local markdown authority at `15%` (down from `21.8%` realized depth) and convert excess `STR-08` backroom space into regional `BOPIS` pickup lockers to raise sales density above the `$8.50/sqft` break-even threshold.

---

## Power BI Desktop Setup & SQL Verification

- **Star Schema CSVs:** [`./data/`](./data/) (`dim_date.csv`, `dim_store.csv`, `dim_product.csv`, `dim_channel.csv`, `dim_promotion.csv`, `fact_retail_sales.csv`)
- **T-SQL DDL & Analytical Queries:** [`./sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql), [`./sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql)
- **Power Query (`M`) Loader:** [`./powerquery/load_star_schema.pq`](./powerquery/load_star_schema.pq) (set `SourceFolder` parameter to `./data`)
- **DAX Measure Library:** [`./dax/kpi_measures.dax`](./dax/kpi_measures.dax)

```bash
python projects/01-omnichannel-retail-margin-star-schema/verify_bi_model.py
```

**Verified Reproducible Console Output:**

```json
{
  "order_lines": 1080,
  "distinct_orders": 829,
  "total_units": 2137,
  "gross_sales_usd": 462598.0,
  "promo_discount_usd": 67132.2,
  "discount_depth_pct": 14.51,
  "return_refund_usd": 29959.7,
  "line_return_rate_pct": 8.89,
  "net_sales_usd": 365506.1,
  "cogs_usd": 215468.17,
  "gross_margin_usd": 150037.93,
  "gross_margin_pct": 41.05,
  "fulfillment_cost_usd": 25718.23,
  "contribution_margin_usd": 124319.7,
  "contribution_margin_pct": 34.01
}
Total Promo Unit Margin Erosion ($): 72056.95
Total Store Operating Profit ($): 25619.7
```
