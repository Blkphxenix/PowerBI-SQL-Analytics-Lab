# Power BI & Analytical SQL Practice Lab

> **Idioma:** [English](./README.md) | **Español**

![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Repositorio práctico de **Business Intelligence, Modelado Dimensional (*Star Schema*), `DAX`, Power Query (`M`) y `T-SQL`** desarrollado por **Julián E. De La Cruz (`@Blkphxenix`)**, egresado de Analítica y Ciencia de Datos (**ITLA**).

Este repositorio reúne ejercicios prácticos de modelado dimensional y SQL analítico. Cada caso utiliza un **dataset sintético controlado y reproducible por semilla** para simular escenarios operativos realistas y conciliar cada indicador entre `T-SQL`, `Power Query (M)` y `DAX` (los datos sintéticos no representan registros reales de empresas).

---

## 1. Casos de Estudio Terminados — [`projects/`](./projects/)

| # | Caso de Estudio | Dominio | Entregables | Resultado del Escenario Simulado |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **[Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.es.md)** | `Retail & E-Commerce` | `T-SQL DDL & Window Queries` · `6 CSVs Star Schema` · `Power Query .pq` · `DAX .dax` | Simulación de `1,080` líneas retail (`34.01%` MC sobre `$365.5K` netos): modela cómo los descuentos apilados del `30%–40%` concentran el `72.84%` de la erosión unitaria y `3P Marketplace` comprime el MC a `7.95%` frente a `40.68%` en `BOPIS`. |
| **02** | **[Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning](./projects/02-commercial-banking-loan-delinquency-sql-bi/README.es.md)** | `Banca Comercial` | `T-SQL DDL & LAG() Queries` · `5 CSVs Snapshot` · `Power Query .pq` · `DAX .dax` | Simulación de `1,224` instantáneas crediticias (`$49.72M` EAD en `180` préstamos): concilia `11.25%` `PAR 30+`, `6.06%` `PAR 90+`, `$2.21M` de reserva `ECL` NIIF 9, *roll-rates* de `34.62%` (`30-a-60`) y `68.42%` (`60-a-90+`), y `3.94%` de rendimiento ajustado por riesgo (`0.56%` en `Trade & Fleet`). |
| **03** | **[Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement](./projects/03-hospital-inpatient-capacity-claims-bi/README.es.md)** | `Salud y Ciclo de Ingresos` | `T-SQL DDL & LEAD() Queries` · `5 CSVs Star Schema` · `Power Query .pq` · `DAX .dax` | Simulación de `1,320` egresos hospitalarios (`77.37%` ocupación en `23` camas; `96.12%` en `Internal Medicine`): concilia `4.92` vs. `4.19d` `ALOS` (`$2.75M` de costo por exceso LOS), `7.05%` de reingresos a 30 días (`LEAD()`), `39.09%` de reembolso neto y `+$1.02M` (`6.95%`) de margen. |

> **Desarrollo incremental:** Los próximos casos de práctica se incorporan progresivamente desde [`ROADMAP.md`](./ROADMAP.md) una vez validados.

---

## 2. Vista Diagnóstica de Resultados (Caso 01)

![Erosión Promocional y Márgenes por Canal](./projects/01-omnichannel-retail-margin-star-schema/plots/01_promo_erosion_and_channel_margins.png)

![Cuartiles de Utilidad Operativa por Tienda y Tendencia Mensual](./projects/01-omnichannel-retail-margin-star-schema/plots/02_store_profit_quartiles_and_monthly_trend.png)

---

## Cómo Cargar Cualquier Caso en Power BI Desktop

1. Importa las tablas `dim_*.csv` y `fact_*.csv` desde `projects/01-.../data/` en **Power BI Desktop** (o pega el script `powerquery/load_star_schema.pq` en el *Editor Avanzado* configurando `SourceFolder`).
2. Verifica en la **Vista de Modelo** las relaciones `1:*` unidireccionales y marca `dim_date` como *Tabla de Fechas*.
3. Añade las medidas de `dax/kpi_measures.dax` y concilia cada indicador frente a `sql/02_analytical_sql_kpis.sql`.

---

## Licencia

Distribuido bajo licencia [MIT](./LICENSE).
