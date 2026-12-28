# Power BI & Analytical SQL Practice Lab

> **Language:** **English** | [Español](./README.es.md)

![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Hands-on **Business Intelligence, Dimensional Modeling (*Star Schema*), `DAX`, Power Query (`M`), and `T-SQL`** repository built by **Julián E. De La Cruz (`@Blkphxenix`)**, Data Analytics & Data Science graduate (**ITLA**).

This repository contains end-to-end dimensional modeling and analytical SQL exercises. Each case study uses a **controlled, seed-reproducible synthetic dataset** designed to simulate realistic business operations and reconcile every KPI across `T-SQL`, `Power Query (M)`, and `DAX` (synthetic data is not presented as actual company records).

---

## 1. Completed Case Studies — [`projects/`](./projects/)

| # | Case Study | Domain | Artifacts Included | Simulated Scenario Takeaway |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **[Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.md)** | `Retail & E-Commerce` | `T-SQL DDL & Window Queries` · `6 Star Schema CSVs` · `Power Query .pq` · `DAX .dax` | Simulated `1,080`-line retail model (`34.01%` CM on `$365.5K` net sales): modeled how stacked `30%–40%` promos drive `72.84%` of unit margin erosion and `3P Marketplace` fees compress CM to `7.95%` vs `40.68%` on `BOPIS`. |
| **02** | **[Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning](./projects/02-commercial-banking-loan-delinquency-sql-bi/README.md)** | `Commercial Banking` | `T-SQL DDL & LAG() Queries` · `5 Snapshot CSVs` · `Power Query .pq` · `DAX .dax` | Simulated `1,224`-snapshot commercial credit model (`$49.72M` EAD across `180` loans): reconciled `11.25%` `PAR 30+`, `6.06%` `PAR 90+`, `$2.21M` IFRS 9 `ECL`, `34.62%` `30-to-60` / `68.42%` `60-to-90+` roll-rates, and `3.94%` risk-adjusted yield (`0.56%` on `Trade & Fleet`). |
| **03** | **[Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement](./projects/03-hospital-inpatient-capacity-claims-bi/README.md)** | `Healthcare Ops & RCM` | `T-SQL DDL & LEAD() Queries` · `5 Star Schema CSVs` · `Power Query .pq` · `DAX .dax` | Simulated `1,320`-discharge inpatient model (`77.37%` bed occupancy across `23` beds; `96.12%` in `Internal Medicine`): reconciled `4.92` vs. `4.19d` `ALOS` (`$2.75M` uncompensated excess LOS cost), `7.05%` 30-day readmissions (`LEAD()`), `39.09%` net reimbursement ratio, and `+$1.02M` (`6.95%`) contribution margin. |

> **Active Development:** New SQL + Power BI case studies are added incrementally from [`ROADMAP.md`](./ROADMAP.md) once validated.

---

## 2. Diagnostic Results Preview (Case Study 01)

![Case 01 Promotional Erosion and Channel Margins](./projects/01-omnichannel-retail-margin-star-schema/plots/01_promo_erosion_and_channel_margins.png)

![Case 01 Store Operating Profit Quartiles and Monthly Trend](./projects/01-omnichannel-retail-margin-star-schema/plots/02_store_profit_quartiles_and_monthly_trend.png)

---

## How to Load Any Case into Power BI Desktop

1. Load the `dim_*.csv` and `fact_*.csv` tables from `projects/01-.../data/` into **Power BI Desktop** (or paste `powerquery/load_star_schema.pq` into the *Advanced Editor* setting the `SourceFolder` parameter).
2. Confirm `1:*` single-direction relationships from every `dim_*` table into `fact_*` and mark `dim_date` as the official *Date Table*.
3. Add the DAX measures from `dax/kpi_measures.dax` and cross-check every KPI against `sql/02_analytical_sql_kpis.sql`.

---

## License

Distributed under the [MIT](./LICENSE) License.
