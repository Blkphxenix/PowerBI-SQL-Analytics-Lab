# Omnichannel Retail Margin, Promo Erosion & Store Performance BI

> **Idioma:** [English](./README.md) | **Español**

![Track](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%7C%20DAX-E60012?style=flat&logo=powerbi&logoColor=white)
![SQL](https://img.shields.io/badge/T--SQL-CTEs%20%7C%20Window%20Functions-336791?style=flat)
![ETL](https://img.shields.io/badge/Power%20Query-M%20Loader-181717?style=flat)
![Sample](https://img.shields.io/badge/sample-1%2C080%20simulated%20lines%20%7C%205%20dimensions-181717?style=flat)

> **Datos y Metodología:** Este caso utiliza un dataset generado sintéticamente por código (`seed = 20261221` en [`verify_bi_model.py`](./verify_bi_model.py)) para simular operaciones minoristas omnicanal en un entorno controlado y practicar modelado Star Schema, funciones de ventana en T-SQL, Power Query (`M`) y conciliación de medidas DAX. Las cifras simuladas no representan registros reales de ninguna empresa.

## Contexto del Problema

Las cadenas minoristas omnicanal que combinan tiendas físicas (`In-Store POS`, `BOPIS`), canal propio (`Direct Web & App`) y `3P Marketplace` suelen sufrir erosión silenciosa de rentabilidad cuando impulsan volumen mediante cupones apilados y canales externos con altas comisiones y devoluciones. Este caso construye un modelo **Star Schema** de extremo a extremo (`5` dimensiones conformadas y `1` tabla de hechos al grano de línea de pedido con **1,080 registros / 829 órdenes** entre `2026-04-01` y `2026-09-30`), integrado con **consultas T-SQL**, script parametrizado de **Power Query (`M`)** y librería de medidas **DAX** para cuantificar la erosión promocional por unidad, el arrastre logístico por canal y la utilidad operativa por tienda tras renta fija asignada.

---

## Arquitectura Star Schema y Capa Semántica DAX

```text
dim_date (183 días)          ──┐
dim_store (8 tiendas)        ──┤
dim_product (16 SKUs)        ──┼──► fact_retail_sales (1,080 líneas)
dim_channel (4 canales)      ──┤    [Grano: 1 línea de orden completada]
dim_promotion (5 mecánicas)  ──┘
```

- **Integridad Referencial (`0` llaves huérfanas):** Llaves subrogadas enteras (`date_key`, `store_key`, `product_key`, `channel_key`, `promo_key`) con relaciones `1:*` unidireccionales hacia `fact_retail_sales` ([`sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql)).
- **Medidas DAX destacadas ([`dax/kpi_measures.dax`](./dax/kpi_measures.dax)):**
  - `Contribution Margin % = DIVIDE([Contribution Margin $], [Net Sales $])`
  - `Full-Price Baseline CM per Unit $ = CALCULATE([CM per Unit $], REMOVEFILTERS('dim_promotion'), 'dim_promotion'[promo_code] = "PRM-NONE")`
  - `Promo Unit Margin Erosion $` — Iterador `SUMX` que compara el margen de contribución unitario de cada mecánica promocional frente a la línea base sin descuento (`$91.89/unidad`).
  - `Store Operating Profit $ = [Contribution Margin $] - [Allocated Store Rent $]` (ajustado dinámicamente por los meses visibles en `dim_date[year_month]`).

---

## Resultados Cuantitativos (Conciliados entre SQL y DAX)

### 1. Puente Ejecutivo Bruto-a-Neto (`n = 1,080` líneas | `2,137` unidades)

Sobre **`$462,598.00`** en ventas brutas a precio de lista, los descuentos promocionales restaron **`$67,132.20`** (**`14.51%`** de profundidad efectiva) y los reembolsos por devolución restaron **`$29,959.70`** (`8.89%` de tasa de devolución), dejando **`$365,506.10`** en ventas netas. Tras descontar **`$215,468.17`** de `COGS` (**`$150,037.93`** de margen bruto, **`41.05%`**) y **`$25,718.23`** en costos variables de *fulfillment*, el margen de contribución alcanzó **`$124,319.70`** (**`34.01%`**). Descontando **`$98,700.00`** de renta fija semestral, la utilidad operativa consolidada cerró en **`$25,619.70`**.

### 2. Erosión de Margen por Mecánica Promocional (`dim_promotion`)

| Código y Mecánica Promocional | Líneas (`Unid.`) | Venta Bruta | Descuento Real | Venta Neta | Margen Contrib. (`%`) | MC / Unid. | Erosión Unitaria vs. Base |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PRM-NONE` Full-Price Everyday** | `423` (`797`) | `$172,692.00` | `0.00%` | `$165,221.00` | **`$73,239.21` (`44.33%`)** | **`$91.89`** | `$0.00` *(Base)* |
| **`PRM-VIP10` Loyalty Tier 10%** | `168` (`311`) | `$70,198.00` | `10.38%` | `$57,783.86` | `$20,900.85` (`36.17%`) | `$67.21` | `$7,678.06` |
| **`PRM-BND15` Workspace Bundle 15%** | `180` (`378`) | `$81,861.00` | `15.34%` | `$66,543.88` | `$22,846.31` (`34.33%`) | `$60.44` | `$11,889.48` |
| **`PRM-FLS30` Flash Clearance 30%** | `187` (`399`) | `$82,505.00` | `30.35%` | `$49,681.38` | `$7,697.90` (`15.49%`) | `$19.29` | **`$28,967.65`** |
| **`PRM-CPN40` Stacked Influencer 40%** | `122` (`252`) | `$55,342.00` | `40.20%` | `$26,275.98` | **`-$364.57` (`-1.39%`)** | **`-$1.45`** | **`$23,521.76`** |

- Las liquidaciones profundas (`PRM-FLS30` + `PRM-CPN40`) concentran el **`72.84%`** (`$52,489.41` de `$72,056.95`) de toda la erosión unitaria respecto al precio lleno; `Stacked Influencer 40%` destruye margen neto en cada unidad despachada (**`-$1.45/unidad`**).

### 3. Economía Unitaria por Canal (`dim_channel`)

| Canal | Líneas (`Unid.`) | Venta Neta (`Cuota`) | Devoluciones | Costo Fulfillment | Margen Contrib. | MC (`%`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CHN-BOPIS` Buy Online Pick Up In-Store** | `186` (`383`) | `$66,595.43` (`18.22%`) | **`4.30%`** | `$2,255.48` | `$27,089.06` | **`40.68%`** |
| **`CHN-POS` In-Store POS** | `430` (`827`) | **`$153,233.31`** (`41.92%`) | `5.35%` | `$2,698.59` | **`$61,757.46`** | **`40.30%`** |
| **`CHN-WEB` Direct Web & App** | `284` (`569`) | `$95,646.59` (`26.17%`) | `8.10%` | `$8,430.45` | `$31,493.26` | `32.93%` |
| **`CHN-MKT` 3P Marketplace** | `180` (`358`) | `$50,030.77` (`13.69%`) | **`23.33%`** | **`$12,333.71`** | **`$3,979.92`** | **`7.95%`** |

- **`3P Marketplace`** representa el `13.69%` de las ventas netas pero apenas aporta el **`3.20%`** (`$3,979.92`) del margen de contribución total debido a su comisión del `18.50%` (`47.96%` del gasto logístico total) combinada con **`23.33%`** de devoluciones (**5.43×** frente a `BOPIS`).

### 4. Cuartiles de Utilidad Operativa por Tienda (`NTILE(4)`) y Pareto ABC (`SUM OVER`)

| Tienda (`store_code`) | Formato (`Región`) | Venta Neta | Venta / SqFt | Prof. Descuento | Margen Contrib. (`%`) | Renta 6M | Utilidad Operativa (`Cuartil`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`STR-04` Santiago Cibao Hub** | `Flagship` (`North`) | `$60,255.05` | `$10.21` | `13.97%` | `$21,969.83` (`36.46%`) | `$12,300` | **`+$9,669.83` (`Q1`)** |
| **`STR-02` SDQ BlueMall Anchor** | `Mall_Anchor` (`Metro`) | `$57,398.26` | `$10.63` | **`10.47%`** | `$22,667.10` (**`39.49%`**) | `$14,100` | **`+$8,567.10` (`Q1`)** |
| **`STR-01` SDQ Agora Flagship** | `Flagship` (`Metro`) | **`$66,928.46`** | `$9.84` | `14.07%` | **`$23,874.68`** (`35.67%`) | `$15,900` | `+$7,974.68` (`Q2`) |
| **`STR-06` San Isidro E-Fulfillment** | `Dark_Store` (`Metro`) | `$56,302.52` | `$7.51` | `14.13%` | `$16,647.57` (`29.57%`) | `$10,500` | `+$6,147.57` (`Q2`) |
| **`STR-05` Punta Cana Resort Plaza** | `Mall_Anchor` (`East`) | `$46,271.91` | `$9.64` | `12.85%` | `$16,378.29` (`35.40%`) | `$12,600` | `+$3,778.29` (`Q3`) |
| **`STR-03` Piantini Urban Express** | `Urban_Express` (`Metro`) | `$33,800.83` | **`$13.00`** | `14.41%` | `$11,444.21` (`33.86%`) | `$8,700` | `+$2,744.21` (`Q3`) |
| **`STR-07` La Romana Coastal Outlet** | `Urban_Express` (`East`) | `$20,587.01` | `$6.06` | `21.82%` | `$6,091.44` (`29.59%`) | `$11,700` | **`-$5,608.56` (`Q4`)** |
| **`STR-08` Puerto Plata Harbor Mall** | `Mall_Anchor` (`North`) | `$23,962.06` | `$5.21` | **`21.83%`** | `$5,246.58` (**`21.90%`**) | `$12,900` | **`-$7,653.42` (`Q4`)** |

- **Concentración ABC de SKUs:** De los `16` SKUs, **`5` productos Clase A** (`SKU-102`, `SKU-101`, `SKU-105`, `SKU-104`, `SKU-103`) generan el **`68.86%`** (`$85,608.11`) del margen de contribución (`5` Clase B = `20.99%`; `6` Clase C = `10.15%`).
- **Evolución Mensual:** Las ventas alcanzaron su pico en `2026-07` con **`$72,160.97`** (`+32.75%` MoM, `$25,660.67` MC con `13.20%` de descuento), antes de que el incremento promocional de agosto–septiembre (`16.29%–16.85%`) comprimiera el margen de contribución de `35.56%` a `31.65%–33.90%`.

---

## Vistas Ejecutivas del Dashboard

![Erosión Promocional y Margen de Contribución por Canal](./plots/01_promo_erosion_and_channel_margins.png)

![Cuartiles de Utilidad Operativa por Tienda y Tendencia Mensual](./plots/02_store_profit_quartiles_and_monthly_trend.png)

---

## Problemas Técnicos Encontrados y Cómo los Resolví

1. **Multiplicación indebida (*fan-out*) de la renta fija por tienda:** Cruzar `dim_store[monthly_rent_usd]` directamente al grano de línea de pedido (`1,080` filas) duplicaba la renta fija cada vez que una tienda registraba varias ventas en el mismo mes. Lo resolví calculando los meses activos (`COUNT(DISTINCT year_month)`) en un `CTE` al grano de tienda en SQL, y usando `SUMX(VALUES('dim_store'[store_key]), MAX('dim_store'[monthly_rent_usd]) * DISTINCTCOUNT('dim_date'[year_month]))` en DAX.
2. **Promedio simple vs. ponderado en profundidad de descuento:** Un `AVERAGE` simple del porcentaje promocional subestimaba el peso monetario de los cupones del `30%–40%` sobre productos caros (`$320–$540`). Usar `DIVIDE([Promo Discount $], [Gross Sales $])` concilió exactamente SQL y DAX en `14.51%`.
3. **Alcance de alias en `ORDER BY` entre T-SQL y SQLite:** Al validar la Consulta 2 en SQLite, `ORDER BY a.contribution_margin_pct` falló porque ese alias nacía en el `SELECT` externo mientras el `CTE` exponía `cm_pct`. Ajustarlo a `a.cm_pct` dejó la consulta compatible en ambos motores.

---

## Recomendaciones Operativas

1. **Eliminación de cupones apilados (`PRM-CPN40`) y depuración de catálogo en `3P Marketplace`:** Bloquear combinaciones de códigos con descuento `> 20%` y retirar SKUs de margen ajustado de `CHN-MKT` (`7.95%` MC), redirigiendo tráfico digital hacia **`BOPIS`** (`40.68%` MC) y web propia (`32.93%` MC).
2. **Plan de recuperación en tiendas deficitarias `Q4` (`STR-07` y `STR-08`, `-$13,261.98` combinados):** Limitar el techo de descuento local al `15%` (frente al `21.8%` actual) y habilitar retiro `BOPIS` regional en `STR-08` para superar el punto de equilibrio de `$8.50/sqft`.

---

## Carga en Power BI Desktop y Verificación SQL

- **Tablas Star Schema (CSV):** [`./data/`](./data/) (`dim_date.csv`, `dim_store.csv`, `dim_product.csv`, `dim_channel.csv`, `dim_promotion.csv`, `fact_retail_sales.csv`)
- **DDL T-SQL y Consultas Analíticas:** [`./sql/01_star_schema_ddl.sql`](./sql/01_star_schema_ddl.sql), [`./sql/02_analytical_sql_kpis.sql`](./sql/02_analytical_sql_kpis.sql)
- **Cargador Power Query (`M`):** [`./powerquery/load_star_schema.pq`](./powerquery/load_star_schema.pq) (apuntar parámetro `SourceFolder` a `./data`)
- **Librería de Medidas DAX:** [`./dax/kpi_measures.dax`](./dax/kpi_measures.dax)

```bash
python projects/01-omnichannel-retail-margin-star-schema/verify_bi_model.py
```

**Salida Verificada y Reproducible en Consola:**

```json
{
  "order_lines": 1080,
  "distinct_orders": 829,
  "total_units": 2137,
  "gross_sales_usd": 462598.0,
  "promo_discount_usd": 67132.2,
  "discount_depth_pct": 14.51,
  "return_refund_usd": 29959.7,
  "line_return_rate_pct": 8.89,
  "net_sales_usd": 365506.1,
  "cogs_usd": 215468.17,
  "gross_margin_usd": 150037.93,
  "gross_margin_pct": 41.05,
  "fulfillment_cost_usd": 25718.23,
  "contribution_margin_usd": 124319.7,
  "contribution_margin_pct": 34.01
}
Total Promo Unit Margin Erosion ($): 72056.95
Total Store Operating Profit ($): 25619.7
```
