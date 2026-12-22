/* =============================================================================
   Project 01: Omnichannel Retail Margin, Promo Erosion & Store Performance BI
   File:       sql/02_analytical_sql_kpis.sql
   Dialect:    ANSI SQL / T-SQL Compatible
   Purpose:    Reconciles Star Schema KPIs against Power BI DAX measures:
               1. Executive Gross-to-Net & Contribution Margin Bridge
               2. Promotional Mechanic Margin Erosion vs. Full-Price Baseline
               3. Channel Unit Economics & Fulfillment Cost Drag
               4. Store Productivity Quartiles (NTILE) & Operating Profit
               5. Monthly Revenue & Margin Trend with LAG() & 3M Rolling Window
               6. Product ABC Pareto Cumulative Contribution (SUM OVER)
   ============================================================================= */

-- -----------------------------------------------------------------------------
-- 1. Executive Gross-to-Net Revenue & Margin Waterfall Summary
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*)                                                                  AS order_lines,
    COUNT(DISTINCT f.order_id)                                                AS distinct_orders,
    SUM(f.units_sold)                                                         AS total_units,
    ROUND(SUM(f.gross_sales_usd), 2)                                          AS gross_sales_usd,
    ROUND(SUM(f.promo_discount_usd), 2)                                       AS promo_discount_usd,
    ROUND(100.0 * SUM(f.promo_discount_usd) / NULLIF(SUM(f.gross_sales_usd), 0), 2) AS discount_depth_pct,
    ROUND(SUM(f.return_refund_usd), 2)                                        AS return_refund_usd,
    ROUND(100.0 * SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS line_return_rate_pct,
    ROUND(SUM(f.net_sales_usd), 2)                                            AS net_sales_usd,
    ROUND(SUM(f.cogs_usd), 2)                                                 AS cogs_usd,
    ROUND(SUM(f.net_sales_usd - f.cogs_usd), 2)                               AS gross_margin_usd,
    ROUND(100.0 * SUM(f.net_sales_usd - f.cogs_usd) / NULLIF(SUM(f.net_sales_usd), 0), 2) AS gross_margin_pct,
    ROUND(SUM(f.fulfillment_cost_usd), 2)                                     AS fulfillment_cost_usd,
    ROUND(SUM(f.contribution_margin_usd), 2)                                  AS contribution_margin_usd,
    ROUND(100.0 * SUM(f.contribution_margin_usd) / NULLIF(SUM(f.net_sales_usd), 0), 2)    AS contribution_margin_pct
FROM fact_retail_sales AS f;


-- -----------------------------------------------------------------------------
-- 2. Promotional Mechanic Margin Erosion vs. Full-Price Baseline (CTE + Window)
-- -----------------------------------------------------------------------------
WITH PromoAgg AS (
    SELECT
        p.promo_code,
        p.promo_name,
        p.promo_mechanic,
        p.is_discounted,
        COUNT(*)                                         AS order_lines,
        SUM(f.units_sold)                                AS units_sold,
        SUM(f.gross_sales_usd)                           AS gross_sales_usd,
        SUM(f.promo_discount_usd)                        AS promo_discount_usd,
        SUM(f.return_refund_usd)                         AS return_refund_usd,
        SUM(f.net_sales_usd)                             AS net_sales_usd,
        SUM(f.contribution_margin_usd)                   AS contribution_margin_usd,
        SUM(f.contribution_margin_usd) / NULLIF(SUM(f.units_sold), 0) AS cm_per_unit_usd,
        100.0 * SUM(f.contribution_margin_usd) / NULLIF(SUM(f.net_sales_usd), 0) AS cm_pct
    FROM fact_retail_sales AS f
    INNER JOIN dim_promotion AS p
        ON f.promo_key = p.promo_key
    GROUP BY
        p.promo_code,
        p.promo_name,
        p.promo_mechanic,
        p.is_discounted
),
Baseline AS (
    SELECT cm_per_unit_usd AS full_price_cm_per_unit
    FROM PromoAgg
    WHERE promo_code = 'PRM-NONE'
)
SELECT
    a.promo_code,
    a.promo_name,
    a.promo_mechanic,
    a.order_lines,
    a.units_sold,
    ROUND(a.gross_sales_usd, 2)                           AS gross_sales_usd,
    ROUND(a.promo_discount_usd, 2)                        AS promo_discount_usd,
    ROUND(100.0 * a.promo_discount_usd / NULLIF(a.gross_sales_usd, 0), 2) AS realized_discount_pct,
    ROUND(a.net_sales_usd, 2)                             AS net_sales_usd,
    ROUND(a.contribution_margin_usd, 2)                   AS contribution_margin_usd,
    ROUND(a.cm_pct, 2)                                    AS contribution_margin_pct,
    ROUND(a.cm_per_unit_usd, 2)                           AS cm_per_unit_usd,
    ROUND(
        CASE WHEN a.is_discounted = 1
             THEN (b.full_price_cm_per_unit - a.cm_per_unit_usd) * a.units_sold
             ELSE 0.0 END,
        2
    )                                                     AS unit_margin_erosion_vs_fullprice_usd
FROM PromoAgg AS a
CROSS JOIN Baseline AS b
ORDER BY a.cm_pct DESC;


-- -----------------------------------------------------------------------------
-- 3. Channel Unit Economics, Return Drag & Fulfillment Cost Share
-- -----------------------------------------------------------------------------
SELECT
    c.channel_code,
    c.channel_name,
    c.channel_group,
    COUNT(*)                                                                  AS order_lines,
    SUM(f.units_sold)                                                         AS units_sold,
    ROUND(SUM(f.gross_sales_usd), 2)                                          AS gross_sales_usd,
    ROUND(SUM(f.promo_discount_usd), 2)                                       AS promo_discount_usd,
    ROUND(SUM(f.return_refund_usd), 2)                                        AS return_refund_usd,
    ROUND(100.0 * SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct,
    ROUND(SUM(f.net_sales_usd), 2)                                            AS net_sales_usd,
    ROUND(100.0 * SUM(f.net_sales_usd) / SUM(SUM(f.net_sales_usd)) OVER (), 2) AS net_sales_share_pct,
    ROUND(SUM(f.fulfillment_cost_usd), 2)                                     AS fulfillment_cost_usd,
    ROUND(SUM(f.contribution_margin_usd), 2)                                  AS contribution_margin_usd,
    ROUND(100.0 * SUM(f.contribution_margin_usd) / NULLIF(SUM(f.net_sales_usd), 0), 2) AS contribution_margin_pct
FROM fact_retail_sales AS f
INNER JOIN dim_channel AS c
    ON f.channel_key = c.channel_key
GROUP BY
    c.channel_code,
    c.channel_name,
    c.channel_group
ORDER BY contribution_margin_usd DESC;


-- -----------------------------------------------------------------------------
-- 4. Store Productivity, Fixed Rent Coverage & NTILE(4) Quartile Ranking
-- -----------------------------------------------------------------------------
WITH ActiveMonths AS (
    SELECT COUNT(DISTINCT d.year_month) AS months_active
    FROM fact_retail_sales AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
),
StorePerf AS (
    SELECT
        s.store_code,
        s.store_name,
        s.region,
        s.store_format,
        s.sqft_area,
        s.monthly_rent_usd * m.months_active             AS allocated_rent_usd,
        COUNT(*)                                         AS order_lines,
        SUM(f.net_sales_usd)                             AS net_sales_usd,
        SUM(f.promo_discount_usd)                        AS promo_discount_usd,
        SUM(f.gross_sales_usd)                           AS gross_sales_usd,
        SUM(f.contribution_margin_usd)                   AS contribution_margin_usd
    FROM fact_retail_sales AS f
    INNER JOIN dim_store AS s ON f.store_key = s.store_key
    CROSS JOIN ActiveMonths AS m
    GROUP BY
        s.store_code,
        s.store_name,
        s.region,
        s.store_format,
        s.sqft_area,
        s.monthly_rent_usd,
        m.months_active
)
SELECT
    store_code,
    store_name,
    region,
    store_format,
    order_lines,
    ROUND(net_sales_usd, 2)                              AS net_sales_usd,
    ROUND(net_sales_usd / sqft_area, 2)                  AS sales_per_sqft_usd,
    ROUND(100.0 * promo_discount_usd / NULLIF(gross_sales_usd, 0), 2) AS discount_depth_pct,
    ROUND(contribution_margin_usd, 2)                    AS contribution_margin_usd,
    ROUND(100.0 * contribution_margin_usd / NULLIF(net_sales_usd, 0), 2) AS contribution_margin_pct,
    ROUND(allocated_rent_usd, 2)                         AS allocated_rent_usd,
    ROUND(contribution_margin_usd - allocated_rent_usd, 2) AS store_operating_profit_usd,
    NTILE(4) OVER (ORDER BY (contribution_margin_usd - allocated_rent_usd) DESC) AS profit_quartile
FROM StorePerf
ORDER BY store_operating_profit_usd DESC;


-- -----------------------------------------------------------------------------
-- 5. Monthly Time-Series Trend with LAG() MoM Variance & 3M Rolling Average
-- -----------------------------------------------------------------------------
WITH MonthlyKPI AS (
    SELECT
        d.year_month,
        d.year_month_int,
        COUNT(*)                       AS order_lines,
        SUM(f.gross_sales_usd)         AS gross_sales_usd,
        SUM(f.promo_discount_usd)      AS promo_discount_usd,
        SUM(f.net_sales_usd)           AS net_sales_usd,
        SUM(f.contribution_margin_usd) AS contribution_margin_usd
    FROM fact_retail_sales AS f
    INNER JOIN dim_date AS d
        ON f.date_key = d.date_key
    GROUP BY
        d.year_month,
        d.year_month_int
)
SELECT
    year_month,
    order_lines,
    ROUND(net_sales_usd, 2)                              AS net_sales_usd,
    ROUND(
        100.0 * (net_sales_usd - LAG(net_sales_usd) OVER (ORDER BY year_month_int))
        / NULLIF(LAG(net_sales_usd) OVER (ORDER BY year_month_int), 0),
        2
    )                                                    AS net_sales_mom_pct,
    ROUND(
        AVG(net_sales_usd) OVER (
            ORDER BY year_month_int
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    )                                                    AS rolling_3m_net_sales_usd,
    ROUND(100.0 * promo_discount_usd / NULLIF(gross_sales_usd, 0), 2) AS discount_depth_pct,
    ROUND(contribution_margin_usd, 2)                    AS contribution_margin_usd,
    ROUND(100.0 * contribution_margin_usd / NULLIF(net_sales_usd, 0), 2) AS contribution_margin_pct
FROM MonthlyKPI
ORDER BY year_month_int;


-- -----------------------------------------------------------------------------
-- 6. Product ABC Pareto Classification on Contribution Margin (SUM OVER)
-- -----------------------------------------------------------------------------
WITH ProductMargin AS (
    SELECT
        pr.sku_code,
        pr.product_name,
        pr.category,
        pr.brand_tier,
        SUM(f.units_sold)              AS units_sold,
        SUM(f.net_sales_usd)           AS net_sales_usd,
        SUM(f.contribution_margin_usd) AS contribution_margin_usd
    FROM fact_retail_sales AS f
    INNER JOIN dim_product AS pr
        ON f.product_key = pr.product_key
    GROUP BY
        pr.sku_code,
        pr.product_name,
        pr.category,
        pr.brand_tier
),
Pareto AS (
    SELECT
        sku_code,
        product_name,
        category,
        brand_tier,
        units_sold,
        net_sales_usd,
        contribution_margin_usd,
        DENSE_RANK() OVER (ORDER BY contribution_margin_usd DESC) AS margin_rank,
        SUM(contribution_margin_usd) OVER (
            ORDER BY contribution_margin_usd DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) / NULLIF(SUM(contribution_margin_usd) OVER (), 0)       AS cum_margin_share
    FROM ProductMargin
)
SELECT
    margin_rank,
    sku_code,
    product_name,
    category,
    brand_tier,
    units_sold,
    ROUND(net_sales_usd, 2)             AS net_sales_usd,
    ROUND(contribution_margin_usd, 2)   AS contribution_margin_usd,
    ROUND(100.0 * cum_margin_share, 2)  AS cum_margin_share_pct,
    CASE
        WHEN cum_margin_share <= 0.70 THEN 'A'
        WHEN cum_margin_share <= 0.90 THEN 'B'
        ELSE 'C'
    END                                 AS abc_margin_class
FROM Pareto
ORDER BY margin_rank;
