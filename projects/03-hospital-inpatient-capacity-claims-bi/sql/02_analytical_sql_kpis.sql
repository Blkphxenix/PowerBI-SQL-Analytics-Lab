/* =============================================================================
   Project 03: Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement
   File:       sql/02_analytical_sql_kpis.sql
   Dialect:    ANSI SQL / T-SQL Compatible
   Purpose:    Reconciles Star Schema KPIs against Power BI DAX measures:
               1. Executive Hospital Capacity, ALOS Variance, Readmissions & Margin
               2. Department Bed Occupancy, Excess LOS Cost & Margin Quartiles
               3. MS-DRG Benchmark LOS Variance, Excess Cost & Readmission Hotspots
               4. Payer Reimbursement Gap, Denials & Contribution Margin Bridge
               5. Monthly Capacity Utilization, LAG() MoM Margin & 3M Rolling ALOS
               6. Patient 30-Day Readmission Cohort & Time-to-Return Distribution
   ============================================================================= */

-- -----------------------------------------------------------------------------
-- 1. Executive Hospital Capacity, ALOS Variance, Readmissions & Margin Summary
-- -----------------------------------------------------------------------------
WITH ReadmissionFlags AS (
    SELECT
        f.*,
        LEAD(adm_d.day_seq) OVER (
            PARTITION BY f.patient_id
            ORDER BY adm_d.day_seq, f.admission_id
        ) - dis_d.day_seq AS days_to_next_admission
    FROM fact_inpatient_admissions AS f
    INNER JOIN dim_date AS dis_d
        ON f.date_key = dis_d.date_key
    INNER JOIN dim_date AS adm_d
        ON f.admission_date_key = adm_d.date_key
),
CapacityBase AS (
    SELECT
        SUM(staffed_beds) AS total_staffed_beds
    FROM dim_department
),
PeriodDays AS (
    SELECT
        COUNT(*) AS calendar_days
    FROM dim_date
)
SELECT
    COUNT(*)                                                                            AS total_discharges,
    COUNT(DISTINCT rf.patient_id)                                                       AS unique_patients,
    SUM(rf.actual_los_days)                                                             AS total_bed_days,
    cb.total_staffed_beds * pd.calendar_days                                            AS available_bed_days,
    ROUND(100.0 * SUM(rf.actual_los_days) / NULLIF(cb.total_staffed_beds * pd.calendar_days, 0), 2) AS bed_occupancy_rate_pct,
    ROUND(AVG(CAST(rf.actual_los_days AS FLOAT)), 2)                                    AS actual_alos_days,
    ROUND(AVG(CAST(rf.benchmark_los_days AS FLOAT)), 2)                                 AS benchmark_alos_days,
    ROUND(SUM(rf.excess_los_days), 2)                                                   AS total_excess_los_days,
    ROUND(SUM(rf.excess_los_cost_usd), 2)                                               AS excess_los_cost_usd,
    SUM(CASE WHEN rf.days_to_next_admission BETWEEN 0 AND 30 THEN 1 ELSE 0 END)         AS readmissions_30d,
    ROUND(
        100.0 * SUM(CASE WHEN rf.days_to_next_admission BETWEEN 0 AND 30 THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    )                                                                                   AS readmission_rate_30d_pct,
    ROUND(SUM(rf.gross_billed_charges_usd), 2)                                          AS gross_billed_charges_usd,
    ROUND(SUM(rf.contractual_allowance_usd), 2)                                         AS contractual_allowance_usd,
    ROUND(SUM(rf.denied_or_uncollected_usd), 2)                                         AS denied_or_uncollected_usd,
    ROUND(SUM(rf.net_reimbursement_usd), 2)                                             AS net_reimbursement_usd,
    ROUND(100.0 * SUM(rf.net_reimbursement_usd) / NULLIF(SUM(rf.gross_billed_charges_usd), 0), 2) AS net_reimbursement_ratio_pct,
    ROUND(SUM(rf.total_case_cost_usd), 2)                                               AS total_case_cost_usd,
    ROUND(SUM(rf.total_case_cost_usd) / NULLIF(COUNT(*), 0), 2)                         AS cost_per_case_usd,
    ROUND(SUM(rf.net_reimbursement_usd) / NULLIF(COUNT(*), 0), 2)                       AS reimbursement_per_case_usd,
    ROUND(SUM(rf.case_contribution_margin_usd), 2)                                      AS case_contribution_margin_usd,
    ROUND(100.0 * SUM(rf.case_contribution_margin_usd) / NULLIF(SUM(rf.net_reimbursement_usd), 0), 2) AS contribution_margin_pct,
    ROUND(100.0 * SUM(rf.is_denial_flag) / NULLIF(COUNT(*), 0), 2)                      AS claim_denial_rate_pct
FROM ReadmissionFlags AS rf
CROSS JOIN CapacityBase AS cb
CROSS JOIN PeriodDays AS pd
GROUP BY cb.total_staffed_beds, pd.calendar_days;


-- -----------------------------------------------------------------------------
-- 2. Department Bed Occupancy, Excess LOS Cost & Margin Ranking
-- -----------------------------------------------------------------------------
WITH ReadmissionFlags AS (
    SELECT
        f.*,
        LEAD(adm_d.day_seq) OVER (
            PARTITION BY f.patient_id
            ORDER BY adm_d.day_seq, f.admission_id
        ) - dis_d.day_seq AS days_to_next_admission
    FROM fact_inpatient_admissions AS f
    INNER JOIN dim_date AS dis_d
        ON f.date_key = dis_d.date_key
    INNER JOIN dim_date AS adm_d
        ON f.admission_date_key = adm_d.date_key
),
PeriodDays AS (
    SELECT COUNT(*) AS calendar_days FROM dim_date
),
DeptAgg AS (
    SELECT
        dept.department_key,
        dept.department_code,
        dept.department_name,
        dept.service_line,
        dept.staffed_beds,
        dept.staffed_beds * pd.calendar_days                                             AS available_bed_days,
        COUNT(*)                                                                         AS discharges,
        SUM(rf.actual_los_days)                                                          AS bed_days_used,
        AVG(CAST(rf.actual_los_days AS FLOAT))                                           AS actual_alos_days,
        AVG(CAST(rf.benchmark_los_days AS FLOAT))                                        AS benchmark_alos_days,
        SUM(rf.excess_los_days)                                                          AS excess_los_days,
        SUM(rf.excess_los_cost_usd)                                                      AS excess_los_cost_usd,
        SUM(CASE WHEN rf.days_to_next_admission BETWEEN 0 AND 30 THEN 1 ELSE 0 END)      AS readmissions_30d,
        SUM(rf.net_reimbursement_usd)                                                    AS net_reimbursement_usd,
        SUM(rf.total_case_cost_usd)                                                      AS total_case_cost_usd,
        SUM(rf.case_contribution_margin_usd)                                             AS case_contribution_margin_usd
    FROM ReadmissionFlags AS rf
    INNER JOIN dim_department AS dept
        ON rf.department_key = dept.department_key
    CROSS JOIN PeriodDays AS pd
    GROUP BY
        dept.department_key,
        dept.department_code,
        dept.department_name,
        dept.service_line,
        dept.staffed_beds,
        pd.calendar_days
)
SELECT
    department_code,
    department_name,
    service_line,
    staffed_beds,
    discharges,
    ROUND(100.0 * discharges / NULLIF(SUM(discharges) OVER (), 0), 2)                    AS discharge_share_pct,
    bed_days_used,
    available_bed_days,
    ROUND(100.0 * bed_days_used / NULLIF(available_bed_days, 0), 2)                      AS bed_occupancy_rate_pct,
    ROUND(actual_alos_days, 2)                                                           AS actual_alos_days,
    ROUND(benchmark_alos_days, 2)                                                        AS benchmark_alos_days,
    ROUND(excess_los_days, 2)                                                            AS excess_los_days,
    ROUND(excess_los_cost_usd, 2)                                                        AS excess_los_cost_usd,
    ROUND(100.0 * readmissions_30d / NULLIF(discharges, 0), 2)                           AS readmission_rate_30d_pct,
    ROUND(net_reimbursement_usd, 2)                                                      AS net_reimbursement_usd,
    ROUND(total_case_cost_usd / NULLIF(discharges, 0), 2)                                AS cost_per_case_usd,
    ROUND(case_contribution_margin_usd, 2)                                               AS case_contribution_margin_usd,
    DENSE_RANK() OVER (ORDER BY case_contribution_margin_usd DESC)                       AS margin_rank
FROM DeptAgg
ORDER BY case_contribution_margin_usd DESC;


-- -----------------------------------------------------------------------------
-- 3. MS-DRG Benchmark LOS Variance, Excess Cost & 30-Day Readmission Hotspots
-- -----------------------------------------------------------------------------
WITH ReadmissionFlags AS (
    SELECT
        f.*,
        LEAD(adm_d.day_seq) OVER (
            PARTITION BY f.patient_id
            ORDER BY adm_d.day_seq, f.admission_id
        ) - dis_d.day_seq AS days_to_next_admission
    FROM fact_inpatient_admissions AS f
    INNER JOIN dim_date AS dis_d
        ON f.date_key = dis_d.date_key
    INNER JOIN dim_date AS adm_d
        ON f.admission_date_key = adm_d.date_key
),
DrgAgg AS (
    SELECT
        drg.drg_code,
        drg.drg_description,
        drg.clinical_category,
        drg.severity_tier,
        drg.case_mix_weight,
        drg.cms_benchmark_los_days,
        COUNT(*)                                                                         AS discharges,
        AVG(CAST(rf.actual_los_days AS FLOAT))                                           AS actual_alos_days,
        SUM(rf.excess_los_days)                                                          AS excess_los_days,
        SUM(rf.excess_los_cost_usd)                                                      AS excess_los_cost_usd,
        SUM(CASE WHEN rf.days_to_next_admission BETWEEN 0 AND 30 THEN 1 ELSE 0 END)      AS readmissions_30d,
        SUM(rf.net_reimbursement_usd)                                                    AS net_reimbursement_usd,
        SUM(rf.total_case_cost_usd)                                                      AS total_case_cost_usd,
        SUM(rf.case_contribution_margin_usd)                                             AS case_contribution_margin_usd
    FROM ReadmissionFlags AS rf
    INNER JOIN dim_drg_procedure AS drg
        ON rf.drg_key = drg.drg_key
    GROUP BY
        drg.drg_code,
        drg.drg_description,
        drg.clinical_category,
        drg.severity_tier,
        drg.case_mix_weight,
        drg.cms_benchmark_los_days
)
SELECT
    drg_code,
    drg_description,
    clinical_category,
    severity_tier,
    case_mix_weight,
    discharges,
    ROUND(actual_alos_days, 2)                                                           AS actual_alos_days,
    cms_benchmark_los_days,
    ROUND(actual_alos_days - cms_benchmark_los_days, 2)                                  AS alos_variance_days,
    ROUND(excess_los_days, 2)                                                            AS excess_los_days,
    ROUND(excess_los_cost_usd, 2)                                                        AS excess_los_cost_usd,
    ROUND(100.0 * excess_los_cost_usd / NULLIF(SUM(excess_los_cost_usd) OVER (), 0), 2)  AS excess_cost_pareto_pct,
    ROUND(100.0 * readmissions_30d / NULLIF(discharges, 0), 2)                           AS readmission_rate_30d_pct,
    ROUND(total_case_cost_usd / NULLIF(discharges, 0), 2)                                AS cost_per_case_usd,
    ROUND(net_reimbursement_usd / NULLIF(discharges, 0), 2)                              AS reimbursement_per_case_usd,
    ROUND(case_contribution_margin_usd, 2)                                               AS case_contribution_margin_usd
FROM DrgAgg
ORDER BY excess_los_cost_usd DESC;


-- -----------------------------------------------------------------------------
-- 4. Payer Reimbursement Gap, Denials & Contribution Margin Bridge
-- -----------------------------------------------------------------------------
WITH ReadmissionFlags AS (
    SELECT
        f.*,
        LEAD(adm_d.day_seq) OVER (
            PARTITION BY f.patient_id
            ORDER BY adm_d.day_seq, f.admission_id
        ) - dis_d.day_seq AS days_to_next_admission
    FROM fact_inpatient_admissions AS f
    INNER JOIN dim_date AS dis_d
        ON f.date_key = dis_d.date_key
    INNER JOIN dim_date AS adm_d
        ON f.admission_date_key = adm_d.date_key
)
SELECT
    p.payer_code,
    p.payer_name,
    p.payer_group,
    p.reimbursement_model,
    COUNT(*)                                                                             AS discharges,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2)                        AS case_mix_share_pct,
    ROUND(SUM(rf.gross_billed_charges_usd), 2)                                           AS gross_billed_charges_usd,
    ROUND(SUM(rf.contractual_allowance_usd), 2)                                          AS contractual_allowance_usd,
    ROUND(SUM(rf.denied_or_uncollected_usd), 2)                                          AS denied_or_uncollected_usd,
    ROUND(SUM(rf.net_reimbursement_usd), 2)                                              AS net_reimbursement_usd,
    ROUND(100.0 * SUM(rf.net_reimbursement_usd) / NULLIF(SUM(rf.gross_billed_charges_usd), 0), 2) AS net_reimbursement_ratio_pct,
    ROUND(100.0 * SUM(rf.is_denial_flag) / NULLIF(COUNT(*), 0), 2)                       AS claim_denial_rate_pct,
    ROUND(SUM(rf.total_case_cost_usd), 2)                                                AS total_case_cost_usd,
    ROUND(SUM(rf.total_case_cost_usd) / NULLIF(COUNT(*), 0), 2)                          AS cost_per_case_usd,
    ROUND(SUM(rf.net_reimbursement_usd) / NULLIF(COUNT(*), 0), 2)                        AS reimbursement_per_case_usd,
    ROUND(SUM(rf.case_contribution_margin_usd), 2)                                       AS case_contribution_margin_usd,
    ROUND(SUM(rf.case_contribution_margin_usd) / NULLIF(COUNT(*), 0), 2)                 AS margin_per_case_usd,
    ROUND(
        100.0 * SUM(CASE WHEN rf.days_to_next_admission BETWEEN 0 AND 30 THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    )                                                                                    AS readmission_rate_30d_pct,
    NTILE(4) OVER (ORDER BY SUM(rf.case_contribution_margin_usd) DESC)                   AS payer_margin_quartile
FROM ReadmissionFlags AS rf
INNER JOIN dim_payer AS p
    ON rf.payer_key = p.payer_key
GROUP BY
    p.payer_code,
    p.payer_name,
    p.payer_group,
    p.reimbursement_model
ORDER BY case_contribution_margin_usd DESC;


-- -----------------------------------------------------------------------------
-- 5. Monthly Capacity Utilization, LAG() MoM Margin & 3M Rolling ALOS
-- -----------------------------------------------------------------------------
WITH ReadmissionFlags AS (
    SELECT
        f.*,
        LEAD(adm_d.day_seq) OVER (
            PARTITION BY f.patient_id
            ORDER BY adm_d.day_seq, f.admission_id
        ) - dis_d.day_seq AS days_to_next_admission
    FROM fact_inpatient_admissions AS f
    INNER JOIN dim_date AS dis_d
        ON f.date_key = dis_d.date_key
    INNER JOIN dim_date AS adm_d
        ON f.admission_date_key = adm_d.date_key
),
CapacityBase AS (
    SELECT SUM(staffed_beds) AS total_staffed_beds FROM dim_department
),
MonthlyOps AS (
    SELECT
        d.year_month,
        d.year_month_int,
        MAX(d.days_in_month) * cb.total_staffed_beds                                     AS available_bed_days,
        COUNT(*)                                                                         AS discharges,
        SUM(rf.actual_los_days)                                                          AS bed_days_used,
        AVG(CAST(rf.actual_los_days AS FLOAT))                                           AS actual_alos_days,
        SUM(rf.excess_los_cost_usd)                                                      AS excess_los_cost_usd,
        100.0 * SUM(CASE WHEN rf.days_to_next_admission BETWEEN 0 AND 30 THEN 1 ELSE 0 END)
            / NULLIF(COUNT(*), 0)                                                        AS readmission_rate_30d_pct,
        SUM(rf.net_reimbursement_usd)                                                    AS net_reimbursement_usd,
        SUM(rf.case_contribution_margin_usd)                                             AS case_contribution_margin_usd
    FROM ReadmissionFlags AS rf
    INNER JOIN dim_date AS d
        ON rf.date_key = d.date_key
    CROSS JOIN CapacityBase AS cb
    GROUP BY d.year_month, d.year_month_int, cb.total_staffed_beds
)
SELECT
    year_month,
    discharges,
    bed_days_used,
    available_bed_days,
    ROUND(100.0 * bed_days_used / NULLIF(available_bed_days, 0), 2)                      AS bed_occupancy_rate_pct,
    ROUND(actual_alos_days, 2)                                                           AS actual_alos_days,
    ROUND(
        AVG(actual_alos_days) OVER (
            ORDER BY year_month_int
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    )                                                                                    AS alos_rolling_3m_days,
    ROUND(excess_los_cost_usd, 2)                                                        AS excess_los_cost_usd,
    ROUND(readmission_rate_30d_pct, 2)                                                   AS readmission_rate_30d_pct,
    ROUND(net_reimbursement_usd, 2)                                                      AS net_reimbursement_usd,
    ROUND(case_contribution_margin_usd, 2)                                               AS case_contribution_margin_usd,
    ROUND(
        100.0 * (case_contribution_margin_usd - LAG(case_contribution_margin_usd) OVER (ORDER BY year_month_int))
        / NULLIF(ABS(LAG(case_contribution_margin_usd) OVER (ORDER BY year_month_int)), 0),
        2
    )                                                                                    AS margin_mom_pct
FROM MonthlyOps
ORDER BY year_month_int;


-- -----------------------------------------------------------------------------
-- 6. Patient 30-Day Readmission Window Breakdown by Return Bucket
-- -----------------------------------------------------------------------------
WITH ReadmissionPairs AS (
    SELECT
        f.admission_id,
        f.patient_id,
        dept.department_name,
        drg.drg_code,
        LEAD(adm_d.day_seq) OVER (
            PARTITION BY f.patient_id
            ORDER BY adm_d.day_seq, f.admission_id
        ) - dis_d.day_seq AS days_to_next_admission,
        f.total_case_cost_usd
    FROM fact_inpatient_admissions AS f
    INNER JOIN dim_date AS dis_d
        ON f.date_key = dis_d.date_key
    INNER JOIN dim_date AS adm_d
        ON f.admission_date_key = adm_d.date_key
    INNER JOIN dim_department AS dept
        ON f.department_key = dept.department_key
    INNER JOIN dim_drg_procedure AS drg
        ON f.drg_key = drg.drg_key
),
Bucketed AS (
    SELECT
        CASE
            WHEN days_to_next_admission IS NULL THEN 'No_Subsequent_Admission'
            WHEN days_to_next_admission <= 7    THEN '01_0_to_7_Days'
            WHEN days_to_next_admission <= 15   THEN '02_8_to_15_Days'
            WHEN days_to_next_admission <= 30   THEN '03_16_to_30_Days'
            ELSE '04_Over_30_Days'
        END AS return_window_bucket,
        total_case_cost_usd
    FROM ReadmissionPairs
)
SELECT
    return_window_bucket,
    COUNT(*)                                                                             AS discharge_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2)                        AS share_of_discharges_pct,
    ROUND(SUM(total_case_cost_usd), 2)                                                   AS index_stay_cost_usd
FROM Bucketed
GROUP BY return_window_bucket
ORDER BY return_window_bucket;
