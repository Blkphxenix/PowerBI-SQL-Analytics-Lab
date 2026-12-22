/* =============================================================================
   Project 01: Omnichannel Retail Margin, Promo Erosion & Store Performance BI
   File:       sql/01_star_schema_ddl.sql
   Dialect:    Microsoft SQL Server (T-SQL)
   Model:      Dimensional Star Schema (5 Conformed Dimensions + 1 Fact Table)
   Grain:      One row per completed order line item (order_line_id)
   ============================================================================= */

IF OBJECT_ID('dbo.fact_retail_sales', 'U') IS NOT NULL DROP TABLE dbo.fact_retail_sales;
IF OBJECT_ID('dbo.dim_promotion', 'U')     IS NOT NULL DROP TABLE dbo.dim_promotion;
IF OBJECT_ID('dbo.dim_channel', 'U')       IS NOT NULL DROP TABLE dbo.dim_channel;
IF OBJECT_ID('dbo.dim_product', 'U')       IS NOT NULL DROP TABLE dbo.dim_product;
IF OBJECT_ID('dbo.dim_store', 'U')         IS NOT NULL DROP TABLE dbo.dim_store;
IF OBJECT_ID('dbo.dim_date', 'U')          IS NOT NULL DROP TABLE dbo.dim_date;
GO

-- 1. Conformed Date Dimension (Marked as Official Date Table in Power BI)
CREATE TABLE dbo.dim_date (
    date_key         INT          NOT NULL,
    full_date        DATE         NOT NULL,
    calendar_year    SMALLINT     NOT NULL,
    calendar_quarter CHAR(7)      NOT NULL,
    calendar_month   TINYINT      NOT NULL,
    month_name       VARCHAR(12)  NOT NULL,
    year_month       CHAR(7)      NOT NULL,
    year_month_int   INT          NOT NULL,
    day_of_week_iso  TINYINT      NOT NULL,
    is_weekend       BIT          NOT NULL,
    CONSTRAINT PK_dim_date PRIMARY KEY CLUSTERED (date_key),
    CONSTRAINT UQ_dim_date_full_date UNIQUE (full_date)
);

-- 2. Store / Fulfillment Node Dimension
CREATE TABLE dbo.dim_store (
    store_key        INT           NOT NULL,
    store_code       VARCHAR(12)   NOT NULL,
    store_name       VARCHAR(60)   NOT NULL,
    region           VARCHAR(24)   NOT NULL,
    store_format     VARCHAR(24)   NOT NULL,
    sqft_area        INT           NOT NULL,
    monthly_rent_usd DECIMAL(12,2) NOT NULL,
    CONSTRAINT PK_dim_store PRIMARY KEY CLUSTERED (store_key),
    CONSTRAINT UQ_dim_store_code UNIQUE (store_code),
    CONSTRAINT CK_dim_store_format CHECK (store_format IN ('Flagship', 'Urban_Express', 'Mall_Anchor', 'Dark_Store')),
    CONSTRAINT CK_dim_store_sqft CHECK (sqft_area > 0 AND monthly_rent_usd >= 0)
);

-- 3. Product Assortment Dimension
CREATE TABLE dbo.dim_product (
    product_key       INT           NOT NULL,
    sku_code          VARCHAR(16)   NOT NULL,
    product_name      VARCHAR(80)   NOT NULL,
    category          VARCHAR(32)   NOT NULL,
    brand_tier        VARCHAR(20)   NOT NULL,
    list_price_usd    DECIMAL(10,2) NOT NULL,
    standard_cost_usd DECIMAL(10,2) NOT NULL,
    CONSTRAINT PK_dim_product PRIMARY KEY CLUSTERED (product_key),
    CONSTRAINT UQ_dim_product_sku UNIQUE (sku_code),
    CONSTRAINT CK_dim_product_price CHECK (list_price_usd > 0 AND standard_cost_usd > 0 AND list_price_usd > standard_cost_usd)
);

-- 4. Sales & Fulfillment Channel Dimension
CREATE TABLE dbo.dim_channel (
    channel_key          INT          NOT NULL,
    channel_code         VARCHAR(20)  NOT NULL,
    channel_name         VARCHAR(40)  NOT NULL,
    channel_group        VARCHAR(20)  NOT NULL,
    fulfillment_fee_rate DECIMAL(5,4) NOT NULL,
    CONSTRAINT PK_dim_channel PRIMARY KEY CLUSTERED (channel_key),
    CONSTRAINT UQ_dim_channel_code UNIQUE (channel_code),
    CONSTRAINT CK_dim_channel_fee CHECK (fulfillment_fee_rate >= 0 AND fulfillment_fee_rate <= 0.3500)
);

-- 5. Promotional Campaign Dimension
CREATE TABLE dbo.dim_promotion (
    promo_key          INT          NOT NULL,
    promo_code         VARCHAR(24)  NOT NULL,
    promo_name         VARCHAR(60)  NOT NULL,
    promo_mechanic     VARCHAR(28)  NOT NULL,
    planned_depth_rate DECIMAL(5,4) NOT NULL,
    is_discounted      BIT          NOT NULL,
    CONSTRAINT PK_dim_promotion PRIMARY KEY CLUSTERED (promo_key),
    CONSTRAINT UQ_dim_promotion_code UNIQUE (promo_code),
    CONSTRAINT CK_dim_promotion_depth CHECK (planned_depth_rate >= 0 AND planned_depth_rate <= 0.6000)
);

-- 6. Central Fact Table: Retail Order Line Transactions
CREATE TABLE dbo.fact_retail_sales (
    order_line_id         INT           NOT NULL,
    order_id              VARCHAR(20)   NOT NULL,
    date_key              INT           NOT NULL,
    store_key             INT           NOT NULL,
    product_key           INT           NOT NULL,
    channel_key           INT           NOT NULL,
    promo_key             INT           NOT NULL,
    units_sold            INT           NOT NULL,
    gross_sales_usd       DECIMAL(12,2) NOT NULL,
    promo_discount_usd    DECIMAL(12,2) NOT NULL,
    return_refund_usd     DECIMAL(12,2) NOT NULL,
    net_sales_usd         DECIMAL(12,2) NOT NULL,
    cogs_usd              DECIMAL(12,2) NOT NULL,
    fulfillment_cost_usd  DECIMAL(12,2) NOT NULL,
    contribution_margin_usd DECIMAL(12,2) NOT NULL,
    is_returned           BIT           NOT NULL,
    CONSTRAINT PK_fact_retail_sales PRIMARY KEY CLUSTERED (order_line_id),
    CONSTRAINT FK_fact_sales_date      FOREIGN KEY (date_key)    REFERENCES dbo.dim_date (date_key),
    CONSTRAINT FK_fact_sales_store     FOREIGN KEY (store_key)   REFERENCES dbo.dim_store (store_key),
    CONSTRAINT FK_fact_sales_product   FOREIGN KEY (product_key) REFERENCES dbo.dim_product (product_key),
    CONSTRAINT FK_fact_sales_channel   FOREIGN KEY (channel_key) REFERENCES dbo.dim_channel (channel_key),
    CONSTRAINT FK_fact_sales_promotion FOREIGN KEY (promo_key)   REFERENCES dbo.dim_promotion (promo_key),
    CONSTRAINT CK_fact_sales_units     CHECK (units_sold > 0),
    CONSTRAINT CK_fact_sales_amounts   CHECK (
        gross_sales_usd >= 0
        AND promo_discount_usd >= 0
        AND return_refund_usd >= 0
        AND cogs_usd >= 0
        AND fulfillment_cost_usd >= 0
    )
);
GO

-- Analytical covering indexes for Power BI DirectQuery / SQL aggregation views
CREATE NONCLUSTERED INDEX IX_fact_retail_sales_date_store
    ON dbo.fact_retail_sales (date_key, store_key)
    INCLUDE (net_sales_usd, cogs_usd, fulfillment_cost_usd, contribution_margin_usd, promo_discount_usd);

CREATE NONCLUSTERED INDEX IX_fact_retail_sales_promo_channel
    ON dbo.fact_retail_sales (promo_key, channel_key)
    INCLUDE (units_sold, gross_sales_usd, net_sales_usd, contribution_margin_usd, is_returned);

CREATE NONCLUSTERED INDEX IX_fact_retail_sales_product
    ON dbo.fact_retail_sales (product_key)
    INCLUDE (units_sold, gross_sales_usd, net_sales_usd, contribution_margin_usd);
GO
