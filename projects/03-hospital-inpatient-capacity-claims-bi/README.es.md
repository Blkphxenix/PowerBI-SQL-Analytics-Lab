# Capacidad Hospitalaria, Estancia Media (ALOS) y Reembolso de Pagadores en BI

> **Idioma:** [English](./README.md) | **Español**

![Track](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/T--SQL-LEAD()%20%7C%20DENSE__RANK()%20%7C%20CTEs-336791?style=flat)
![ETL](https://img.shields.io/badge/Power%20Query-M%20Loader-181717?style=flat)
![Sample](https://img.shields.io/badge/sample-1%2C320%20simulated%20discharges%20%7C%204%20dimensions-181717?style=flat)

> **Datos y Metodología:** Este caso utiliza un dataset generado sintéticamente por código (`seed = 20261229` en [`verify_bi_model.py`](./verify_bi_model.py)) para simular un pabellón de hospitalización aguda de 23 camas censables en un entorno controlado y practicar modelado Star Schema a grano de egreso, ventanas `LEAD()` de reingreso en T-SQL, limpieza en Power Query (`M`) y conciliación de ciclo de ingresos hospitalarios en DAX. Las cifras simuladas no representan registros reales de hospitales ni pacientes.

## Contexto del Problema

Los equipos de operaciones clínicas y ciclo de ingresos hospitalarios deben equilibrar la ocupación física de camas (`Bed Occupancy Rate %`), el control de estancia media (`ALOS` frente al estándar `CMS` por `MS-DRG`) y la mezcla de pagadores. Bajo contratos de pago fijo por episodio `MS-DRG` (`Medicare FFS`, `Medicare Advantage` y `Commercial PPO`), cada día de estancia evitable por encima del estándar genera costos clínicos directos y costo de cama sin compensación adicional (`Excess LOS Cost $`), reduciendo la disponibilidad de camas médicas y quirúrgicas. Este caso construye un **Star Schema** (`4` dimensiones conformadas y `1` tabla de hechos al grano egreso con **1,320 egresos hospitalarios sobre 1,179 pacientes únicos** entre `2025-10` y `2026-09`), integrado con **consultas analíticas T-SQL**, script parametrizado en **Power Query (`M`)** y librería **DAX** para conciliar `Bed Occupancy Rate %`, `Excess LOS Cost $`, `30-Day Readmission Rate %`, `Net Reimbursement Ratio %` y `Cost per Case $`.

---

## Arquitectura Star Schema y Capa Semántica DAX

```text
dim_date (365 días)             ──┐
dim_department (6 unid., 23 c.) ──┤
dim_drg_procedure (8 MS-DRGs)   ──┼──► fact_inpatient_admissions (1,320 egresos)
dim_payer (5 pagadores)         ──┘    [Grano: 1 episodio de egreso hospitalario]
```

- **Integridad Referencial (`0` llaves huérfanas):** Llaves subrogadas enteras (`date_key` activa sobre fecha de egreso, `admission_date_key` inactiva sobre fecha de ingreso, `department_key`, `drg_key`, `payer_key`) con relaciones `1:*` unidireccionales hacia `fact_inpatient_admissions` ([`sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql)).
- **Lógica SQL y DAX destacada ([`sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql), [`dax/kpi_measures.dax`](./dax/kpi_measures.dax)):**
  - **Reingresos por Toda Causa a 30 Días (`LEAD` vs. `REMOVEFILTERS`):** SQL particiona por `patient_id` ordenado por día de ingreso (`LEAD(adm_d.day_seq) OVER (PARTITION BY f.patient_id ORDER BY adm_d.day_seq, f.admission_id) - dis_d.day_seq`) antes de agrupar por unidad, DRG o pagador. DAX replica esto 1:1 en `30-Day Readmitted Discharges` usando `CALCULATE(MIN(...), REMOVEFILTERS(...))` y `DATEDIFF(..., DAY)`.
  - **Ocupación Dinámica de Camas (`Bed Occupancy Rate %`):** `DIVIDE([Total Inpatient Bed-Days], SUMX(VALUES('dim_department'[department_key]), CALCULATE(MAX('dim_department'[staffed_beds])) * COUNTROWS('dim_date')))` evalúa con exactitud a nivel hospital, unidad y mes (`77.37%` anual sobre `8,395` días-cama disponibles).
  - **Rol Dual de Fecha (`USERELATIONSHIP`):** `date_key` atribuye egresos, ingresos financieros y días-cama, mientras `Total Admissions (Admission Date)` activa `admission_date_key` mediante `USERELATIONSHIP`.

---

## Resultados Cuantitativos (Escenario Simulado — Conciliados entre SQL y DAX)

### 1. Resumen Ejecutivo de Capacidad, Variación ALOS y Ciclo de Ingresos

Sobre los `1,320` egresos hospitalarios simulados (`1,179` pacientes únicos, `Case Mix Index = 1.7449`), el pabellón ocupó **`6,495`** de **`8,395`** días-cama disponibles (**`77.37%`** de ocupación anual). La estancia media real (`ALOS`) fue de **`4.92` días** frente a **`4.19` días** de estándar CMS (`+0.73` días), acumulando **`1,324.5` días-cama en exceso** y **`$2,753,906.00`** en costos no compensados (`Excess LOS Cost $`). La tasa de reingreso a 30 días cerró en **`7.05%`** (`93` reingresos: `7` entre `0–7` días, `29` entre `8–15` días y `57` entre `16–30` días). Los cargos brutos facturados de **`$37,481,364.27`** generaron **`$14,653,176.28`** de reembolso neto (**`39.09%`** `Net Reimbursement Ratio %`) tras `$22,558,682.04` en ajustes contractuales y `$269,505.95` en glosas/incobrables (`6.29%` de tasa de denegación). Frente a **`$13,634,855.82`** de costo total (**`$10,329.44`** costo por caso vs. **`$11,100.89`** reembolso neto por caso), el margen de contribución consolidado cerró en **`+$1,018,320.46`** (**`6.95%`**).

### 2. Ocupación, Exceso de Estancia y Ranking de Margen por Unidad (`DENSE_RANK`)

| Departamento (`department_code`) | Camas | Egresos (`Cuota`) | Ocupación % | `ALOS` vs. Estándar | Costo Exceso LOS | `Reingr. 30D %` | Costo / Caso | Margen Contrib. (`Rank`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`DEPT-CARD` Cardiology & CCU** | `4` | `227` (`17.20%`) | `66.85%` | `4.30` / `3.80d` | `$440,964.00` | `7.93%` | `$9,973.66` | **`+$363,200.23` (`#1`)** |
| **`DEPT-SURG` General & GI Surgery** | `4` | `218` (`16.52%`) | `78.22%` | `5.24` / `4.65d` | `$431,523.00` | `5.96%` | `$11,996.21` | `+$292,174.03` (`#2`) |
| **`DEPT-ORTH` Orthopedics & Trauma** | `3` | `179` (`13.56%`) | `43.84%` | `2.68` / `2.43d` | `$263,788.00` | `1.68%` | **`$7,167.02`** | `+$275,226.40` (`#3`) |
| **`DEPT-MED` General Internal Medicine** | `6` | **`373`** (`28.26%`) | **`96.12%`** | `5.64` / `4.72d` | **`$800,538.00`** | `7.77%` | `$10,410.95` | `+$72,396.75` (`#4`) |
| **`DEPT-NEUR` Neurology & Stroke Unit** | `2` | `112` (`8.48%`) | `85.34%` | `5.56` / `4.46d` | `$327,749.00` | `8.93%` | `$12,029.32` | `+$38,905.41` (`#5`) |
| **`DEPT-PULM` Pulmonology & Respiratory** | `4` | `211` (`15.98%`) | `80.07%` | `5.54` / `4.55d` | `$489,344.00` | **`9.48%`** | `$10,626.54` | **`-$23,582.36` (`#6`)** |

- **`General Internal Medicine`** opera al **`96.12%`** de ocupación anual (el pico invernal llevó la ocupación total del pabellón a **`99.58%`** en `2026-01` y **`100.78%`** de saturación en `2026-02`), concentrando **`$800,538.00`** en costos por exceso de estancia, mientras **`Pulmonology & Respiratory`** registra la mayor tasa de reingreso (**`9.48%`**) y un déficit neto de **`-$23,582.36`**.

### 3. Pareto de Exceso de Estancia por MS-DRG y Focos de Reingreso (`dim_drg_procedure`)

| MS-DRG (`drg_code`) | Severidad (`CMW`) | Casos | `ALOS` / Est. (`Var.`) | Costo Exceso LOS (`Pareto`) | `Reingr. 30D %` | Costo / Caso | Margen Contrib. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`DRG-291` Heart Failure & Shock w/ MCC** | `High_MCC` (`1.48`) | `222` | `5.50` / `4.60d` (`+0.90d`) | **`$515,226.00`** (`18.71%`) | **`10.81%`** | `$11,077.14` | `+$221,750.57` |
| **`DRG-871` Septicemia or Severe Sepsis** | `High_MCC` (`1.88`) | `182` | `5.98` / `5.00d` (`+0.98d`) | `$434,770.00` (`15.79%`) | `6.59%` | `$11,783.73` | `+$54,023.76` |
| **`DRG-193` Simple Pneumonia & Pleurisy** | `High_MCC` (`1.32`) | `211` | `5.09` / `4.30d` (`+0.79d`) | `$370,129.00` (`13.44%`) | `9.48%` | `$8,736.76` | `+$78,107.05` |
| **`DRG-189` Pulmonary Edema & Resp. Fail.** | `High_MCC` (`1.41`) | `144` | `5.82` / `4.80d` (`+1.02d`) | `$369,402.00` (`13.41%`) | `8.33%` | `$11,369.76` | **`-$38,020.46`** |
| **`DRG-330` Major Bowel Proc. w/ CC** | `Moderate_CC` (`2.42`) | `174` | `5.64` / `5.10d` (`+0.54d`) | `$344,891.00` (`12.52%`) | `8.05%` | `$13,161.57` | **`+$309,493.07`** |
| **`DRG-065` Intracranial Hemorrhage / Stroke** | `High_MCC` (`1.56`) | `108` | `5.51` / `4.40d` (`+1.11d`) | `$314,778.00` (`11.43%`) | `7.41%` | `$11,858.99` | `+$14,249.98` |
| **`DRG-470` Major Hip & Knee Joint Repl.** | `Routine` (`1.95`) | `192` | `2.47` / `2.20d` (`+0.27d`) | `$283,510.00` (`10.29%`) | **`1.04%`** | **`$6,784.31`** | `+$223,607.35` |
| **`DRG-247` Percutaneous CV Proc. w/ Stent** | `Moderate_CC` (`2.15`) | `87` | `2.55` / `2.50d` (`+0.05d`) | `$121,200.00` (`4.40%`) | `1.15%` | `$7,780.68` | `+$155,109.14` |

- Cuatro GRDs médicos de alta severidad (`DRG-291`, `DRG-871`, `DRG-193`, `DRG-189`) concentran el **`61.35%`** (`$1,689,527.00`) de todo el costo por exceso de estancia; **`DRG-189` Falla Respiratoria** arroja pérdida neta (`-$38,020.46`) y **`DRG-291` Insuficiencia Cardíaca** lidera los reingresos a 30 días (**`10.81%`**).

### 4. Brecha de Reembolso y Margen de Contribución por Pagador (`dim_payer`)

| Pagador (`payer_code`) | Modelo Contractual | Casos (`Cuota`) | `Net Reimb. Ratio` | Tasa Glosa | Reemb. / Caso | Costo / Caso | Margen / Caso (`Total`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PAY-COMM` Commercial PPO Network** | `DRG_Fixed_Plus_Outlier` | `362` (`27.42%`) | **`51.20%`** | `2.21%` | **`$14,239.51`** | `$10,107.84` | **`+$4,131.67` (`+$1,495,663.91`)** |
| **`PAY-MCAR` Medicare Traditional FFS** | `DRG_Fixed` | **`395`** (`29.92%`) | `40.40%` | `2.53%` | `$11,550.58` | `$10,393.63` | `+$1,156.95` (`+$456,994.17`) |
| **`PAY-MADV` Medicare Advantage Plans** | `DRG_Fixed` | `268` (`20.30%`) | `38.05%` | `6.72%` | `$10,672.22` | `$10,206.09` | `+$466.13` (`+$124,923.30`) |
| **`PAY-MCAD` Medicaid Managed Care** | `Per_Diem_Capped` | `221` (`16.74%`) | `29.23%` | `11.31%` | `$8,487.38` | `$10,567.69` | **`-$2,080.31` (`-$459,749.60`)** |
| **`PAY-SELF` Self-Pay & Uninsured** | `Sliding_Fee_Charity` | `74` (`5.61%`) | **`9.15%`** | **`29.73%`** | `$2,704.44` | `$10,805.95` | **`-$8,101.50` (`-$599,511.32`)** |

- **`Commercial PPO`** (`27.42%` de los casos) aporta **`$1,495,663.91`** de margen positivo que subsidia las pérdidas en **`Medicaid Managed Care`** (`-$459,749.60`, `11.31%` de denegación) y **`Self-Pay & Uninsured`** (`-$599,511.32`, `9.15%` de recuperación neta).

---

## Vistas Ejecutivas del Dashboard

![Tasa de Ocupación por Departamento y Tendencia Mensual vs. Reingresos](./plots/01_capacity_alos_and_readmissions.png)

![Reembolso Neto vs. Costo por Pagador y Costo por Exceso LOS por MS-DRG](./plots/02_payer_reimbursement_and_drg_margin.png)

---

## Problemas Técnicos Encontrados y Cómo los Resolví

1. **Atribución de reingresos a 30 días por toda causa entre departamentos en DAX:** Evaluar `LEAD(admission_date)` dentro de un visual filtrado por `dim_department` o `dim_drg_procedure` omite reingresos cuando el paciente regresa por otra especialidad. Lo resolví en SQL calculando `LEAD()` dentro del CTE global `ReadmissionFlags` antes de cualquier `GROUP BY`, y en DAX limpiando el contexto de filtros en `fact_inpatient_admissions` y las cuatro dimensiones (`REMOVEFILTERS('dim_date')`, `REMOVEFILTERS('dim_department')`, `REMOVEFILTERS('dim_drg_procedure')`, `REMOVEFILTERS('dim_payer')`) al buscar el siguiente `admission_date >= CurrDischDate`.
2. **Aritmética de fechas neutral entre T-SQL y SQLite:** `DATEDIFF(DAY, ...)` en T-SQL no es válido en SQLite, mientras `julianday()` falla en SQL Server. Al incorporar un entero secuencial `day_seq` (`1..365`) en `dim_date`, la expresión `LEAD(adm_d.day_seq) - dis_d.day_seq` en `sql/02_analytical_sql_kpis.sql` se ejecuta de forma idéntica en SQLite y SQL Server sin modificar los scripts durante la verificación.
3. **Censura a la derecha en el mes de cierre (`2026-09`) y conflicto de `$` en Matplotlib:** Los egresos de finales de `2026-09` no disponen de 30 días posteriores dentro del corte FY2026 (`0.0%` aparente en `2026-09`), por lo que el gráfico trunca la serie de reingresos en `2026-08` para no distorsionar la lectura. Asimismo, etiquetas con doble `$` (p. ej. `$14.24K (+$4.13K margin)`) activaban el modo matemático de Matplotlib hasta desactivarlo con `plt.rcParams["text.parse_math"] = False`.

---

## Recomendaciones Operativas

1. **Acelerar altas post-agudas (`SNF`) en `DEPT-MED` y `DEPT-PULM`:** Enfocar rondas de gestión de caso y enlace con centros de rehabilitación desde el Día 2 en los cuatro GRDs principales (`DRG-291`, `DRG-871`, `DRG-193`, `DRG-189`, que concentran `$1.69M` o `61.35%` del costo por exceso) permite recuperar `~25%` de los días excedentes (`~330` días-cama), descongestionando `General Internal Medicine` (`96.12%` de ocupación) y revirtiendo el déficit de `Pulmonology` (`-$23.6K`).
2. **Implementar clínicas de transición para `DRG-291` y defensa concurrente de glosas en `PAY-MADV`/`PAY-MCAD`:** Priorizar telemonitoreo a 7 días en insuficiencia cardíaca (`DRG-291`, `10.81%` de reingreso) y auditoría concurrente de pertinencia médica en `Medicare Advantage` (`6.72%` de glosa) y `Medicaid Managed Care` (`11.31%`) protege el margen por caso y frena la fuga de ingresos.

---

## Carga en Power BI Desktop y Verificación SQL

- **Tablas Star Schema (CSV):** [`./data/`](./data/) (`dim_date.csv`, `dim_department.csv`, `dim_drg_procedure.csv`, `dim_payer.csv`, `fact_inpatient_admissions.csv`)
- **DDL T-SQL y Consultas Analíticas:** [`./sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql), [`./sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql)
- **Cargador Power Query (`M`):** [`./powerquery/load_star_schema.pq`](./powerquery/load_star_schema.pq) (apuntar parámetro `SourceFolder` a `./data`)
- **Librería de Medidas DAX:** [`./dax/kpi_measures.dax`](./dax/kpi_measures.dax)

```bash
python projects/03-hospital-inpatient-capacity-claims-bi/verify_bi_model.py
```

**Salida Verificada y Reproducible en Consola:**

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
