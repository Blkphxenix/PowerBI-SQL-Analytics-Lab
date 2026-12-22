/* =============================================================================
   PowerBI-SQL-Analytics-Lab | Shared Dimensional Utility
   File: shared/sql/00_conformed_dim_date_tsql.sql
   Dialect: Microsoft SQL Server (T-SQL)
   Purpose: Generates a conformed Calendar & Fiscal Date Dimension (dim_date)
            for Star Schema models consumed by Power BI Time Intelligence.
   ============================================================================= */

IF OBJECT_ID('dbo.dim_date', 'U') IS NOT NULL
    DROP TABLE dbo.dim_date;
GO

CREATE TABLE dbo.dim_date (
    date_key              INT          NOT NULL, -- Surrogate integer key (YYYYMMDD)
    full_date             DATE         NOT NULL, -- Required continuous date column for DAX Mark as Date Table
    calendar_year         SMALLINT     NOT NULL,
    calendar_quarter      TINYINT      NOT NULL,
    calendar_quarter_name CHAR(6)      NOT NULL, -- e.g. '2026-Q4'
    calendar_month        TINYINT      NOT NULL,
    month_name            VARCHAR(12)  NOT NULL,
    month_short           CHAR(3)      NOT NULL,
    year_month            CHAR(7)      NOT NULL, -- Sort-safe 'YYYY-MM'
    year_month_int        INT          NOT NULL, -- Sort-by-column helper (YYYYMM)
    iso_week_of_year      TINYINT      NOT NULL,
    day_of_month          TINYINT      NOT NULL,
    day_of_week_iso       TINYINT      NOT NULL, -- 1 = Monday .. 7 = Sunday
    day_name              VARCHAR(12)  NOT NULL,
    is_weekend            BIT          NOT NULL,
    is_month_end          BIT          NOT NULL,
    fiscal_year           SMALLINT     NOT NULL, -- Assumes July 1 fiscal start (configurable)
    fiscal_quarter        TINYINT      NOT NULL,
    CONSTRAINT PK_dim_date PRIMARY KEY CLUSTERED (date_key),
    CONSTRAINT UQ_dim_date_full_date UNIQUE (full_date)
);
GO

;WITH DateSequence AS (
    SELECT CAST('2025-01-01' AS DATE) AS dt
    UNION ALL
    SELECT DATEADD(DAY, 1, dt)
    FROM DateSequence
    WHERE dt < CAST('2026-12-31' AS DATE)
)
INSERT INTO dbo.dim_date (
    date_key,
    full_date,
    calendar_year,
    calendar_quarter,
    calendar_quarter_name,
    calendar_month,
    month_name,
    month_short,
    year_month,
    year_month_int,
    iso_week_of_year,
    day_of_month,
    day_of_week_iso,
    day_name,
    is_weekend,
    is_month_end,
    fiscal_year,
    fiscal_quarter
)
SELECT
    YEAR(dt) * 10000 + MONTH(dt) * 100 + DAY(dt)                         AS date_key,
    dt                                                                   AS full_date,
    YEAR(dt)                                                             AS calendar_year,
    DATEPART(QUARTER, dt)                                                AS calendar_quarter,
    CONCAT(YEAR(dt), '-Q', DATEPART(QUARTER, dt))                        AS calendar_quarter_name,
    MONTH(dt)                                                            AS calendar_month,
    DATENAME(MONTH, dt)                                                  AS month_name,
    LEFT(DATENAME(MONTH, dt), 3)                                         AS month_short,
    FORMAT(dt, 'yyyy-MM')                                                AS year_month,
    YEAR(dt) * 100 + MONTH(dt)                                           AS year_month_int,
    DATEPART(ISO_WEEK, dt)                                               AS iso_week_of_year,
    DAY(dt)                                                              AS day_of_month,
    ((DATEPART(WEEKDAY, dt) + @@DATEFIRST - 2) % 7) + 1                  AS day_of_week_iso,
    DATENAME(WEEKDAY, dt)                                                AS day_name,
    CASE WHEN ((DATEPART(WEEKDAY, dt) + @@DATEFIRST - 2) % 7) + 1 >= 6
         THEN 1 ELSE 0 END                                               AS is_weekend,
    CASE WHEN dt = EOMONTH(dt) THEN 1 ELSE 0 END                         AS is_month_end,
    CASE WHEN MONTH(dt) >= 7 THEN YEAR(dt) + 1 ELSE YEAR(dt) END         AS fiscal_year,
    CASE WHEN MONTH(dt) >= 7
         THEN DATEPART(QUARTER, DATEADD(MONTH, -6, dt))
         ELSE DATEPART(QUARTER, DATEADD(MONTH, 6, dt)) END               AS fiscal_quarter
FROM DateSequence
OPTION (MAXRECURSION 1000);
GO

CREATE NONCLUSTERED INDEX IX_dim_date_year_month
    ON dbo.dim_date (year_month_int, calendar_quarter)
    INCLUDE (full_date, is_weekend);
GO
