# Power BI & Analytical SQL Practice Lab

> **Idioma:** [English](./README.md) | **Español**

![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Repositorio práctico de **Business Intelligence, Modelado Dimensional (*Star Schema*), `DAX`, Power Query (`M`) y `T-SQL`** desarrollado por **Julián E. De La Cruz (`@Blkphxenix`)** como parte de mi formación en Analítica y Ciencia de Datos en **ITLA**.

Este repositorio separa claramente **los casos terminados listos para revisar hoy** de la **cola semanal en desarrollo**.

---

## 1. Casos de Estudio Terminados — [`projects/`](./projects/)

| # | Caso de Estudio | Dominio | Entregables | Hallazgo Principal |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **[Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.es.md)** | `Retail & E-Commerce` | `T-SQL DDL & Window Queries` · `6 CSVs Star Schema` · `Power Query .pq` · `DAX .dax` | `34.01%` de margen de contribución sobre `$365.5K` netos; descuentos del `30%–40%` causan el `72.84%` de la erosión unitaria y `3P Marketplace` cae a `7.95%` MC vs `40.68%` en `BOPIS`. |

---

## 2. Vista Diagnóstica de Resultados (Caso 01)

![Erosión Promocional y Márgenes por Canal](./projects/01-omnichannel-retail-margin-star-schema/plots/01_promo_erosion_and_channel_margins.png)

![Cuartiles de Utilidad Operativa por Tienda y Tendencia Mensual](./projects/01-omnichannel-retail-margin-star-schema/plots/02_store_profit_quartiles_and_monthly_trend.png)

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

## Cómo Cargar Cualquier Caso en Power BI Desktop

1. Importa las tablas `dim_*.csv` y `fact_*.csv` desde `projects/01-.../data/` en **Power BI Desktop** (o pega el script `powerquery/load_star_schema.pq` en el *Editor Avanzado* configurando `SourceFolder`).
2. Verifica en la **Vista de Modelo** las relaciones `1:*` unidireccionales y marca `dim_date` como *Tabla de Fechas*.
3. Añade las medidas de `dax/kpi_measures.dax` y concilia cada indicador frente a `sql/02_analytical_sql_kpis.sql`.

---

## Licencia

Distribuido bajo licencia [MIT](./LICENSE).
