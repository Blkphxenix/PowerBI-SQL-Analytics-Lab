# Power BI & Analytical SQL Practice Lab

> **Language:** **English** | [Español](./README.es.md)

![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Hands-on **Business Intelligence, Dimensional Modeling (*Star Schema*), `DAX`, Power Query (`M`), and `T-SQL`** repository built by **Julián E. De La Cruz (`@Blkphxenix`)** while studying Data Analytics & Data Science at **ITLA**.

This repository separates **completed models you can inspect and run today** from the **upcoming weekly practice queue**.

---

## 1. Completed Case Studies — [`projects/`](./projects/)

| # | Case Study | Domain | Artifacts Included | Key Finding |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **[Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.md)** | `Retail & E-Commerce` | `T-SQL DDL & Window Queries` · `6 Star Schema CSVs` · `Power Query .pq` · `DAX .dax` | `34.01%` contribution margin on `$365.5K` net sales; stacked `30%–40%` promos cause `72.84%` of unit margin erosion, while `3P Marketplace` nets just `7.95%` CM vs `40.68%` on `BOPIS`. |

---

## 2. Diagnostic Results Preview (Case Study 01)

![Case 01 Promotional Erosion and Channel Margins](./projects/01-omnichannel-retail-margin-star-schema/plots/01_promo_erosion_and_channel_margins.png)

![Case 01 Store Operating Profit Quartiles and Monthly Trend](./projects/01-omnichannel-retail-margin-star-schema/plots/02_store_profit_quartiles_and_monthly_trend.png)

---

## 3. Planned / In-Development Queue ([`ROADMAP.md`](./ROADMAP.md))

These remaining 6 SQL + Power BI practice cases are queued on a weekly build schedule (1 case per week) so each model can be reviewed and tested individually:

- [ ] **02 — Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning** *(Next in Queue)*
- [ ] **03 — Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement** *(Planned)*
- [ ] **04 — Manufacturing Plant OEE, Scrap Variance & Supplier OTIF Scorecard** *(Planned)*
- [ ] **05 — B2B Telecom ARR Waterfall Bridge, Net Dollar Retention & Cohort Churn** *(Planned)*
- [ ] **06 — Regional 3PL Fleet Utilization, On-Time Delivery SLA & Cost-per-Mile** *(Planned)*
- [ ] **07 — Corporate FP&A Consolidated P&L, Budget vs. Actual & Cash Conversion** *(Planned)*

---

## How to Load Any Case into Power BI Desktop

1. Load the `dim_*.csv` and `fact_*.csv` tables from `projects/01-.../data/` into **Power BI Desktop** (or paste `powerquery/load_star_schema.pq` into the *Advanced Editor* setting the `SourceFolder` parameter).
2. Confirm `1:*` single-direction relationships from every `dim_*` table into `fact_*` and mark `dim_date` as the official *Date Table*.
3. Add the DAX measures from `dax/kpi_measures.dax` and cross-check every KPI against `sql/02_analytical_sql_kpis.sql`.

---

## License

Distributed under the [MIT](./LICENSE) License.
