# Cartera de Crédito Comercial, Roll-Rates por Cohorte y Provisiones ECL en BI

> **Idioma:** [English](./README.md) | **Español**

![Track](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/T--SQL-LAG()%20%7C%20NTILE()%20%7C%20CTEs-336791?style=flat)
![ETL](https://img.shields.io/badge/Power%20Query-M%20Loader-181717?style=flat)
![Sample](https://img.shields.io/badge/sample-1%2C224%20simulated%20snapshots%20%7C%204%20dimensions-181717?style=flat)

> **Datos y Metodología:** Este caso utiliza un dataset generado sintéticamente por código (`seed = 20261228` en [`verify_bi_model.py`](./verify_bi_model.py)) para simular una cartera de crédito comercial en un entorno controlado y practicar modelado Star Schema de instantáneas periódicas (*periodic snapshot*), matrices de transición en T-SQL con funciones de ventana, limpieza en Power Query (`M`) y conciliación de Pérdida Crediticia Esperada (`ECL`) bajo NIIF 9 / IFRS 9 en DAX. Las cifras simuladas no representan registros reales de ninguna entidad financiera.

## Contexto del Problema

Los equipos de riesgo de crédito comercial necesitan monitorear las tasas de transición temprana (*roll-rates*), el deterioro por cosecha de originación (*vintages*) y las reservas de Pérdida Crediticia Esperada (`ECL = PD × LGD × EAD`) antes de que la mora mayor a `90 días` (`90+ DPD`) suspenda el devengo de intereses y erosione el margen financiero. Este caso construye un modelo **Star Schema de instantánea mensual** (`4` dimensiones conformadas y `1` tabla de hechos al grano préstamo-mes con **1,224 registros sobre 180 préstamos comerciales** entre `2025-10` y `2026-09`), integrado con **consultas T-SQL**, script parametrizado en **Power Query (`M`)** y librería de medidas **DAX** para conciliar `PAR 30 %`, `PAR 90 %`, `Roll-Rate 30-a-60 %`, reservas IFRS 9 por etapa y utilidad ajustada por riesgo por sucursal.

---

## Arquitectura Star Schema y Capa Semántica DAX

```text
dim_date (365 días)             ──┐
dim_branch (8 sucursales)       ──┤
dim_borrower_segment (5 niveles)──┼──► fact_loan_monthly_snapshots (1,224 filas)
dim_loan_product (5 productos)  ──┘    [Grano: 1 préstamo activo por cierre mensual]
```

- **Integridad Referencial (`0` llaves huérfanas):** Llaves subrogadas enteras (`date_key`, `branch_key`, `segment_key`, `product_key`) con relaciones `1:*` unidireccionales hacia `fact_loan_monthly_snapshots` ([`sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql)).
- **Lógica SQL y DAX destacada ([`sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql), [`dax/kpi_measures.dax`](./dax/kpi_measures.dax)):**
  - **Exposición Semi-Aditiva al Cierre:** `Total EAD $` y `Expected Credit Loss $` filtran al último corte visible (`MAX('fact_loan_monthly_snapshots'[date_key])`) para evitar sumar saldos repetidos a través de múltiples meses.
  - **Matriz de Transición de Mora (`LAG` vs. `EOMONTH`):** En SQL se aplica `LAG(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY year_month_int)`, conciliado 1:1 con la medida DAX `Roll-Rate 30-to-60 %` mediante `EOMONTH(CurrDate, -1)` y `REMOVEFILTERS`.
  - **Provisión ECL IFRS 9:** `SUMX('fact_loan_monthly_snapshots', ROUND(ead_usd * pd_12m * lgd_rate, 2))` evaluado sobre el último corte (`$2,208,087.63`).
  - **Rendimiento Ajustado por Riesgo (`Risk-Adjusted Yield %`):** `DIVIDE(12 * [Risk-Adjusted Net Income $], [Cumulative Exposure Months $])`, descontando costo de fondeo (`4.85%` anual) y cargo mensual de ECL, dejando los créditos en Etapa 3 (`90+ Default`) sin devengo de intereses (`$0`).

---

## Resultados Cuantitativos (Escenario Simulado — Conciliados entre SQL y DAX)

### 1. Cierre de Cartera (`2026-09`) y Economía Ajustada por Riesgo (12 Meses)

Sobre los `180` créditos comerciales activos al cierre simulado de `2026-09`, la Exposición al Incumplimiento (`EAD`) totalizó **`$49,718,728.60`**, con **`$5,592,822.07`** en mora `PAR 30+` (**`11.25%`**) y **`$3,012,683.52`** en mora crítica `PAR 90+` (**`6.06%`**). La reserva total IFRS 9 (`ECL`) cerró en **`$2,208,087.63`** (**`4.44%`** de cobertura), concentrada en un **`54.02%`** en Etapa 3 (`$1,192,883.51`), **`24.13%`** en Etapa 2 (`$532,820.99`) y **`21.85%`** en Etapa 1 (`$482,383.13`). Durante el período de 12 meses (`1,224` meses-préstamo), **`$3,315,769.48`** de ingresos por intereses (**`11.25%`** de rendimiento bruto) menos **`$1,429,352.59`** de fondeo y **`$725,959.25`** de cargos ECL generaron **`$1,160,457.64`** en ingreso neto ajustado por riesgo (**`3.94%`** anualizado).

### 2. Matriz de Transición de Mora (`LAG` Roll-Rates y Curas, `n = 1,044` Transiciones)

| Tramo Mes `t-1` | Obs. Previas | A `Current` | A `30 DPD` | A `60 DPD` | A `90+ Default` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Current`** | `957` | **`95.30%`** (`912`) | `4.70%` (`45`) | `0.00%` (`0`) | `0.00%` (`0`) |
| **`30 DPD`** | `52` | **`38.46%`** (`20` Cura) | `26.92%` (`14`) | **`34.62%`** (`18` Deterioro) | `0.00%` (`0`) |
| **`60 DPD`** | `19` | `0.00%` (`0`) | `5.26%` (`1` Cura) | `26.32%` (`5`) | **`68.42%`** (`13` Default) |
| **`90+ Default`** | `16` | `0.00%` (`0`) | `0.00%` (`0`) | `12.50%` (`2` Reest.) | **`87.50%`** (`14` Persiste) |

- Una vez que un crédito alcanza `60 DPD`, el **`68.42%`** de las observaciones migra a `90+ Default` al mes siguiente (`68.68%` ponderado por EAD), mientras que la gestión temprana en `30 DPD` logra recuperar el **`38.46%`** hacia `Current` (`42.13%` por EAD).

### 3. Divergencia en Curvas de Cosecha (`MOB`)

- La relajación de criterios de originación modelada en `2026-Q1` y `2026-Q2` aceleró la morosidad temprana: al mes `MOB 5`, **`2026-Q2`** alcanzó **`25.39%` `PAR 30+`** (`15.37%` `PAR 90+`, `10.00%` de cobertura ECL) frente a **`9.32%` `PAR 30+`** (`1.04%` `PAR 90+`) en la cosecha base **`2025-Q4`** a la misma madurez.
- De forma análoga, **`2026-Q1`** registró **`13.63%` `PAR 30+`** en `MOB 6` y **`25.30%`** en `MOB 8` (`17.04%` `PAR 90+`), superando ampliamente a `2025-Q4` (`4.70%` en `MOB 6`, `10.34%` en `MOB 8`).

### 4. Calidad Crediticia por Segmento (`dim_borrower_segment`)

| Segmento (`segment_code`) | Nivel Riesgo | EAD Cierre (`Cuota`) | `PAR 30 %` | `PAR 90 %` | ECL (`Cobertura`) | Tasa Bruta | Rend. Ajust. Riesgo |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`SEG-AGRI` Agribusiness and Export** | `Near_Prime` | `$9,723,259.41` (`19.56%`) | `4.76%` | `2.44%` | `$168,221.76` (`1.73%`) | `11.69%` | **`5.47%`** |
| **`SEG-CORP` Mid-Market Corporate** | `Prime` | **`$16,427,649.15`** (`33.04%`) | `5.46%` | `5.46%` | `$430,162.18` (`2.62%`) | `10.33%` | **`4.42%`** |
| **`SEG-CRE` Commercial Real Estate** | `Standard` | `$13,080,598.42` (`26.31%`) | `13.84%` | `7.10%` | `$550,637.51` (`4.21%`) | `10.80%` | `3.86%` |
| **`SEG-SME` SME Working Capital** | `Watchlist` | `$7,314,845.85` (`14.71%`) | `19.85%` | `8.23%` | **`$622,586.02`** (`8.51%`) | `12.66%` | `2.30%` |
| **`SEG-TRD` Trade and Fleet Operators** | `Subprime` | `$3,172,375.77` (`6.38%`) | **`30.62%`** | **`10.95%`** | `$436,480.16` (**`13.76%`**) | **`13.78%`** | **`0.56%`** |

- **`Trade and Fleet Operators`** cobra la tasa bruta más alta (**`13.78%`**), pero entrega el menor retorno ajustado por riesgo (**`0.56%`**, `$9,563.54` en 12 meses) tras absorber **`13.76%`** de cobertura ECL y suspensión de intereses; junto con **`SME Working Capital`**, concentran el `21.09%` del EAD y consumen el **`47.96%`** (`$1,059,066.18`) de toda la reserva ECL.

### 5. Cuartiles de Utilidad Ajustada por Riesgo por Sucursal (`NTILE(4)`)

| Sucursal (`branch_code`) | Nivel (`Región`) | EAD Cierre | `PAR 30 %` | `PAR 90 %` | Rend. Ajust. | Gasto Ops. 12M | Utilidad Neta Ajust. (`Q`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`BRN-01` SDQ Corporate Tower Hub** | `Corporate_Hub` (`Metro`) | **`$10,920,273.43`** | `7.02%` | `5.10%` | **`5.06%`** | `$138,000` | **`+$189,959.13` (`Q1`)** |
| **`BRN-06` Punta Cana Hospitality Center** | `Commercial_Center` (`East`) | `$7,223,295.16` | `8.72%` | `2.52%` | `4.34%` | `$88,800` | **`+$96,130.66` (`Q1`)** |
| **`BRN-08` Puerto Plata Port Desk** | `Regional_Desk` (`North`) | `$4,365,364.73` | `12.53%` | `0.00%` | `4.60%` | `$58,800` | `+$81,643.31` (`Q2`) |
| **`BRN-05` La Vega Agro-Credit Desk** | `Regional_Desk` (`North`) | `$4,099,568.33` | **`3.98%`** | `0.00%` | `4.79%` | `$57,600` | `+$72,034.23` (`Q2`) |
| **`BRN-03` Naco Mid-Market Desk** | `Commercial_Center` (`Metro`) | `$4,812,513.54` | `18.76%` | `3.68%` | `4.59%` | `$100,800` | `+$29,594.55` (`Q3`) |
| **`BRN-02` Piantini Commercial Center** | `Commercial_Center` (`Metro`) | `$7,642,361.33` | `11.17%` | `9.51%` | `3.46%` | `$110,400` | `+$23,372.93` (`Q3`) |
| **`BRN-04` Santiago Cibao Hub** | `Corporate_Hub` (`North`) | `$7,465,808.57` | `6.42%` | `6.42%` | `2.97%` | `$117,600` | `+$11,701.75` (`Q4`) |
| **`BRN-07` San Pedro Trade Desk** | `Regional_Desk` (`East`) | `$3,189,543.51` | **`39.20%`** | **`27.92%`** | **`-0.84%`** | `$62,400` | **`-$78,378.92` (`Q4`)** |

- La utilidad neta consolidada de sucursales tras `$734,400.00` de gasto operativo anual cerró en **`$426,057.64`**, lastrada por **`BRN-07` San Pedro Trade Desk** (`39.20%` `PAR 30+`, `27.92%` `PAR 90+`, `-$78,378.92` de pérdida).

---

## Vistas Ejecutivas del Dashboard

![Matriz de Transición de Mora y Curvas PAR 30+ por Cosecha](./plots/01_delinquency_roll_rates_and_vintage_par.png)

![Rendimiento Ajustado por Riesgo por Segmento y Cuartiles por Sucursal](./plots/02_ecl_provisioning_and_branch_yield.png)

---

## Problemas Técnicos Encontrados y Cómo los Resolví

1. **Agregación semi-aditiva en instantáneas mensuales (`EAD` y `ECL`):** Sumar `ead_usd` directamente sobre las `1,224` filas inflaba la cartera a `$354.59M` (`12` meses de saldos superpuestos) frente a los `$49.72M` reales del cierre. Lo resolví separando `MAX(date_key)` en el CTE `LatestMonth` para saldos de balance y `FlowTotals` para flujos de 12 meses en SQL, y anclando las medidas de saldo en DAX con `CALCULATE(..., 'dim_date'[date_key] = MAX('fact_loan_monthly_snapshots'[date_key]))`.
2. **Desviación por redondeo por fila en `SUMX` de `ECL`:** Al conciliar `SUM(ecl_provision_usd)` (redondeado a 2 decimales por préstamo) frente a `SUMX(..., ead_usd * pd_12m * lgd_rate)` sin redondeo intermedio, se acumuló una diferencia menor entre los `180` créditos. Envolver el cálculo unitario en `ROUND(..., 2)` dentro de la medida DAX `Expected Credit Loss $` garantizó coincidencia exacta al centavo (`$2,208,087.63`).
3. **Cálculo de *roll-rates* en DAX sobre Star Schema puro sin columnas precalculadas:** SQL resuelve `LAG(dpd_bucket) OVER (PARTITION BY loan_id ORDER BY year_month_int)` de forma nativa, mientras que DAX carece de una función `LAG` directa sobre particiones arbitrarias. Implementé `Roll-Rate 30-to-60 %` y `Roll-Rate 60-to-90+ %` usando `EOMONTH(RELATED('dim_date'[full_date]), -1)` junto con `REMOVEFILTERS('fact_loan_monthly_snapshots')` y `REMOVEFILTERS('dim_date')`, conciliando exactamente `34.62%` y `68.42%`.

---

## Recomendaciones Operativas

1. **Endurecer requisitos de garantía en `SEG-TRD` y `SEG-SME`:** Exigir cobertura colateral mínima (`LGD <= 0.45`) o fianzas solidarias en renovaciones de `Trade and Fleet` y `SME Working Capital`, buscando reducir `PAR 30+` desde `30.62%`/`19.85%` hacia `<10%` para recuperar el rendimiento ajustado sobre el promedio de cartera (`3.94%`).
2. **Activar cobranza preventiva temprana en `15–30 DPD` e intervenir `BRN-07`:** Dado que el `38.46%` de los créditos en `30 DPD` se normaliza mientras que el `68.42%` en `60 DPD` cae en `90+ Default`, adelantar los acuerdos de gestión a `30 DPD` —y suspender nuevas originaciones `PRD-UNSC` en **`BRN-07` San Pedro Trade Desk** (`27.92%` `PAR 90+`, `-$78,378.92`)— frena la migración a Etapa 3 sin devengo.

---

## Carga en Power BI Desktop y Verificación SQL

- **Tablas Star Schema (CSV):** [`./data/`](./data/) (`dim_date.csv`, `dim_branch.csv`, `dim_borrower_segment.csv`, `dim_loan_product.csv`, `fact_loan_monthly_snapshots.csv`)
- **DDL T-SQL y Consultas Analíticas:** [`./sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql), [`./sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql)
- **Cargador Power Query (`M`):** [`./powerquery/load_star_schema.pq`](./powerquery/load_star_schema.pq) (apuntar parámetro `SourceFolder` a `./data`)
- **Librería de Medidas DAX:** [`./dax/kpi_measures.dax`](./dax/kpi_measures.dax)

```bash
python projects/02-commercial-banking-loan-delinquency-sql-bi/verify_bi_model.py
```

**Salida Verificada y Reproducible en Consola:**

```json
{
  "total_snapshots": 1224,
  "distinct_loans_originated": 180,
  "latest_active_loans": 180,
  "latest_total_ead_usd": 49718728.6,
  "latest_par_30_balance_usd": 5592822.07,
  "latest_par_30_pct": 11.25,
  "latest_par_90_balance_usd": 3012683.52,
  "latest_par_90_pct": 6.06,
  "latest_total_ecl_usd": 2208087.63,
  "latest_ecl_coverage_pct": 4.44,
  "latest_stage1_ecl_usd": 482383.13,
  "latest_stage2_ecl_usd": 532820.99,
  "latest_stage3_ecl_usd": 1192883.51,
  "interest_income_12m_usd": 3315769.48,
  "funding_cost_12m_usd": 1429352.59,
  "ecl_charge_12m_usd": 725959.25,
  "risk_adjusted_net_income_12m_usd": 1160457.64,
  "annualized_gross_yield_pct": 11.25,
  "annualized_risk_adjusted_yield_pct": 3.94
}
{
  "dax_latest_ead_usd": 49718728.6,
  "dax_par_30_pct": 11.25,
  "dax_par_90_pct": 6.06,
  "dax_ecl_usd": 2208087.63,
  "dax_risk_adjusted_yield_pct": 3.94,
  "roll_rate_30_to_60_pct": 34.62,
  "roll_rate_60_to_90_pct": 68.42,
  "cure_rate_30_to_current_pct": 38.46
}
Total Branch Risk-Adjusted Profit ($): 426057.64
```
