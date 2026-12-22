# Power BI & Analytical SQL Portfolio Lab

> **Idioma:** [English](./README.md) | **Español**

![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%7C%20CTEs%20%7C%20Window%20Functions-336791?style=flat)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20ETL-181717?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Portafolio práctico de **Business Intelligence, Modelado Dimensional (*Star Schema*), SQL Analítico, Power Query (`M`) y `DAX`** desarrollado por **Julián E. De La Cruz (`@Blkphxenix`)**.

Cada caso de estudio resuelve un problema de negocio de principio a fin, desde la capa relacional en SQL hasta el modelo semántico ejecutivo para Power BI, con cifras conciliadas entre SQL y DAX:

1. **Capa de SQL Analítico (`sql/`)** — Esquemas `DDL`, vistas dimensionales, `CTEs`, *Window Functions* (`LAG`, `LEAD`, `NTILE`, `DENSE_RANK`, ventanas móviles) y consultas de conciliación de KPIs.
2. **Modelo Dimensional Star Schema (`data/`)** — Tablas conformadas de dimensión (`dim_*`) y hechos (`fact_*`) en CSV (`1:*`, cero llaves huérfanas) listas para importar en **Power BI Desktop**.
3. **Transformaciones Power Query (`powerquery/`)** — Scripts `M` parametrizados para tipado estricto, llaves subrogadas y *query folding*.
4. **Librería Semántica DAX (`dax/`)** — Medidas base, modificadores de contexto con `CALCULATE`, inteligencia de tiempo (`YoY`, `MoM`, promedios móviles), puentes de variación y formato condicional dinámico.
5. **Vistas Ejecutivas y Diagnósticas (`plots/`)** — Previsualizaciones a `200 DPI` del tablero ejecutivo y hallazgos verificados programáticamente.

---

## Catálogo de Casos de Estudio (Plan de 7 Proyectos)

Consulta [`ROADMAP.md`](./ROADMAP.md) para ver el detalle arquitectónico y el estado de avance.

| # | Caso de Estudio | Dominio | Enfoque SQL & BI | Estado |
| :-: | :--- | :--- | :--- | :---: |
| **01** | [Omnichannel Retail Margin, Promo Erosion & Store Performance](./projects/01-omnichannel-retail-margin-star-schema/README.es.md) | `Retail & E-Commerce` | `Star Schema` · `DAX` · `T-SQL` · `Power Query` | **Completado** (`34.01%` MC sobre `$365.5K` netos; promos `30%–40%` concentran `72.84%` de `$72.1K` de erosión; `3P Marketplace` cae a `7.95%` MC vs `40.68%` `BOPIS`) |
| **02** | Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning | `Banca & Crédito` | `Cohort Vintage SQL` · `Tramos de Mora` · `DAX Risk KPIs` | `Pendiente` |
| **03** | Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement | `Salud / Healthcare BI` | `Star Schema` · `ALOS & Ocupación DAX` · `Claims SQL` | `Pendiente` |
| **04** | Manufacturing Plant OEE, Scrap Variance & Supplier OTIF Scorecard | `Manufactura & Supply Chain` | `Constelación de Hechos` · `OEE DAX` · `Pareto SQL` | `Pendiente` |
| **05** | B2B Telecom ARR Waterfall Bridge, Net Dollar Retention & Cohort Churn | `Telecom / Ingresos Recurrentes` | `Puente MRR SQL` · `NDR / GRR DAX` · `Retención Cohorte` | `Pendiente` |
| **06** | Regional 3PL Fleet Utilization, On-Time Delivery SLA & Cost-per-Mile | `Logística & Transporte` | `SLA Rutas SQL` · `Variación Combustible DAX` · `Power Query M` | `Pendiente` |
| **07** | Corporate FP&A Consolidated P&L, Budget vs. Actual & Cash Conversion | `Finanzas Corporativas (FP&A)` | `Jerarquía Contable DAX` · `BvA Variance SQL` · `DSO / DPO` | `Pendiente` |

---

## Estructura del Repositorio

```text
PowerBI-SQL-Analytics-Lab/
├── shared/
│   ├── sql/00_conformed_dim_date_tsql.sql       # Dimensión calendario y fiscal reutilizable en T-SQL
│   └── dax/00_time_intelligence_patterns.dax    # Plantillas estándar de inteligencia de tiempo y variación en DAX
├── projects/
│   └── 0X-<project-slug>/
│       ├── README.md                            # Reporte técnico y guía de modelado Power BI (Inglés)
│       ├── README.es.md                         # Reporte técnico y guía de modelado Power BI (Español)
│       ├── data/                                # Tablas Star Schema en CSV (dim_* y fact_*)
│       ├── sql/                                 # DDL, vistas y consultas analíticas SQL
│       ├── dax/                                 # Librería de medidas (.dax) organizada por carpetas
│       ├── powerquery/                          # Scripts Power Query M (.pq) parametrizados
│       └── plots/                               # Vistas ejecutivas del dashboard a 200 DPI
└── ROADMAP.md                                   # Hoja de ruta de los 7 trabajos
```

---

## Cómo Cargar Cualquier Caso en Power BI Desktop

1. Abre **Power BI Desktop** e importa los archivos `dim_*.csv` y `fact_*.csv` de `projects/<caso>/data/` (o pega el script `.pq` de `powerquery/` en el *Editor Avanzado* ajustando el parámetro `SourceFolder`).
2. En la **Vista de Modelo**, verifica las relaciones `1:*` unidireccionales desde cada `dim_*` hacia `fact_*` y marca `dim_date` como *Tabla de Fechas*.
3. Crea una tabla `_Measures` y copia las medidas de `projects/<caso>/dax/` para reproducir exactamente los indicadores conciliados por la suite SQL.

---

## Licencia

Distribuido bajo licencia [MIT](./LICENSE).
