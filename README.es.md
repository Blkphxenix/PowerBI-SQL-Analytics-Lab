# Power BI & Analytical SQL Practice Lab

> **Idioma:** [English](./README.md) | **Español**

![Power BI](https://img.shields.io/badge/Power%20BI-.pbix%20%7C%20Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Repositorio práctico de **Power BI (`.pbix`), Modelado Dimensional (*Star Schema*), `DAX`, Power Query (`M`) y `T-SQL`** desarrollado por **Julián E. De La Cruz (`@Blkphxenix`)** como parte de mi formación en Analítica y Ciencia de Datos en **ITLA**.

Este repositorio separa claramente **los trabajos terminados que puedes abrir hoy mismo** (archivos `.pbix` reales, capturas de Power BI Desktop y casos SQL + DAX conciliados) de la **cola semanal en desarrollo**.

---

## 1. Trabajos Terminados

### A. Libros Nativos de Power BI Desktop (`.pbix`) — [`pbix-workbooks/`](./pbix-workbooks/)

| Práctica | Archivo | Enfoque | Problema Real Resuelto |
| :--- | :--- | :--- | :--- |
| **Limpieza de Ventas 2023 en Power Query** | [`01_PowerQuery_Sales_Cleaning_2023.pbix`](./pbix-workbooks/01_PowerQuery_Sales_Cleaning_2023.pbix) | `Power Query (M)` · Calidad del Dato | Depuración de 493 filas crudas (encabezados desplazados, valores `"1"`/`"No"` mezclados en `Pagado` y espacios sobrantes) hasta lograr **100% Válido / 0% Error**. |
| **Modelado Estrella y Propagación de Filtros** | [`02_Star_Schema_Relationships_Model.pbix`](./pbix-workbooks/02_Star_Schema_Relationships_Model.pbix) | `Vista de Modelo` · `1:*` Star Schema | Corrección de totales repetidos sin filtrar mediante homologación de llaves y relaciones `1:*` unidireccionales (`RD$ 129,750` conciliados). |
| **Reporte Retail con Tarjetas KPI en DAX** | [`03_Retail_DAX_KPI_Cards_Report.pbix`](./pbix-workbooks/03_Retail_DAX_KPI_Cards_Report.pbix) | `Medidas DAX` · Diseño de Reporte | Sustitución de sumas implícitas por medidas explícitas (`SUM`, `COUNT`, `DISTINCTCOUNT`, `AVERAGE`, `MAX`, `MIN`) sobre `RD$ 687,800` en ventas. |

### B. Casos Integrales SQL + Star Schema + DAX — [`projects/`](./projects/)

| # | Caso de Estudio | Dominio | Entregables | Hallazgo Principal |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **[Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.es.md)** | `Retail & E-Commerce` | `T-SQL DDL & Window Queries` · `6 CSVs Star Schema` · `Power Query .pq` · `DAX .dax` | `34.01%` de margen de contribución sobre `$365.5K` netos; descuentos del `30%–40%` causan el `72.84%` de la erosión unitaria y `3P Marketplace` cae a `7.95%` MC vs `40.68%` en `BOPIS`. |

---

## 2. Capturas de Dashboards y Modelos

### Power BI Desktop Nativo — Vista de Modelo Estrella y Reporte DAX
![Vista de Modelo Estrella en Power BI Desktop](./pbix-workbooks/screenshots/02_powerbi_star_schema_model_view.png)

![Reporte de Tarjetas KPI en DAX](./pbix-workbooks/screenshots/04_powerbi_retail_dax_kpi_report.png)

### Caso 01 — Erosión Promocional y Margen por Canal
![Erosión Promocional y Márgenes por Canal](./projects/01-omnichannel-retail-margin-star-schema/plots/01_promo_erosion_and_channel_margins.png)

---

## 3. En Desarrollo / Planificados ([`ROADMAP.md`](./ROADMAP.md))

Los siguientes 6 casos de práctica SQL + Power BI se van construyendo de a 1 por semana para revisar y validar cada modelo por separado:

- [ ] **02 — Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning** *(Siguiente en cola)*
- [ ] **03 — Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement** *(Planificado)*
- [ ] **04 — Manufacturing Plant OEE, Scrap Variance & Supplier OTIF Scorecard** *(Planificado)*
- [ ] **05 — B2B Telecom ARR Waterfall Bridge, Net Dollar Retention & Cohort Churn** *(Planificado)*
- [ ] **06 — Regional 3PL Fleet Utilization, On-Time Delivery SLA & Cost-per-Mile** *(Planificado)*
- [ ] **07 — Corporate FP&A Consolidated P&L, Budget vs. Actual & Cash Conversion** *(Planificado)*

---

## Licencia

Distribuido bajo licencia [MIT](./LICENSE).
