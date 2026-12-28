/* =============================================================================
   Project 02: Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL BI
   File:       sql/02_analytical_sql_kpis.sql
   Dialect:    ANSI SQL / T-SQL Compatible
   Purpose:    Reconciles Star Schema KPIs against Power BI DAX measures:
               1. Executive Latest-Snapshot Portfolio & 12M Risk-Adjusted Income
               2. Delinquency Transition Matrix (LAG over loan_id) & Roll-Rates
               3. Origination Vintage Default Curves by Months on Book (MOB)
               4. Borrower Segment Credit Quality, IFRS 9 Stages & ECL Coverage
               5. Branch Credit Performance & NTILE(4) Risk-Adjusted Profit Quartiles
               6. Monthly Portfolio Trend with LAG() MoM PAR 30 bps & 3M Rolling Avg
   ============================================================================= */

-- -----------------------------------------------------------------------------
-- 1. Executive Latest-Snapshot Portfolio Summary & 12M Risk-Adjusted Income
-- -----------------------------------------------------------------------------
WITH LatestMonth AS (
    SELECT MAX(date_key) AS max_date_key
    FROM fact_loan_monthly_snapshots
),
LatestSnapshot AS (
    SELECT
        COUNT(DISTINCT f.loan_id)                                               AS active_loans,
        SUM(f.ead_usd)                                                          AS total_ead_usd,
        SUM(CASE WHEN f.dpd_days >= 30 THEN f.ead_usd ELSE 0 END)               AS par_30_balance_usd,
        SUM(CASE WHEN f.dpd_days >= 90 THEN f.ead_usd ELSE 0 END)               AS par_90_balance_usd,
        SUM(f.ecl_provision_usd)                                                AS total_ecl_usd,
        SUM(CASE WHEN f.ifrs9_stage = 1 THEN f.ecl_provision_usd ELSE 0 END)    AS stage1_ecl_usd,
        SUM(CASE WHEN f.ifrs9_stage = 2 THEN f.ecl_provision_usd ELSE 0 END)    AS stage2_ecl_usd,
        SUM(CASE WHEN f.ifrs9_stage = 3 THEN f.ecl_provision_usd ELSE 0 END)    AS stage3_ecl_usd
    FROM fact_loan_monthly_snapshots AS f
    INNER JOIN LatestMonth AS lm
        ON f.date_key = lm.max_date_key
),
FlowTotals AS (
    SELECT
        COUNT(*)                                                                AS total_snapshots,
        COUNT(DISTINCT f.loan_id)                                               AS distinct_loans_originated,
        SUM(f.ead_usd)                                                          AS cumulative_exposure_months_usd,
        SUM(f.monthly_interest_income_usd)                                      AS interest_income_12m_usd,
        SUM(f.monthly_funding_cost_usd)                                         AS funding_cost_12m_usd,
        SUM(f.monthly_ecl_charge_usd)                                           AS ecl_charge_12m_usd,
        SUM(f.risk_adjusted_net_income_usd)                                     AS risk_adjusted_net_income_12m_usd
    FROM fact_loan_monthly_snapshots AS f
)
SELECT
    ft.total_snapshots,
    ft.distinct_loans_originated,
    ls.active_loans                                                             AS latest_active_loans,
    ROUND(ls.total_ead_usd, 2)                                                  AS latest_total_ead_usd,
    ROUND(ls.par_30_balance_usd, 2)                                             AS latest_par_30_balance_usd,
    ROUND(100.0 * ls.par_30_balance_usd / NULLIF(ls.total_ead_usd, 0), 2)       AS latest_par_30_pct,
    ROUND(ls.par_90_balance_usd, 2)                                             AS latest_par_90_balance_usd,
    ROUND(100.0 * ls.par_90_balance_usd / NULLIF(ls.total_ead_usd, 0), 2)       AS latest_par_90_pct,
    ROUND(ls.total_ecl_usd, 2)                                                  AS latest_total_ecl_usd,
    ROUND(100.0 * ls.total_ecl_usd / NULLIF(ls.total_ead_usd, 0), 2)            AS latest_ecl_coverage_pct,
    ROUND(ls.stage1_ecl_usd, 2)                                                 AS latest_stage1_ecl_usd,
    ROUND(ls.stage2_ecl_usd, 2)                                                 AS latest_stage2_ecl_usd,
    ROUND(ls.stage3_ecl_usd, 2)                                                 AS latest_stage3_ecl_usd,
    ROUND(ft.interest_income_12m_usd, 2)                                        AS interest_income_12m_usd,
    ROUND(ft.funding_cost_12m_usd, 2)                                           AS funding_cost_12m_usd,
    ROUND(ft.ecl_charge_12m_usd, 2)                                             AS ecl_charge_12m_usd,
    ROUND(ft.risk_adjusted_net_income_12m_usd, 2)                               AS risk_adjusted_net_income_12m_usd,
    ROUND(1200.0 * ft.interest_income_12m_usd / NULLIF(ft.cumulative_exposure_months_usd, 0), 2) AS annualized_gross_yield_pct,
    ROUND(1200.0 * ft.risk_adjusted_net_income_12m_usd / NULLIF(ft.cumulative_exposure_months_usd, 0), 2) AS annualized_risk_adjusted_yield_pct
FROM LatestSnapshot AS ls
CROSS JOIN FlowTotals AS ft;


-- -----------------------------------------------------------------------------
-- 2. Delinquency Transition Matrix (LAG over loan_id) & Roll-Rates
-- -----------------------------------------------------------------------------
WITH LoanTransitions AS (
    SELECT
        f.loan_id,
        d.year_month_int,
        LAG(f.dpd_bucket) OVER (
            PARTITION BY f.loan_id
            ORDER BY d.year_month_int
        ) AS prior_dpd_bucket,
        LAG(f.dpd_bucket_order) OVER (
            PARTITION BY f.loan_id
            ORDER BY d.year_month_int
        ) AS prior_bucket_order,
        LAG(f.ead_usd) OVER (
            PARTITION BY f.loan_id
            ORDER BY d.year_month_int
        ) AS prior_ead_usd,
        f.dpd_bucket       AS current_dpd_bucket,
        f.dpd_bucket_order AS current_bucket_order,
        f.ead_usd          AS current_ead_usd
    FROM fact_loan_monthly_snapshots AS f
    INNER JOIN dim_date AS d
        ON f.date_key = d.date_key
),
MatrixCounts AS (
    SELECT
        prior_bucket_order,
        prior_dpd_bucket,
        current_bucket_order,
        current_dpd_bucket,
        COUNT(*)                 AS transition_count,
        SUM(prior_ead_usd)       AS prior_ead_usd,
        SUM(current_ead_usd)     AS current_ead_usd
    FROM LoanTransitions
    WHERE prior_dpd_bucket IS NOT NULL
    GROUP BY
        prior_bucket_order,
        prior_dpd_bucket,
        current_bucket_order,
        current_dpd_bucket
)
SELECT
    prior_bucket_order,
    prior_dpd_bucket,
    current_bucket_order,
    current_dpd_bucket,
    transition_count,
    SUM(transition_count) OVER (PARTITION BY prior_bucket_order) AS prior_bucket_total_obs,
    ROUND(
        100.0 * transition_count
        / NULLIF(SUM(transition_count) OVER (PARTITION BY prior_bucket_order), 0),
        2
    ) AS transition_rate_count_pct,
    ROUND(prior_ead_usd, 2) AS prior_ead_usd,
    ROUND(
        100.0 * prior_ead_usd
        / NULLIF(SUM(prior_ead_usd) OVER (PARTITION BY prior_bucket_order), 0),
        2
    ) AS transition_rate_ead_pct
FROM MatrixCounts
ORDER BY prior_bucket_order, current_bucket_order;


-- -----------------------------------------------------------------------------
-- 3. Origination Vintage Default Curves by Months on Book (MOB)
-- -----------------------------------------------------------------------------
SELECT
    f.origination_vintage,
    f.loan_age_months,
    COUNT(DISTINCT f.loan_id) AS active_loans,
    ROUND(SUM(f.ead_usd), 2) AS total_ead_usd,
    ROUND(SUM(CASE WHEN f.dpd_days >= 30 THEN f.ead_usd ELSE 0 END), 2) AS par_30_balance_usd,
    ROUND(
        100.0 * SUM(CASE WHEN f.dpd_days >= 30 THEN f.ead_usd ELSE 0 END)
        / NULLIF(SUM(f.ead_usd), 0),
        2
    ) AS par_30_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.dpd_days >= 90 THEN f.ead_usd ELSE 0 END)
        / NULLIF(SUM(f.ead_usd), 0),
        2
    ) AS par_90_pct,
    ROUND(
        100.0 * SUM(f.ecl_provision_usd) / NULLIF(SUM(f.ead_usd), 0),
        2
    ) AS ecl_coverage_pct
FROM fact_loan_monthly_snapshots AS f
GROUP BY
    f.origination_vintage,
    f.loan_age_months
ORDER BY
    f.origination_vintage,
    f.loan_age_months;


-- -----------------------------------------------------------------------------
-- 4. Borrower Segment Credit Quality, ECL & Risk-Adjusted Yield
-- -----------------------------------------------------------------------------
WITH LatestMonth AS (
    SELECT MAX(date_key) AS max_date_key
    FROM fact_loan_monthly_snapshots
),
SegmentLatest AS (
    SELECT
        s.segment_key,
        s.segment_code,
        s.segment_name,
        s.risk_tier,
        COUNT(DISTINCT f.loan_id)                                     AS latest_loans,
        SUM(f.ead_usd)                                                AS latest_ead_usd,
        SUM(CASE WHEN f.dpd_days >= 30 THEN f.ead_usd ELSE 0 END)     AS latest_par_30_usd,
        SUM(CASE WHEN f.dpd_days >= 90 THEN f.ead_usd ELSE 0 END)     AS latest_par_90_usd,
        SUM(f.ecl_provision_usd)                                      AS latest_ecl_usd,
        SUM(CASE WHEN f.ifrs9_stage = 1 THEN f.ead_usd ELSE 0 END)    AS stage1_ead_usd,
        SUM(CASE WHEN f.ifrs9_stage = 2 THEN f.ead_usd ELSE 0 END)    AS stage2_ead_usd,
        SUM(CASE WHEN f.ifrs9_stage = 3 THEN f.ead_usd ELSE 0 END)    AS stage3_ead_usd
    FROM fact_loan_monthly_snapshots AS f
    INNER JOIN dim_borrower_segment AS s ON f.segment_key = s.segment_key
    INNER JOIN LatestMonth AS lm ON f.date_key = lm.max_date_key
    GROUP BY s.segment_key, s.segment_code, s.segment_name, s.risk_tier
),
SegmentFlow AS (
    SELECT
        f.segment_key,
        SUM(f.ead_usd)                      AS exposure_months_usd,
        SUM(f.monthly_interest_income_usd)  AS interest_income_usd,
        SUM(f.monthly_funding_cost_usd)     AS funding_cost_usd,
        SUM(f.monthly_ecl_charge_usd)       AS ecl_charge_usd,
        SUM(f.risk_adjusted_net_income_usd) AS risk_adjusted_net_income_usd
    FROM fact_loan_monthly_snapshots AS f
    GROUP BY f.segment_key
)
SELECT
    sl.segment_code,
    sl.segment_name,
    sl.risk_tier,
    sl.latest_loans,
    ROUND(sl.latest_ead_usd, 2) AS latest_ead_usd,
    ROUND(100.0 * sl.latest_ead_usd / SUM(sl.latest_ead_usd) OVER (), 2) AS portfolio_ead_share_pct,
    ROUND(100.0 * sl.latest_par_30_usd / NULLIF(sl.latest_ead_usd, 0), 2) AS par_30_pct,
    ROUND(100.0 * sl.latest_par_90_usd / NULLIF(sl.latest_ead_usd, 0), 2) AS par_90_pct,
    ROUND(sl.latest_ecl_usd, 2) AS latest_ecl_usd,
    ROUND(100.0 * sl.latest_ecl_usd / NULLIF(sl.latest_ead_usd, 0), 2) AS ecl_coverage_pct,
    ROUND(100.0 * (sl.stage2_ead_usd + sl.stage3_ead_usd) / NULLIF(sl.latest_ead_usd, 0), 2) AS stage2_3_share_pct,
    ROUND(sf.risk_adjusted_net_income_usd, 2) AS risk_adjusted_net_income_12m_usd,
    ROUND(1200.0 * sf.interest_income_usd / NULLIF(sf.exposure_months_usd, 0), 2) AS gross_yield_pct,
    ROUND(1200.0 * sf.risk_adjusted_net_income_usd / NULLIF(sf.exposure_months_usd, 0), 2) AS risk_adjusted_yield_pct
FROM SegmentLatest AS sl
INNER JOIN SegmentFlow AS sf ON sl.segment_key = sf.segment_key
ORDER BY risk_adjusted_yield_pct DESC;


-- -----------------------------------------------------------------------------
-- 5. Branch Credit Performance & NTILE(4) Risk-Adjusted Profit Ranking
-- -----------------------------------------------------------------------------
WITH LatestMonth AS (
    SELECT MAX(date_key) AS max_date_key
    FROM fact_loan_monthly_snapshots
),
ActiveMonths AS (
    SELECT COUNT(DISTINCT d.year_month) AS months_active
    FROM fact_loan_monthly_snapshots AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
),
BranchLatest AS (
    SELECT
        b.branch_key,
        b.branch_code,
        b.branch_name,
        b.region,
        b.branch_tier,
        b.monthly_operating_cost_usd * m.months_active AS allocated_ops_cost_usd,
        COUNT(DISTINCT f.loan_id)                    AS latest_loans,
        SUM(f.ead_usd)                               AS latest_ead_usd,
        SUM(CASE WHEN f.dpd_days >= 30 THEN f.ead_usd ELSE 0 END) AS latest_par_30_usd,
        SUM(CASE WHEN f.dpd_days >= 90 THEN f.ead_usd ELSE 0 END) AS latest_par_90_usd,
        SUM(f.ecl_provision_usd)                     AS latest_ecl_usd
    FROM fact_loan_monthly_snapshots AS f
    INNER JOIN dim_branch AS b ON f.branch_key = b.branch_key
    INNER JOIN LatestMonth AS lm ON f.date_key = lm.max_date_key
    CROSS JOIN ActiveMonths AS m
    GROUP BY
        b.branch_key, b.branch_code, b.branch_name, b.region,
        b.branch_tier, b.monthly_operating_cost_usd, m.months_active
),
BranchFlow AS (
    SELECT
        f.branch_key,
        SUM(f.ead_usd)                      AS exposure_months_usd,
        SUM(f.risk_adjusted_net_income_usd) AS risk_adjusted_net_income_usd
    FROM fact_loan_monthly_snapshots AS f
    GROUP BY f.branch_key
)
SELECT
    bl.branch_code,
    bl.branch_name,
    bl.region,
    bl.branch_tier,
    bl.latest_loans,
    ROUND(bl.latest_ead_usd, 2) AS latest_ead_usd,
    ROUND(100.0 * bl.latest_par_30_usd / NULLIF(bl.latest_ead_usd, 0), 2) AS par_30_pct,
    ROUND(100.0 * bl.latest_par_90_usd / NULLIF(bl.latest_ead_usd, 0), 2) AS par_90_pct,
    ROUND(bl.latest_ecl_usd, 2) AS latest_ecl_usd,
    ROUND(1200.0 * bf.risk_adjusted_net_income_usd / NULLIF(bf.exposure_months_usd, 0), 2) AS risk_adjusted_yield_pct,
    ROUND(bf.risk_adjusted_net_income_usd, 2) AS risk_adjusted_net_income_usd,
    ROUND(bl.allocated_ops_cost_usd, 2) AS allocated_ops_cost_usd,
    ROUND(bf.risk_adjusted_net_income_usd - bl.allocated_ops_cost_usd, 2) AS branch_risk_adj_profit_usd,
    NTILE(4) OVER (ORDER BY (bf.risk_adjusted_net_income_usd - bl.allocated_ops_cost_usd) DESC) AS profit_quartile
FROM BranchLatest AS bl
INNER JOIN BranchFlow AS bf ON bl.branch_key = bf.branch_key
ORDER BY branch_risk_adj_profit_usd DESC;


-- -----------------------------------------------------------------------------
-- 6. Monthly Portfolio Trend with LAG() MoM PAR 30 bps & 3M Rolling Average
-- -----------------------------------------------------------------------------
WITH MonthlyPortfolio AS (
    SELECT
        d.year_month,
        d.year_month_int,
        COUNT(DISTINCT f.loan_id) AS active_loans,
        SUM(f.ead_usd)            AS total_ead_usd,
        100.0 * SUM(CASE WHEN f.dpd_days >= 30 THEN f.ead_usd ELSE 0 END) / NULLIF(SUM(f.ead_usd), 0) AS par_30_pct,
        100.0 * SUM(CASE WHEN f.dpd_days >= 90 THEN f.ead_usd ELSE 0 END) / NULLIF(SUM(f.ead_usd), 0) AS par_90_pct,
        SUM(f.ecl_provision_usd)  AS total_ecl_usd,
        1200.0 * SUM(f.risk_adjusted_net_income_usd) / NULLIF(SUM(f.ead_usd), 0) AS risk_adjusted_yield_pct
    FROM fact_loan_monthly_snapshots AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
    GROUP BY d.year_month, d.year_month_int
)
SELECT
    year_month,
    active_loans,
    ROUND(total_ead_usd, 2) AS total_ead_usd,
    ROUND(
        100.0 * (total_ead_usd - LAG(total_ead_usd) OVER (ORDER BY year_month_int))
        / NULLIF(LAG(total_ead_usd) OVER (ORDER BY year_month_int), 0),
        2
    ) AS ead_mom_pct,
    ROUND(par_30_pct, 2) AS par_30_pct,
    ROUND((par_30_pct - LAG(par_30_pct) OVER (ORDER BY year_month_int)) * 100.0, 0) AS par_30_mom_bps,
    ROUND(
        AVG(par_30_pct) OVER (
            ORDER BY year_month_int
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS par_30_rolling_3m_pct,
    ROUND(par_90_pct, 2) AS par_90_pct,
    ROUND(total_ecl_usd, 2) AS total_ecl_usd,
    ROUND(risk_adjusted_yield_pct, 2) AS risk_adjusted_yield_pct
FROM MonthlyPortfolio
ORDER BY year_month_int;
