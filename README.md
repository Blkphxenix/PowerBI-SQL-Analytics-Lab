# Power BI & Analytical SQL Portfolio Lab

> **Language:** **English** | [Español](./README.es.md)

![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

End-to-end **Business Intelligence, Dimensional Modeling (*Star Schema*), Analytical SQL, Power Query (`M`), and `DAX`** portfolio engineered by **Julián E. De La Cruz (`@Blkphxenix`)**.

Each case study solves a concrete business problem from raw relational layer to executive Power BI semantic model, delivering verified numbers across SQL and DAX:

1. **Analytical SQL Layer (`sql/`)** — Relational and dimensional `DDL`, data-mart views, `CTEs`, *Window Functions* (`LAG`, `LEAD`, `NTILE`, `DENSE_RANK`, rolling frames), and KPI reconciliation queries.
2. **Dimensional Star Schema (`data/`)** — Conformed dimension (`dim_*`) and fact (`fact_*`) CSV tables (`1:*` referential integrity, zero orphan keys) ready for one-click import into **Power BI Desktop**.
3. **Power Query Transformations (`powerquery/`)** — Parameterized `M` scripts for type enforcement, surrogate keys, and refresh-safe query folding.
4. **DAX Semantic Measure Library (`dax/`)** — Base aggregations, `CALCULATE` filter-context modifiers, time intelligence (`YoY`, `MoM`, rolling averages), variance bridges, and dynamic KPI formatting.
5. **Executive Dashboard Previews (`plots/`)** — High-resolution (`200 DPI`) diagnostic previews and layout specifications reproducible via automated SQL verification.

---

## Case Study Catalog (7-Project Track)

See [`ROADMAP.md`](./ROADMAP.md) for full architectural specifications and build status.

| # | Case Study | Domain | Core SQL & BI Focus | Status |
| :-: | :--- | :--- | :--- | :---: |
| **01** | [Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.md) | `Retail & E-Commerce` | `Star Schema` · `DAX` · `T-SQL` · `Power Query` | **Completed** (`34.01%` CM on `$365.5K` net sales; deep promos cause `72.84%` of `$72.1K` unit erosion; `3P Marketplace` drops to `7.95%` CM vs `40.68%` `BOPIS`) |
| **02** | Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning | `Banking & Credit` | `Cohort Vintage SQL` · `Delinquency Buckets` · `DAX Risk KPIs` | `Planned` |
| **03** | Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement | `Healthcare BI` | `Star Schema` · `ALOS & Bed Occupancy DAX` · `Claims SQL` | `Planned` |
| **04** | Manufacturing Plant OEE, Scrap Variance & Supplier OTIF Scorecard | `Operations & Supply Chain` | `Multi-Fact Constellation` · `OEE DAX` · `Pareto SQL` | `Planned` |
| **05** | B2B Telecom ARR Waterfall Bridge, Net Dollar Retention & Cohort Churn | `Telecom / Recurring Revenue` | `MRR Bridge SQL` · `NDR / GRR DAX` · `Cohort Retention` | `Planned` |
| **06** | Regional 3PL Fleet Utilization, On-Time Delivery SLA & Cost-per-Mile | `Logistics & Transportation` | `Route SLA SQL` · `Fuel Variance DAX` · `Power Query M` | `Planned` |
| **07** | Corporate FP&A Consolidated P&L, Budget vs. Actual & Cash Conversion | `Corporate Finance (FP&A)` | `Account Hierarchy DAX` · `BvA Variance SQL` · `DSO / DPO` | `Planned` |

---

## Repository Structure

```text
PowerBI-SQL-Analytics-Lab/
├── shared/
│   ├── sql/00_conformed_dim_date_tsql.sql       # Reusable T-SQL fiscal & calendar date dimension
│   └── dax/00_time_intelligence_patterns.dax    # Standard DAX time-intelligence & variance templates
├── projects/
│   └── 0X-<project-slug>/
│       ├── README.md                            # English technical report & Power BI model guide
│       ├── README.es.md                         # Spanish technical report & Power BI model guide
│       ├── data/                                # Star Schema CSV tables (dim_* & fact_*)
│       ├── sql/                                 # DDL, views & analytical SQL queries
│       ├── dax/                                 # Measure library (.dax) organized by display folder
│       ├── powerquery/                          # Power Query M ingestion scripts (.pq)
│       └── plots/                               # 200-DPI executive dashboard & diagnostic previews
└── ROADMAP.md                                   # 7-project development roadmap
```

---

## How to Load Any Project into Power BI Desktop

1. Open **Power BI Desktop** and load the `dim_*.csv` and `fact_*.csv` files from `projects/<case>/data/` (or paste the `.pq` script from `powerquery/` into the *Advanced Editor* setting the `SourceFolder` parameter).
2. In **Model View**, confirm `1:*` single-direction relationships from every `dim_*` table into `fact_*` and mark `dim_date` as the official *Date Table*.
3. Create a dedicated `_Measures` table and add the DAX definitions from `projects/<case>/dax/` to reproduce every executive KPI verified by the SQL reconciliation suite.

---

## License

Distributed under the [MIT](./LICENSE) License.
