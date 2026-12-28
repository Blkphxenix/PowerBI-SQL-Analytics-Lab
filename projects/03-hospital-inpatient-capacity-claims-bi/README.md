# Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement BI

> **Language:** **English** | [Español](./README.es.md)

![Track](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/T--SQL-LEAD()%20%7C%20DENSE__RANK()%20%7C%20CTEs-336791?style=flat)
![ETL](https://img.shields.io/badge/Power%20Query-M%20Loader-181717?style=flat)
![Sample](https://img.shields.io/badge/sample-1%2C320%20simulated%20discharges%20%7C%204%20dimensions-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated dataset (`seed = 20261229` in [`verify_bi_model.py`](./verify_bi_model.py)) designed to simulate a 23-staffed-bed acute inpatient pavilion in a controlled environment for practicing encounter-level Star Schema modeling, `LEAD()` all-cause readmission windowing in T-SQL, Power Query (`M`) hygiene, and hospital revenue-cycle reconciliation in DAX. Synthetic figures are not presented as actual hospital or patient records.

## Problem Context

Hospital operations and revenue-cycle leaders must balance physical bed capacity (`Bed Occupancy Rate %`), clinical length-of-stay discipline (`ALOS` vs. `CMS` DRG benchmarks), and payer mix economics. Under fixed-episode `MS-DRG` reimbursement contracts (`Medicare FFS`, `Medicare Advantage`, and `Commercial PPO`), every avoidable inpatient day beyond the benchmark generates uncompensated direct clinical cost and bed overhead (`Excess LOS Cost $`) while tying up scarce medical-surgical beds. This case builds a **Star Schema** (`4` conformed dimensions and `1` encounter fact table spanning **1,320 inpatient discharges across 1,179 unique patients** from `2025-10` to `2026-09`), paired with **T-SQL analytical queries**, a parameterized **Power Query (`M`)** ingestion script, and a **DAX measure library** to reconcile `Bed Occupancy Rate %`, `Excess LOS Cost $`, `30-Day Readmission Rate %`, `Net Reimbursement Ratio %`, and `Cost per Case $`.

---

## Star Schema Architecture & DAX Semantic Layer

```text
dim_date (365 days)             ──┐
dim_department (6 units, 23 b.) ──┤
dim_drg_procedure (8 MS-DRGs)   ──┼──► fact_inpatient_admissions (1,320 discharges)
dim_payer (5 payers)            ──┘    [Grain: 1 discharged inpatient encounter]
```

- **Referential Integrity (`0` orphan keys):** Surrogate integer keys (`date_key` active on discharge date, `admission_date_key` inactive on admission date, `department_key`, `drg_key`, `payer_key`) enforce `1:*` single-direction relationships into `fact_inpatient_admissions` ([`sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql)).
- **Highlighted SQL & DAX Logic ([`sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql), [`dax/kpi_measures.dax`](./dax/kpi_measures.dax)):**
  - **All-Cause 30-Day Readmissions (`LEAD` vs. `REMOVEFILTERS`):** SQL partitions by `patient_id` ordered by admission day (`LEAD(adm_d.day_seq) OVER (PARTITION BY f.patient_id ORDER BY adm_d.day_seq, f.admission_id) - dis_d.day_seq`) before any department/DRG/payer aggregation. DAX mirrors this 1:1 inside `30-Day Readmitted Discharges` using `CALCULATE(MIN(...), REMOVEFILTERS(...))` and `DATEDIFF(..., DAY)`.
  - **Dynamic Bed Occupancy Rate %:** `DIVIDE([Total Inpatient Bed-Days], SUMX(VALUES('dim_department'[department_key]), CALCULATE(MAX('dim_department'[staffed_beds])) * COUNTROWS('dim_date')))` evaluates accurately at hospital, unit, and monthly grains (`77.37%` overall across `8,395` staffed bed-days).
  - **Dual-Date Role Playing:** Active `date_key` attributes discharges, revenues, and bed-days, while `Total Admissions (Admission Date)` activates `admission_date_key` via `USERELATIONSHIP`.

---

## Quantitative Results (Simulated Scenario — SQL & DAX Reconciled)

### 1. Executive Hospital Capacity, ALOS Variance & Revenue-Cycle Bridge

Across `1,320` simulated inpatient discharges (`1,179` unique patients, `Case Mix Index = 1.7449`), the facility utilized **`6,495`** of **`8,395`** available staffed bed-days (**`77.37%`** annual occupancy). Actual `ALOS` averaged **`4.92` days** against a `4.19`-day CMS DRG benchmark (`+0.73` days), producing **`1,324.5` excess bed-days** and **`$2,753,906.00`** in uncompensated `Excess LOS Cost $`. All-cause `30-Day Readmission Rate %` closed at **`7.05%`** (`93` readmissions: `7` in `0–7` days, `29` in `8–15` days, `57` in `16–30` days). Gross billed charges of **`$37,481,364.27`** yielded **`$14,653,176.28`** in net reimbursement (**`39.09%`** `Net Reimbursement Ratio %`) after `$22,558,682.04` in contractual allowances and `$269,505.95` in denials/uncollected write-offs (`6.29%` claim denial rate). Against **`$13,634,855.82`** in total case costs (**`$10,329.44`** `Cost per Case` vs. **`$11,100.89`** net reimbursement per case), consolidated contribution margin closed at **`+$1,018,320.46`** (**`6.95%`**).

### 2. Department Capacity, Excess LOS & Contribution Margin Ranking (`DENSE_RANK`)

| Department (`department_code`) | Staffed Beds | Discharges (`Share`) | Occupancy % | `ALOS` vs. Bench | Excess LOS Cost | `30D Readm. %` | Cost / Case | Contrib. Margin (`Rank`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`DEPT-CARD` Cardiology & CCU** | `4` | `227` (`17.20%`) | `66.85%` | `4.30` / `3.80d` | `$440,964.00` | `7.93%` | `$9,973.66` | **`+$363,200.23` (`#1`)** |
| **`DEPT-SURG` General & GI Surgery** | `4` | `218` (`16.52%`) | `78.22%` | `5.24` / `4.65d` | `$431,523.00` | `5.96%` | `$11,996.21` | `+$292,174.03` (`#2`) |
| **`DEPT-ORTH` Orthopedics & Trauma** | `3` | `179` (`13.56%`) | `43.84%` | `2.68` / `2.43d` | `$263,788.00` | `1.68%` | **`$7,167.02`** | `+$275,226.40` (`#3`) |
| **`DEPT-MED` General Internal Medicine** | `6` | **`373`** (`28.26%`) | **`96.12%`** | `5.64` / `4.72d` | **`$800,538.00`** | `7.77%` | `$10,410.95` | `+$72,396.75` (`#4`) |
| **`DEPT-NEUR` Neurology & Stroke Unit** | `2` | `112` (`8.48%`) | `85.34%` | `5.56` / `4.46d` | `$327,749.00` | `8.93%` | `$12,029.32` | `+$38,905.41` (`#5`) |
| **`DEPT-PULM` Pulmonology & Respiratory** | `4` | `211` (`15.98%`) | `80.07%` | `5.54` / `4.55d` | `$489,344.00` | **`9.48%`** | `$10,626.54` | **`-$23,582.36` (`#6`)** |

- **`General Internal Medicine`** operates at **`96.12%`** annual occupancy (hospital-wide winter surge pushed total occupancy to **`99.58%`** in `2026-01` and **`100.78%`** overflow in `2026-02`), generating **`$800,538.00`** in excess LOS cost, while **`Pulmonology & Respiratory`** shows the highest unit readmission rate (**`9.48%`**) and a **`-$23,582.36`** net deficit.

### 3. MS-DRG Excess LOS Cost Pareto & Readmission Hotspots (`dim_drg_procedure`)

| MS-DRG (`drg_code`) | Severity (`CMW`) | Cases | `ALOS` / Bench (`Var.`) | Excess LOS Cost (`Pareto`) | `30D Readm. %` | Cost / Case | Contrib. Margin |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`DRG-291` Heart Failure & Shock w/ MCC** | `High_MCC` (`1.48`) | `222` | `5.50` / `4.60d` (`+0.90d`) | **`$515,226.00`** (`18.71%`) | **`10.81%`** | `$11,077.14` | `+$221,750.57` |
| **`DRG-871` Septicemia or Severe Sepsis** | `High_MCC` (`1.88`) | `182` | `5.98` / `5.00d` (`+0.98d`) | `$434,770.00` (`15.79%`) | `6.59%` | `$11,783.73` | `+$54,023.76` |
| **`DRG-193` Simple Pneumonia & Pleurisy** | `High_MCC` (`1.32`) | `211` | `5.09` / `4.30d` (`+0.79d`) | `$370,129.00` (`13.44%`) | `9.48%` | `$8,736.76` | `+$78,107.05` |
| **`DRG-189` Pulmonary Edema & Resp. Fail.** | `High_MCC` (`1.41`) | `144` | `5.82` / `4.80d` (`+1.02d`) | `$369,402.00` (`13.41%`) | `8.33%` | `$11,369.76` | **`-$38,020.46`** |
| **`DRG-330` Major Bowel Proc. w/ CC** | `Moderate_CC` (`2.42`) | `174` | `5.64` / `5.10d` (`+0.54d`) | `$344,891.00` (`12.52%`) | `8.05%` | `$13,161.57` | **`+$309,493.07`** |
| **`DRG-065` Intracranial Hemorrhage / Stroke** | `High_MCC` (`1.56`) | `108` | `5.51` / `4.40d` (`+1.11d`) | `$314,778.00` (`11.43%`) | `7.41%` | `$11,858.99` | `+$14,249.98` |
| **`DRG-470` Major Hip & Knee Joint Repl.** | `Routine` (`1.95`) | `192` | `2.47` / `2.20d` (`+0.27d`) | `$283,510.00` (`10.29%`) | **`1.04%`** | **`$6,784.31`** | `+$223,607.35` |
| **`DRG-247` Percutaneous CV Proc. w/ Stent** | `Moderate_CC` (`2.15`) | `87` | `2.55` / `2.50d` (`+0.05d`) | `$121,200.00` (`4.40%`) | `1.15%` | `$7,780.68` | `+$155,109.14` |

- Just four high-severity medical DRGs (`DRG-291`, `DRG-871`, `DRG-193`, `DRG-189`) account for **`61.35%`** (`$1,689,527.00`) of all uncompensated excess LOS cost, with **`DRG-189` Respiratory Failure** running a net **`-$38,020.46`** loss and **`DRG-291` Heart Failure** posting the highest 30-day readmission rate (**`10.81%`**).

### 4. Payer Reimbursement Bridge & Contribution Margin (`dim_payer`)

| Payer (`payer_code`) | Reimbursement Model | Cases (`Share`) | `Net Reimb. Ratio` | Denial Rate | Reimb. / Case | Cost / Case | Margin / Case (`Total`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PAY-COMM` Commercial PPO Network** | `DRG_Fixed_Plus_Outlier` | `362` (`27.42%`) | **`51.20%`** | `2.21%` | **`$14,239.51`** | `$10,107.84` | **`+$4,131.67` (`+$1,495,663.91`)** |
| **`PAY-MCAR` Medicare Traditional FFS** | `DRG_Fixed` | **`395`** (`29.92%`) | `40.40%` | `2.53%` | `$11,550.58` | `$10,393.63` | `+$1,156.95` (`+$456,994.17`) |
| **`PAY-MADV` Medicare Advantage Plans** | `DRG_Fixed` | `268` (`20.30%`) | `38.05%` | `6.72%` | `$10,672.22` | `$10,206.09` | `+$466.13` (`+$124,923.30`) |
| **`PAY-MCAD` Medicaid Managed Care** | `Per_Diem_Capped` | `221` (`16.74%`) | `29.23%` | `11.31%` | `$8,487.38` | `$10,567.69` | **`-$2,080.31` (`-$459,749.60`)** |
| **`PAY-SELF` Self-Pay & Uninsured** | `Sliding_Fee_Charity` | `74` (`5.61%`) | **`9.15%`** | **`29.73%`** | `$2,704.44` | `$10,805.95` | **`-$8,101.50` (`-$599,511.32`)** |

- **`Commercial PPO`** (`27.42%` of volume) generates **`$1,495,663.91`** in positive margin that cross-subsidizes **`Medicaid Managed Care`** (`-$459,749.60`, `11.31%` denial rate) and **`Self-Pay & Uninsured`** (`-$599,511.32`, `9.15%` net reimbursement ratio).

---

## Executive Dashboard Previews

![Department Bed Occupancy Rate and Monthly Surge vs. Readmission Trend](./plots/01_capacity_alos_and_readmissions.png)

![Payer Net Reimbursement vs. Case Cost and MS-DRG Excess LOS Cost](./plots/02_payer_reimbursement_and_drg_margin.png)

---

## Technical Challenges Encountered & How I Fixed Them

1. **Cross-department all-cause 30-day readmission attribution in DAX:** Evaluating `LEAD(admission_date)` inside a visual filtered by `dim_department` or `dim_drg_procedure` misses readmissions when a patient returns under a different clinical unit or DRG. Solved in SQL by computing `LEAD()` in a full-table `ReadmissionFlags` CTE prior to `GROUP BY`, and in DAX by clearing filter context across `fact_inpatient_admissions` and all four dimensions (`REMOVEFILTERS('dim_date')`, `REMOVEFILTERS('dim_department')`, `REMOVEFILTERS('dim_drg_procedure')`, `REMOVEFILTERS('dim_payer')`) when looking up the patient's next `admission_date >= CurrDischDate`.
2. **Dialect-neutral date arithmetic across T-SQL and SQLite verification:** `DATEDIFF(DAY, ...)` in T-SQL is invalid in SQLite, whereas `julianday()` fails in T-SQL. Storing a sequential `day_seq` integer (`1..365`) on `dim_date` enabled `LEAD(adm_d.day_seq) - dis_d.day_seq` in `sql/02_analytical_sql_kpis.sql` to execute identically in SQLite and SQL Server without modifying SQL files during automated testing.
3. **Right-censoring in the final reporting month (`2026-09`) & Matplotlib `$` math-mode collision:** Discharges in late `2026-09` lack a subsequent 30-day observation window inside the FY2026 boundary (`0.0%` apparent readmissions in `2026-09`), so the diagnostic time-series plot truncates the readmission line at `2026-08` to avoid misleading readers. Additionally, dual `$` signs inside bar labels (e.g., `$14.24K (+$4.13K margin)`) triggered Matplotlib's `$...$` LaTeX parser until resolved via `plt.rcParams["text.parse_math"] = False`.

---

## Operational Recommendations

1. **Fast-track SNF & post-acute discharge coordination in `DEPT-MED` and `DEPT-PULM`:** Targeting the top four high-severity DRGs (`DRG-291`, `DRG-871`, `DRG-193`, `DRG-189`, representing `$1.69M` or `61.35%` of excess LOS cost) with Day-2 social work / SNF placement rounds can reclaim `~25%` of excess bed-days (`~330` bed-days), relieving `General Internal Medicine` (`96.12%` occupancy) and turning `Pulmonology` (`-$23.6K`) margin-positive.
2. **Deploy transitional care clinics for `DRG-291` Heart Failure and `PAY-MADV`/`PAY-MCAD` medical-necessity denial defense:** Focusing 7-day post-discharge tele-monitoring on `DRG-291` (`10.81%` 30-day readmissions) and automated concurrent clinical documentation review for `Medicare Advantage` (`6.72%` denials) and `Medicaid Managed Care` (`11.31%` denials) protects per-case margin and reduces avoidable readmission penalties.

---

## Power BI Desktop Setup & SQL Verification

- **Star Schema CSVs:** [`./data/`](./data/) (`dim_date.csv`, `dim_department.csv`, `dim_drg_procedure.csv`, `dim_payer.csv`, `fact_inpatient_admissions.csv`)
- **T-SQL DDL & Analytical Queries:** [`./sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql), [`./sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql)
- **Power Query (`M`) Loader:** [`./powerquery/load_star_schema.pq`](./powerquery/load_star_schema.pq) (set `SourceFolder` parameter to `./data`)
- **DAX Measure Library:** [`./dax/kpi_measures.dax`](./dax/kpi_measures.dax)

```bash
python projects/03-hospital-inpatient-capacity-claims-bi/verify_bi_model.py
```

**Verified Reproducible Console Output:**

```json
{
  "total_discharges": 1320,
  "unique_patients": 1179,
  "total_bed_days": 6495,
  "available_bed_days": 8395,
  "bed_occupancy_rate_pct": 77.37,
  "actual_alos_days": 4.92,
  "benchmark_alos_days": 4.19,
  "total_excess_los_days": 1324.5,
  "excess_los_cost_usd": 2753906.0,
  "readmissions_30d": 93,
  "readmission_rate_30d_pct": 7.05,
  "gross_billed_charges_usd": 37481364.27,
  "contractual_allowance_usd": 22558682.04,
  "denied_or_uncollected_usd": 269505.95,
  "net_reimbursement_usd": 14653176.28,
  "net_reimbursement_ratio_pct": 39.09,
  "total_case_cost_usd": 13634855.82,
  "cost_per_case_usd": 10329.44,
  "reimbursement_per_case_usd": 11100.89,
  "case_contribution_margin_usd": 1018320.46,
  "contribution_margin_pct": 6.95,
  "claim_denial_rate_pct": 6.29
}
{
  "dax_total_discharges": 1320,
  "dax_bed_occupancy_rate_pct": 77.37,
  "dax_alos_days": 4.92,
  "dax_excess_los_cost_usd": 2753906.0,
  "dax_readmission_rate_30d_pct": 7.05,
  "dax_net_reimbursement_ratio_pct": 39.09,
  "dax_cost_per_case_usd": 10329.44,
  "dax_case_contribution_margin_usd": 1018320.46,
  "dax_case_mix_index": 1.7449
}
```
