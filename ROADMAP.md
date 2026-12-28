# Development Roadmap — `PowerBI-SQL-Analytics-Lab` (7 Case Studies)

Structured portfolio of **7 end-to-end Business Intelligence & Analytical SQL engagements**. Each scheduled build executes **only the first pending `[ ]` project**, verifies all SQL queries and DAX measure equivalents programmatically with zero discrepancies, updates both `README.md` (`EN`) and `README.es.md` (`ES`), marks the item `[x]`, and pushes to `main`.

## Project Queue

- [x] **Project 01 — Omnichannel Retail Margin, Promo Erosion & Store Performance (`projects/01-omnichannel-retail-margin-star-schema`)** *(Completed: 2026-12-21)*
  - **Star Schema:** `dim_date`, `dim_store`, `dim_product`, `dim_channel`, `dim_promotion` → `fact_retail_sales` (`900–1,200` order lines).
  - **SQL Analytics:** Gross-to-Net margin bridge, promotional cannibalization (`discount_depth` vs. baseline margin), store quartile ranking (`NTILE(4)`), and `LAG()` MoM comps.
  - **Power Query & DAX:** Parameterized `.pq` loader + DAX measures (`Gross Margin %`, `Promo Margin Erosion $`, `Same-Store Sales YoY/MoM %`, `ABC SKU Pareto Share %`).

- [x] **Project 02 — Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning (`projects/02-commercial-banking-loan-delinquency-sql-bi`)** *(Completed: 2026-12-28)*
  - **Star Schema:** `dim_date`, `dim_branch`, `dim_borrower_segment`, `dim_loan_product` → `fact_loan_monthly_snapshots`.
  - **SQL Analytics:** Delinquency transition matrix (`Current` → `30 DPD` → `60 DPD` → `90+ Default`) via `LAG(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY snapshot_month)` and vintage default curves.
  - **Power Query & DAX:** `PAR 30 %`, `PAR 90 %`, `Roll-Rate 30-to-60 %`, `Expected Credit Loss (PD × LGD × EAD)`, and risk-adjusted yield measures.

- [x] **Project 03 — Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement (`projects/03-hospital-inpatient-capacity-claims-bi`)** *(Completed: 2026-12-28)*
  - **Star Schema:** `dim_date`, `dim_department`, `dim_drg_procedure`, `dim_payer` → `fact_inpatient_admissions`.
  - **SQL Analytics:** Average Length of Stay (`ALOS`) vs. DRG benchmark excess days, 30-day readmission flags (`LEAD` / `DATEDIFF`), and payer reimbursement gap analysis.
  - **Power Query & DAX:** `Bed Occupancy Rate %`, `Excess LOS Cost $`, `30-Day Readmission Rate %`, `Net Reimbursement Ratio %`, and `Cost per Case`.

- [ ] **Project 04 — Manufacturing Plant OEE, Scrap Variance & Supplier OTIF Scorecard (`projects/04-manufacturing-oee-procurement-sql-bi`)**
  - **Dimensional Model:** `dim_date`, `dim_production_line`, `dim_supplier`, `dim_material` → `fact_production_runs` & `fact_purchase_deliveries` (conformed galaxy/constellation schema).
  - **SQL Analytics:** Availability × Performance × Quality (`OEE`) decomposition, downtime root-cause Pareto (`SUM() OVER`), and supplier lead-time drift.
  - **Power Query & DAX:** `OEE %`, `Availability %`, `Performance %`, `First-Pass Quality %`, `Scrap Cost Variance $`, and `Supplier OTIF %` (`USERELATIONSHIP` on order vs. receipt date).

- [ ] **Project 05 — B2B Telecom ARR Waterfall Bridge, Net Dollar Retention & Cohort Churn (`projects/05-telecom-arr-waterfall-churn-cohort-bi`)**
  - **Star Schema:** `dim_date`, `dim_enterprise_account`, `dim_service_plan`, `dim_region` → `fact_mrr_movements`.
  - **SQL Analytics:** Monthly recurring revenue movement classification (`New`, `Expansion`, `Contraction`, `Churn`) using window diffs and multi-quarter logo/dollar cohort matrices.
  - **Power Query & DAX:** `Beginning ARR`, `New ARR`, `Expansion ARR`, `Contraction ARR`, `Churned ARR`, `Ending ARR`, `Net Dollar Retention (NDR %)`, and `Gross Revenue Retention (GRR %)`.

- [ ] **Project 06 — Regional 3PL Fleet Utilization, On-Time Delivery SLA & Cost-per-Mile (`projects/06-logistics-fleet-sla-cost-per-mile-bi`)**
  - **Star Schema:** `dim_date`, `dim_hub`, `dim_vehicle`, `dim_route_corridor`, `dim_client` → `fact_shipments`.
  - **SQL Analytics:** Corridor SLA breach concentration, empty-backhaul deadhead ratio, fuel cost per ton-mile outliers, and driver detention time quantiles.
  - **Power Query & DAX:** `On-Time Delivery SLA %`, `Deadhead Miles %`, `Cost per Ton-Mile $`, `Fuel Efficiency Variance $`, and `Hub Throughput Utilization %`.

- [ ] **Project 07 — Corporate FP&A Consolidated P&L, Budget vs. Actual & Cash Conversion (`projects/07-corporate-fpa-budget-actual-pnl-bi`)**
  - **Star Schema:** `dim_date`, `dim_chart_of_accounts` (parent-child P&L hierarchy), `dim_cost_center`, `dim_scenario` (`Actual`, `Budget`, `Forecast`) → `fact_gl_entries`.
  - **SQL Analytics:** Multi-level P&L rollup (`Revenue` → `COGS` → `Gross Profit` → `OPEX` → `EBITDA`), favorable/unfavorable sign normalization, and working-capital cycle trends.
  - **Power Query & DAX:** `Actual $`, `Budget $`, `BvA Variance $`, `BvA Variance %`, `EBITDA Margin %`, `YTD / Rolling 12M`, and `Cash Conversion Cycle (DSO + DIO - DPO)`.
