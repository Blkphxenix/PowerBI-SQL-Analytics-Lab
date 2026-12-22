# Native Power BI Desktop (`.pbix`) Workbooks — ITLA Practice Labs

Hands-on `.pbix` files built in **Power BI Desktop** during my Data Analytics coursework at **ITLA**, covering messy data ingestion in **Power Query (`M`)**, **Star Schema (`1:*`)** relationship modeling, and foundational **DAX** measures.

---

## Included `.pbix` Files & Real Issues Solved

### 1. [`01_PowerQuery_Sales_Cleaning_2023.pbix`](./01_PowerQuery_Sales_Cleaning_2023.pbix) — Power Query (`M`) Data Hygiene (`493` rows)
- **What I ran into:** Importing the raw 2023 sales workbook directly into Power BI broke column types because the sheet started with floating header rows, mixed casing/trailing spaces in city and customer names, and inconsistent boolean codes (`"1"`, `"0"`, `"No"`, `"Sí"`) inside the `Pagado` column.
- **How I fixed it in Power Query:** Removed top junk rows before `Table.PromoteHeaders`, stripped orphan columns, applied `Text.Trim` + `Text.Proper` across text attributes, enforced explicit currency/date types, and standardized `Pagado` with `Table.ReplaceValue` until every column reached **100% Valid / 0% Error / 0% Empty** in Column Quality profiling.

![Power Query Editor — 100% Valid Column Quality](./screenshots/01_power_query_column_quality.png)

---

### 2. [`02_Star_Schema_Relationships_Model.pbix`](./02_Star_Schema_Relationships_Model.pbix) — Star Schema & Cross-Filter Validation
- **What I ran into:** Before relating `Clientes` and `Productos` to `Ventas`, slicing a report visual by `Productos[Categoría]` or `Clientes[Ciudad]` repeated the unfiltered grand total (`RD$ 129,750`) across every row, and mismatched data types (`Int64` vs `Text` IDs) initially blocked clean key matching.
- **How I fixed it:** Standardized primary/foreign key types (`ClienteID`, `ProductoID`) in Power Query, configured single-direction `1:*` relationships from `Clientes` and `Productos` into `Ventas`, and built a cross-check table verifying that category and city breakdowns reconcile to **`RD$ 129,750` (`0` unmatched rows)**.

![Power BI Desktop Model View — 1:* Star Schema](./screenshots/02_powerbi_star_schema_model_view.png)

![Power BI Report View — Cross-Filter Propagation Check](./screenshots/03_powerbi_cross_filter_validation.png)

---

### 3. [`03_Retail_DAX_KPI_Cards_Report.pbix`](./03_Retail_DAX_KPI_Cards_Report.pbix) — Explicit DAX KPI Measures vs. Implicit Sums
- **What I ran into:** Relying on Power BI's default drag-and-drop implicit aggregations made it easy to confuse total transaction count (`24` sales rows via `COUNT`) with unique active buyers (`8` distinct customers), and couldn't be reused reliably across cards and bar charts.
- **How I fixed it:** Replaced implicit fields with 6 explicit DAX measures (`SUM`, `COUNT`, `DISTINCTCOUNT`, `AVERAGE`, `MAX`, `MIN`) and validated dynamic filter context across categories (`Tecnología`: `RD$ 534,000` / `77.6%`) and cities (`La Vega`: `RD$ 338,100` / `49.2%`), reconciling to **`RD$ 687,800`**.

![Power BI Desktop — Explicit DAX KPI Cards & Dynamic Visuals](./screenshots/04_powerbi_retail_dax_kpi_report.png)
