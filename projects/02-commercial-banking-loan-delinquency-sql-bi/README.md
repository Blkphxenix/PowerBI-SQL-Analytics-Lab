# Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning BI

> **Language:** **English** | [Español](./README.es.md)

![Track](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/T--SQL-LAG()%20%7C%20NTILE()%20%7C%20CTEs-336791?style=flat)
![ETL](https://img.shields.io/badge/Power%20Query-M%20Loader-181717?style=flat)
![Sample](https://img.shields.io/badge/sample-1%2C224%20simulated%20snapshots%20%7C%204%20dimensions-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated dataset (`seed = 20261228` in [`verify_bi_model.py`](./verify_bi_model.py)) designed to simulate a commercial banking loan portfolio in a controlled environment for practicing periodic snapshot Star Schema modeling, T-SQL window-function roll-rate matrices, Power Query (`M`) hygiene, and IFRS 9 Expected Credit Loss (`ECL`) reconciliation in DAX. Synthetic figures are not presented as actual bank records.

## Problem Context

Commercial credit risk teams must monitor early delinquency roll-rates, origination vintage deterioration, and Expected Credit Loss (`ECL = PD × LGD × EAD`) provisioning before non-accrual defaults (`90+ DPD`) erode net interest income. This case builds a **periodic snapshot Star Schema** (`4` conformed dimensions and `1` monthly snapshot fact table spanning **1,224 loan-month snapshots across 180 commercial loans** from `2025-10` to `2026-09`), paired with **T-SQL window queries**, a parameterized **Power Query (`M`)** ingestion script, and a **DAX measure library** to reconcile `PAR 30 %`, `PAR 90 %`, `30-to-60` roll-rates, IFRS 9 stage provisions, and branch risk-adjusted net profit.

---

## Star Schema Architecture & DAX Semantic Layer

```text
dim_date (365 days)             ──┐
dim_branch (8 branches)         ──┤
dim_borrower_segment (5 tiers)  ──┼──► fact_loan_monthly_snapshots (1,224 snapshots)
dim_loan_product (5 products)   ──┘    [Grain: 1 active loan per month-end snapshot]
```

- **Referential Integrity (`0` orphan keys):** Surrogate integer keys (`date_key`, `branch_key`, `segment_key`, `product_key`) enforce `1:*` single-direction relationships into `fact_loan_monthly_snapshots` ([`sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql)).
- **Highlighted SQL & DAX Logic ([`sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql), [`dax/kpi_measures.dax`](./dax/kpi_measures.dax)):**
  - **Semi-Additive Snapshot Exposure:** `Total EAD $` and `Expected Credit Loss $` filter to `MAX('fact_loan_monthly_snapshots'[date_key])` so multi-month selections return point-in-time exposure rather than summing balances across months.
  - **Delinquency Transition Matrix (`LAG` vs. `EOMONTH`):** SQL uses `LAG(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY year_month_int)`, reconciled 1:1 with DAX `Roll-Rate 30-to-60 %` via `EOMONTH(CurrDate, -1)` and `REMOVEFILTERS`.
  - **IFRS 9 ECL Provisioning:** `SUMX('fact_loan_monthly_snapshots', ROUND(ead_usd * pd_12m * lgd_rate, 2))` evaluated at the latest snapshot (`$2,208,087.63`).
  - **Risk-Adjusted Yield %:** `DIVIDE(12 * [Risk-Adjusted Net Income $], [Cumulative Exposure Months $])`, deducting funding cost (`4.85%` annualized) and monthly amortized ECL charges, with Stage 3 (`90+ Default`) placed on non-accrual (`$0` interest).

---

## Quantitative Results (Simulated Scenario — SQL & DAX Reconciled)

### 1. Latest Portfolio Snapshot (`2026-09`) & 12-Month Risk-Adjusted Economics

Across the `180` active commercial loans in the `2026-09` simulated closing snapshot, total Exposure at Default (`EAD`) reached **`$49,718,728.60`**, with **`$5,592,822.07`** in `PAR 30+` (**`11.25%`**) and **`$3,012,683.52`** in `PAR 90+` non-accrual (**`6.06%`**). Total IFRS 9 Expected Credit Loss (`ECL`) provision stood at **`$2,208,087.63`** (**`4.44%`** portfolio coverage), concentrated **`54.02%`** in Stage 3 (`$1,192,883.51`), **`24.13%`** in Stage 2 (`$532,820.99`), and **`21.85%`** in Stage 1 (`$482,383.13`). Over the 12-month window (`1,224` loan-months), **`$3,315,769.48`** in interest income (**`11.25%`** gross yield) minus **`$1,429,352.59`** in funding costs and **`$725,959.25`** in ECL charges yielded **`$1,160,457.64`** in risk-adjusted net income (**`3.94%`** annualized risk-adjusted yield).

### 2. Delinquency Transition Matrix (`LAG` Roll-Rates & Cures, `n = 1,044` Transitions)

| Month `t-1` Bucket | Total Prior Obs | To `Current` | To `30 DPD` | To `60 DPD` | To `90+ Default` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Current`** | `957` | **`95.30%`** (`912`) | `4.70%` (`45`) | `0.00%` (`0`) | `0.00%` (`0`) |
| **`30 DPD`** | `52` | **`38.46%`** (`20` Cure) | `26.92%` (`14`) | **`34.62%`** (`18` Roll) | `0.00%` (`0`) |
| **`60 DPD`** | `19` | `0.00%` (`0`) | `5.26%` (`1` Cure) | `26.32%` (`5`) | **`68.42%`** (`13` Roll) |
| **`90+ Default`** | `16` | `0.00%` (`0`) | `0.00%` (`0`) | `12.50%` (`2` Restruct.) | **`87.50%`** (`14` Persist) |

- Once a facility reaches `60 DPD`, **`68.42%`** of observations roll into `90+ Default` in the next month (`68.68%` weighted by EAD), whereas early intervention at `30 DPD` recovers **`38.46%`** back to `Current` (`42.13%` by EAD).

### 3. Origination Vintage Curve Divergence (`MOB`)

- Underwriting loosening modeled in `2026-Q1` and `2026-Q2` accelerated early delinquency: at `MOB 5`, **`2026-Q2`** reached **`25.39%` `PAR 30+`** (`15.37%` `PAR 90+`, `10.00%` ECL coverage) compared to **`9.32%` `PAR 30+`** (`1.04%` `PAR 90+`) for the **`2025-Q4`** baseline vintage at the same seasoning age.
- Similarly, **`2026-Q1`** hit **`13.63%` `PAR 30+`** at `MOB 6` and **`25.30%`** at `MOB 8` (`17.04%` `PAR 90+`), outpacing `2025-Q4` (`4.70%` at `MOB 6`, `10.34%` at `MOB 8`).

### 4. Borrower Segment Credit Quality (`dim_borrower_segment`)

| Segment (`segment_code`) | Risk Tier | Latest EAD (`Share`) | `PAR 30 %` | `PAR 90 %` | ECL (`Coverage`) | Gross Yield | Risk-Adj. Yield |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`SEG-AGRI` Agribusiness and Export** | `Near_Prime` | `$9,723,259.41` (`19.56%`) | `4.76%` | `2.44%` | `$168,221.76` (`1.73%`) | `11.69%` | **`5.47%`** |
| **`SEG-CORP` Mid-Market Corporate** | `Prime` | **`$16,427,649.15`** (`33.04%`) | `5.46%` | `5.46%` | `$430,162.18` (`2.62%`) | `10.33%` | **`4.42%`** |
| **`SEG-CRE` Commercial Real Estate** | `Standard` | `$13,080,598.42` (`26.31%`) | `13.84%` | `7.10%` | `$550,637.51` (`4.21%`) | `10.80%` | `3.86%` |
| **`SEG-SME` SME Working Capital** | `Watchlist` | `$7,314,845.85` (`14.71%`) | `19.85%` | `8.23%` | **`$622,586.02`** (`8.51%`) | `12.66%` | `2.30%` |
| **`SEG-TRD` Trade and Fleet Operators** | `Subprime` | `$3,172,375.77` (`6.38%`) | **`30.62%`** | **`10.95%`** | `$436,480.16` (**`13.76%`**) | **`13.78%`** | **`0.56%`** |

- **`Trade and Fleet Operators`** carries the highest contractual gross yield (**`13.78%`**) yet produces the lowest risk-adjusted return (**`0.56%`**, `$9,563.54` 12M risk-adjusted income) after **`13.76%`** ECL coverage and non-accrual drag; together with **`SME Working Capital`**, these two segments represent `21.09%` of EAD while consuming **`47.96%`** (`$1,059,066.18`) of total ECL reserves.

### 5. Branch Risk-Adjusted Net Profit Quartiles (`NTILE(4)`)

| Branch (`branch_code`) | Tier (`Region`) | Latest EAD | `PAR 30 %` | `PAR 90 %` | Risk-Adj. Yield | 12M Ops Cost | Risk-Adj. Net Profit (`Q`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`BRN-01` SDQ Corporate Tower Hub** | `Corporate_Hub` (`Metro`) | **`$10,920,273.43`** | `7.02%` | `5.10%` | **`5.06%`** | `$138,000` | **`+$189,959.13` (`Q1`)** |
| **`BRN-06` Punta Cana Hospitality Center** | `Commercial_Center` (`East`) | `$7,223,295.16` | `8.72%` | `2.52%` | `4.34%` | `$88,800` | **`+$96,130.66` (`Q1`)** |
| **`BRN-08` Puerto Plata Port Desk** | `Regional_Desk` (`North`) | `$4,365,364.73` | `12.53%` | `0.00%` | `4.60%` | `$58,800` | `+$81,643.31` (`Q2`) |
| **`BRN-05` La Vega Agro-Credit Desk** | `Regional_Desk` (`North`) | `$4,099,568.33` | **`3.98%`** | `0.00%` | `4.79%` | `$57,600` | `+$72,034.23` (`Q2`) |
| **`BRN-03` Naco Mid-Market Desk** | `Commercial_Center` (`Metro`) | `$4,812,513.54` | `18.76%` | `3.68%` | `4.59%` | `$100,800` | `+$29,594.55` (`Q3`) |
| **`BRN-02` Piantini Commercial Center** | `Commercial_Center` (`Metro`) | `$7,642,361.33` | `11.17%` | `9.51%` | `3.46%` | `$110,400` | `+$23,372.93` (`Q3`) |
| **`BRN-04` Santiago Cibao Hub** | `Corporate_Hub` (`North`) | `$7,465,808.57` | `6.42%` | `6.42%` | `2.97%` | `$117,600` | `+$11,701.75` (`Q4`) |
| **`BRN-07` San Pedro Trade Desk** | `Regional_Desk` (`East`) | `$3,189,543.51` | **`39.20%`** | **`27.92%`** | **`-0.84%`** | `$62,400` | **`-$78,378.92` (`Q4`)** |

- Consolidated branch risk-adjusted profit after `$734,400.00` in 12-month operating overhead closed at **`$426,057.64`**, dragged down by **`BRN-07` San Pedro Trade Desk** (`39.20%` `PAR 30+`, `27.92%` `PAR 90+`, `-$78,378.92` loss).

---

## Executive Dashboard Previews

![Delinquency Roll-Rate Transition Matrix and Vintage PAR 30+ Curves](./plots/01_delinquency_roll_rates_and_vintage_par.png)

![Borrower Segment Risk-Adjusted Yield and Branch Profit Quartiles](./plots/02_ecl_provisioning_and_branch_yield.png)

---

## Technical Challenges Encountered & How I Fixed Them

1. **Semi-additive snapshot aggregation (`EAD` and `ECL` inflation across months):** Summing `ead_usd` directly across `1,224` monthly snapshots inflated total exposure to `$354.59M` (`12` months of overlapping balances) instead of the true `$49.72M` closing portfolio. Resolved in SQL by isolating `MAX(date_key)` in a `LatestMonth` CTE for balance-sheet metrics while keeping a separate `FlowTotals` CTE for 12-month interest/funding/ECL income, and in DAX by anchoring balance measures to `CALCULATE(..., 'dim_date'[date_key] = MAX('fact_loan_monthly_snapshots'[date_key]))`.
2. **Row-level rounding drift in `SUMX` ECL reconciliation:** Comparing stored `SUM(ecl_provision_usd)` (rounded per loan to 2 decimals) against unrounded `SUMX(..., ead_usd * pd_12m * lgd_rate)` produced a small multi-row rounding gap across `180` loans during automated verification. Wrapping the per-row product in `ROUND(..., 2)` inside DAX `Expected Credit Loss $` aligned SQL and DAX to exact penny parity (`$2,208,087.63`).
3. **Pure Star Schema roll-rates in DAX without pre-computed lag columns:** SQL computes `LAG(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY year_month_int)` directly, whereas DAX lacks a native `LAG` window over non-date partitions. Implemented `Roll-Rate 30-to-60 %` and `Roll-Rate 60-to-90+ %` using `EOMONTH(RELATED('dim_date'[full_date]), -1)` inside `CALCULATE(..., REMOVEFILTERS('fact_loan_monthly_snapshots'), REMOVEFILTERS('dim_date'))`, reconciling exactly to `34.62%` and `68.42%`.

---

## Operational Recommendations

1. **Tighten underwriting gates on `SEG-TRD` and `SEG-SME` unsecured/revolving facilities:** Require minimum collateral coverage (`LGD <= 0.45`) or personal/corporate guarantees on `Trade and Fleet` and `SME Working Capital` renewals, targeting a reduction in `PAR 30+` from `30.62%`/`19.85%` toward `<10%` to restore risk-adjusted yield above the `3.94%` portfolio average.
2. **Trigger automated collections outreach at `15–30 DPD` and remediate `BRN-07`:** Because `38.46%` of `30 DPD` loans cure while `68.42%` of `60 DPD` loans fall into `90+ Default`, shifting RM collections SLAs forward to `30 DPD`—and freezing new `PRD-UNSC` originations at **`BRN-07` San Pedro Trade Desk** (`27.92%` `PAR 90+`, `-$78,378.92` net loss)—prevents Stage 3 non-accrual migration.

---

## Power BI Desktop Setup & SQL Verification

- **Star Schema CSVs:** [`./data/`](./data/) (`dim_date.csv`, `dim_branch.csv`, `dim_borrower_segment.csv`, `dim_loan_product.csv`, `fact_loan_monthly_snapshots.csv`)
- **T-SQL DDL & Analytical Queries:** [`./sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql), [`./sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql)
- **Power Query (`M`) Loader:** [`./powerquery/load_star_schema.pq`](./powerquery/load_star_schema.pq) (set `SourceFolder` parameter to `./data`)
- **DAX Measure Library:** [`./dax/kpi_measures.dax`](./dax/kpi_measures.dax)

```bash
python projects/02-commercial-banking-loan-delinquency-sql-bi/verify_bi_model.py
```

**Verified Reproducible Console Output:**

```json
{
  "total_snapshots": 1224,
  "distinct_loans_originated": 180,
  "latest_active_loans": 180,
  "latest_total_ead_usd": 49718728.6,
  "latest_par_30_balance_usd": 5592822.07,
  "latest_par_30_pct": 11.25,
  "latest_par_90_balance_usd": 3012683.52,
  "latest_par_90_pct": 6.06,
  "latest_total_ecl_usd": 2208087.63,
  "latest_ecl_coverage_pct": 4.44,
  "latest_stage1_ecl_usd": 482383.13,
  "latest_stage2_ecl_usd": 532820.99,
  "latest_stage3_ecl_usd": 1192883.51,
  "interest_income_12m_usd": 3315769.48,
  "funding_cost_12m_usd": 1429352.59,
  "ecl_charge_12m_usd": 725959.25,
  "risk_adjusted_net_income_12m_usd": 1160457.64,
  "annualized_gross_yield_pct": 11.25,
  "annualized_risk_adjusted_yield_pct": 3.94
}
{
  "dax_latest_ead_usd": 49718728.6,
  "dax_par_30_pct": 11.25,
  "dax_par_90_pct": 6.06,
  "dax_ecl_usd": 2208087.63,
  "dax_risk_adjusted_yield_pct": 3.94,
  "roll_rate_30_to_60_pct": 34.62,
  "roll_rate_60_to_90_pct": 68.42,
  "cure_rate_30_to_current_pct": 38.46
}
Total Branch Risk-Adjusted Profit ($): 426057.64
```
