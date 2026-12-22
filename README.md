# Power BI & Analytical SQL Practice Lab

> **Language:** **English** | [Español](./README.es.md)

![Power BI](https://img.shields.io/badge/Power%20BI-.pbix%20%7C%20Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Hands-on **Power BI (`.pbix`), Dimensional Modeling (*Star Schema*), `DAX`, Power Query (`M`), and `T-SQL`** repository built by **Julián E. De La Cruz (`@Blkphxenix`)** while studying Data Analytics & Data Science at **ITLA**.

This repository separates **completed work you can open and inspect today** (native `.pbix` workbooks, Power BI Desktop screenshots, and reconciled SQL + DAX models) from my **upcoming weekly practice queue**.

---

## 1. Completed Work

### A. Native Power BI Desktop Workbooks (`.pbix`) — [`pbix-workbooks/`](./pbix-workbooks/)

| Workbook | File | Focus | Key Problem Solved |
| :--- | :--- | :--- | :--- |
| **2023 Sales Cleaning in Power Query** | [`01_PowerQuery_Sales_Cleaning_2023.pbix`](./pbix-workbooks/01_PowerQuery_Sales_Cleaning_2023.pbix) | `Power Query (M)` · Data Profiling | Cleaned 493 dirty sales rows (top junk rows, mixed `"1"`/`"No"` payment flags, trailing whitespace) to **100% Valid / 0% Error**. |
| **Star Schema & Filter Propagation** | [`02_Star_Schema_Relationships_Model.pbix`](./pbix-workbooks/02_Star_Schema_Relationships_Model.pbix) | `Model View` · `1:*` Star Schema | Fixed repeated unfiltered grand totals by aligning key types and enforcing single-direction `1:*` relationships (`RD$ 129,750` reconciled). |
| **Retail Sales DAX KPI Report** | [`03_Retail_DAX_KPI_Cards_Report.pbix`](./pbix-workbooks/03_Retail_DAX_KPI_Cards_Report.pbix) | `DAX Measures` · Report Design | Replaced implicit column sums with explicit DAX KPIs (`SUM`, `COUNT`, `DISTINCTCOUNT`, `AVERAGE`, `MAX`, `MIN`) across `RD$ 687,800` in retail sales. |

### B. Completed SQL + Star Schema + DAX Case Studies — [`projects/`](./projects/)

| # | Case Study | Domain | Artifacts Included | Key Finding |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **[Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.md)** | `Retail & E-Commerce` | `T-SQL DDL & Window Queries` · `6 Star Schema CSVs` · `Power Query .pq` · `DAX .dax` | `34.01%` contribution margin on `$365.5K` net sales; stacked `30%–40%` promos cause `72.84%` of unit margin erosion, while `3P Marketplace` nets just `7.95%` CM vs `40.68%` on `BOPIS`. |

---

## 2. Dashboard & Model Screenshots

### Native Power BI Desktop — Star Schema Model & Explicit DAX Report
![Power BI Desktop Star Schema Model View](./pbix-workbooks/screenshots/02_powerbi_star_schema_model_view.png)

![Power BI Desktop Retail DAX KPI Cards](./pbix-workbooks/screenshots/04_powerbi_retail_dax_kpi_report.png)

### Case Study 01 — Promotional Margin Erosion & Store Operating Profit
![Case 01 Promotional Erosion and Channel Margins](./projects/01-omnichannel-retail-margin-star-schema/plots/01_promo_erosion_and_channel_margins.png)

---

## 3. Planned / In-Development Queue ([`ROADMAP.md`](./ROADMAP.md))

These remaining 6 SQL + Power BI practice cases are queued on a weekly build schedule (1 case per week) so each model can be reviewed and tested individually:

- [ ] **02 — Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning** *(In Queue)*
- [ ] **03 — Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement** *(Planned)*
- [ ] **04 — Manufacturing Plant OEE, Scrap Variance & Supplier OTIF Scorecard** *(Planned)*
- [ ] **05 — B2B Telecom ARR Waterfall Bridge, Net Dollar Retention & Cohort Churn** *(Planned)*
- [ ] **06 — Regional 3PL Fleet Utilization, On-Time Delivery SLA & Cost-per-Mile** *(Planned)*
- [ ] **07 — Corporate FP&A Consolidated P&L, Budget vs. Actual & Cash Conversion** *(Planned)*

---

## How to Open & Reproduce Locally

- **For `.pbix` files:** Download any workbook from [`pbix-workbooks/`](./pbix-workbooks/) and open directly in **Power BI Desktop**.
- **For SQL + DAX case studies:** Load the `dim_*.csv` and `fact_*.csv` tables from `projects/01-.../data/` into Power BI Desktop (or via `powerquery/load_star_schema.pq`), apply the measures in `dax/kpi_measures.dax`, and cross-check every figure against `sql/02_analytical_sql_kpis.sql`.

---

## License

Distributed under the [MIT](./LICENSE) License.
