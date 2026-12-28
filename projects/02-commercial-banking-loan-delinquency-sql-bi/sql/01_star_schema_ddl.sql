/* =============================================================================
   Project 02: Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL BI
   File:       sql/01_star_schema_ddl.sql
   Dialect:    Microsoft SQL Server (T-SQL)
   Model:      Dimensional Star Schema (4 Conformed Dimensions + 1 Snapshot Fact)
   Grain:      One row per active commercial loan per month-end snapshot
   ============================================================================= */

IF OBJECT_ID('dbo.fact_loan_monthly_snapshots', 'U') IS NOT NULL DROP TABLE dbo.fact_loan_monthly_snapshots;
IF OBJECT_ID('dbo.dim_loan_product', 'U')            IS NOT NULL DROP TABLE dbo.dim_loan_product;
IF OBJECT_ID('dbo.dim_borrower_segment', 'U')        IS NOT NULL DROP TABLE dbo.dim_borrower_segment;
IF OBJECT_ID('dbo.dim_branch', 'U')                  IS NOT NULL DROP TABLE dbo.dim_branch;
IF OBJECT_ID('dbo.dim_date', 'U')                    IS NOT NULL DROP TABLE dbo.dim_date;
GO

-- 1. Conformed Date Dimension (Marked as Official Date Table in Power BI)
CREATE TABLE dbo.dim_date (
    date_key         INT         NOT NULL,
    full_date        DATE        NOT NULL,
    calendar_year    SMALLINT    NOT NULL,
    calendar_quarter CHAR(7)     NOT NULL,
    calendar_month   TINYINT     NOT NULL,
    month_name       VARCHAR(12) NOT NULL,
    year_month       CHAR(7)     NOT NULL,
    year_month_int   INT         NOT NULL,
    is_month_end     BIT         NOT NULL,
    CONSTRAINT PK_dim_date PRIMARY KEY CLUSTERED (date_key),
    CONSTRAINT UQ_dim_date_full_date UNIQUE (full_date)
);

-- 2. Commercial Branch Dimension
CREATE TABLE dbo.dim_branch (
    branch_key                 INT           NOT NULL,
    branch_code                VARCHAR(12)   NOT NULL,
    branch_name                VARCHAR(60)   NOT NULL,
    region                     VARCHAR(24)   NOT NULL,
    branch_tier                VARCHAR(24)   NOT NULL,
    rm_headcount               TINYINT       NOT NULL,
    monthly_operating_cost_usd DECIMAL(12,2) NOT NULL,
    CONSTRAINT PK_dim_branch PRIMARY KEY CLUSTERED (branch_key),
    CONSTRAINT UQ_dim_branch_code UNIQUE (branch_code),
    CONSTRAINT CK_dim_branch_tier CHECK (branch_tier IN ('Corporate_Hub', 'Commercial_Center', 'Regional_Desk')),
    CONSTRAINT CK_dim_branch_ops CHECK (rm_headcount > 0 AND monthly_operating_cost_usd >= 0)
);

-- 3. Borrower Segment & Risk Tier Dimension
CREATE TABLE dbo.dim_borrower_segment (
    segment_key    INT          NOT NULL,
    segment_code   VARCHAR(16)  NOT NULL,
    segment_name   VARCHAR(48)  NOT NULL,
    industry_focus VARCHAR(48)  NOT NULL,
    risk_tier      VARCHAR(20)  NOT NULL,
    base_pd_12m    DECIMAL(6,4) NOT NULL,
    CONSTRAINT PK_dim_borrower_segment PRIMARY KEY CLUSTERED (segment_key),
    CONSTRAINT UQ_dim_borrower_segment_code UNIQUE (segment_code),
    CONSTRAINT CK_dim_borrower_risk CHECK (risk_tier IN ('Prime', 'Near_Prime', 'Standard', 'Watchlist', 'Subprime')),
    CONSTRAINT CK_dim_borrower_pd CHECK (base_pd_12m > 0 AND base_pd_12m <= 1.0000)
);

-- 4. Commercial Loan Product Dimension
CREATE TABLE dbo.dim_loan_product (
    product_key          INT          NOT NULL,
    product_code         VARCHAR(16)  NOT NULL,
    product_name         VARCHAR(56)  NOT NULL,
    facility_type        VARCHAR(24)  NOT NULL,
    collateral_status    VARCHAR(20)  NOT NULL,
    lgd_rate             DECIMAL(5,4) NOT NULL,
    base_interest_rate   DECIMAL(5,4) NOT NULL,
    origination_fee_rate DECIMAL(5,4) NOT NULL,
    CONSTRAINT PK_dim_loan_product PRIMARY KEY CLUSTERED (product_key),
    CONSTRAINT UQ_dim_loan_product_code UNIQUE (product_code),
    CONSTRAINT CK_dim_loan_product_collateral CHECK (collateral_status IN ('Secured', 'Partially_Secured', 'Unsecured')),
    CONSTRAINT CK_dim_loan_product_rates CHECK (
        lgd_rate > 0 AND lgd_rate <= 1.0000
        AND base_interest_rate > 0
        AND origination_fee_rate >= 0
    )
);

-- 5. Periodic Snapshot Fact Table: Commercial Loan Monthly Snapshots
CREATE TABLE dbo.fact_loan_monthly_snapshots (
    snapshot_id                  INT           NOT NULL,
    loan_id                      VARCHAR(20)   NOT NULL,
    date_key                     INT           NOT NULL,
    branch_key                   INT           NOT NULL,
    segment_key                  INT           NOT NULL,
    product_key                  INT           NOT NULL,
    origination_vintage          CHAR(7)       NOT NULL,
    origination_month            CHAR(7)       NOT NULL,
    loan_age_months              SMALLINT      NOT NULL,
    principal_original_usd       DECIMAL(14,2) NOT NULL,
    ead_usd                      DECIMAL(14,2) NOT NULL,
    dpd_days                     SMALLINT      NOT NULL,
    dpd_bucket                   VARCHAR(20)   NOT NULL,
    dpd_bucket_order             TINYINT       NOT NULL,
    ifrs9_stage                  TINYINT       NOT NULL,
    pd_12m                       DECIMAL(6,4)  NOT NULL,
    lgd_rate                     DECIMAL(5,4)  NOT NULL,
    ecl_provision_usd            DECIMAL(14,2) NOT NULL,
    interest_rate_annual         DECIMAL(5,4)  NOT NULL,
    monthly_interest_income_usd  DECIMAL(12,2) NOT NULL,
    monthly_funding_cost_usd     DECIMAL(12,2) NOT NULL,
    monthly_ecl_charge_usd       DECIMAL(12,2) NOT NULL,
    risk_adjusted_net_income_usd DECIMAL(12,2) NOT NULL,
    CONSTRAINT PK_fact_loan_snapshots PRIMARY KEY CLUSTERED (snapshot_id),
    CONSTRAINT UQ_fact_loan_month UNIQUE (loan_id, date_key),
    CONSTRAINT FK_fact_loans_date    FOREIGN KEY (date_key)    REFERENCES dbo.dim_date (date_key),
    CONSTRAINT FK_fact_loans_branch  FOREIGN KEY (branch_key)  REFERENCES dbo.dim_branch (branch_key),
    CONSTRAINT FK_fact_loans_segment FOREIGN KEY (segment_key) REFERENCES dbo.dim_borrower_segment (segment_key),
    CONSTRAINT FK_fact_loans_product FOREIGN KEY (product_key) REFERENCES dbo.dim_loan_product (product_key),
    CONSTRAINT CK_fact_loans_dpd     CHECK (
        dpd_days >= 0
        AND dpd_bucket IN ('Current', '30 DPD', '60 DPD', '90+ Default')
        AND dpd_bucket_order BETWEEN 1 AND 4
        AND ifrs9_stage IN (1, 2, 3)
    ),
    CONSTRAINT CK_fact_loans_amounts CHECK (
        loan_age_months >= 0
        AND principal_original_usd > 0
        AND ead_usd >= 0
        AND pd_12m >= 0 AND pd_12m <= 1.0000
        AND lgd_rate > 0 AND lgd_rate <= 1.0000
        AND ecl_provision_usd >= 0
        AND monthly_interest_income_usd >= 0
        AND monthly_funding_cost_usd >= 0
    )
);
GO

-- Analytical covering indexes for Power BI DirectQuery / SQL aggregation views
CREATE NONCLUSTERED INDEX IX_fact_loans_date_branch
    ON dbo.fact_loan_monthly_snapshots (date_key, branch_key)
    INCLUDE (ead_usd, dpd_days, ecl_provision_usd, monthly_interest_income_usd, monthly_funding_cost_usd, risk_adjusted_net_income_usd);

CREATE NONCLUSTERED INDEX IX_fact_loans_loan_date
    ON dbo.fact_loan_monthly_snapshots (loan_id, date_key)
    INCLUDE (dpd_bucket, dpd_bucket_order, ead_usd, origination_vintage, loan_age_months);

CREATE NONCLUSTERED INDEX IX_fact_loans_segment_product
    ON dbo.fact_loan_monthly_snapshots (segment_key, product_key)
    INCLUDE (date_key, ead_usd, ecl_provision_usd, ifrs9_stage, risk_adjusted_net_income_usd);
GO
