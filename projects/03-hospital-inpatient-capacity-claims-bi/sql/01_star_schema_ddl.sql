/* =============================================================================
   Project 03: Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement
   File:       sql/01_star_schema_ddl.sql
   Dialect:    Microsoft SQL Server (T-SQL)
   Model:      Dimensional Star Schema (4 Conformed Dimensions + 1 Encounter Fact)
   Grain:      One row per discharged inpatient hospital encounter
   ============================================================================= */

IF OBJECT_ID('dbo.fact_inpatient_admissions', 'U') IS NOT NULL DROP TABLE dbo.fact_inpatient_admissions;
IF OBJECT_ID('dbo.dim_payer', 'U')                 IS NOT NULL DROP TABLE dbo.dim_payer;
IF OBJECT_ID('dbo.dim_drg_procedure', 'U')         IS NOT NULL DROP TABLE dbo.dim_drg_procedure;
IF OBJECT_ID('dbo.dim_department', 'U')            IS NOT NULL DROP TABLE dbo.dim_department;
IF OBJECT_ID('dbo.dim_date', 'U')                  IS NOT NULL DROP TABLE dbo.dim_date;
GO

-- 1. Conformed Date Dimension (Marked as Official Date Table in Power BI)
CREATE TABLE dbo.dim_date (
    date_key         INT         NOT NULL,
    full_date        DATE        NOT NULL,
    day_seq          SMALLINT    NOT NULL,
    calendar_year    SMALLINT    NOT NULL,
    calendar_quarter CHAR(7)     NOT NULL,
    calendar_month   TINYINT     NOT NULL,
    month_name       VARCHAR(12) NOT NULL,
    year_month       CHAR(7)     NOT NULL,
    year_month_int   INT         NOT NULL,
    days_in_month    TINYINT     NOT NULL,
    is_weekend       BIT         NOT NULL,
    CONSTRAINT PK_dim_date PRIMARY KEY CLUSTERED (date_key),
    CONSTRAINT UQ_dim_date_full_date UNIQUE (full_date),
    CONSTRAINT UQ_dim_date_day_seq UNIQUE (day_seq)
);

-- 2. Inpatient Clinical Department Dimension
CREATE TABLE dbo.dim_department (
    department_key         INT           NOT NULL,
    department_code        VARCHAR(12)   NOT NULL,
    department_name        VARCHAR(48)   NOT NULL,
    service_line           VARCHAR(24)   NOT NULL,
    staffed_beds           SMALLINT      NOT NULL,
    licensed_beds          SMALLINT      NOT NULL,
    nurse_to_bed_ratio     DECIMAL(4,2)  NOT NULL,
    daily_bed_overhead_usd DECIMAL(10,2) NOT NULL,
    CONSTRAINT PK_dim_department PRIMARY KEY CLUSTERED (department_key),
    CONSTRAINT UQ_dim_department_code UNIQUE (department_code),
    CONSTRAINT CK_dim_department_beds CHECK (
        staffed_beds > 0
        AND licensed_beds >= staffed_beds
        AND nurse_to_bed_ratio > 0
        AND daily_bed_overhead_usd >= 0
    )
);

-- 3. MS-DRG Clinical Procedure & Benchmark Dimension
CREATE TABLE dbo.dim_drg_procedure (
    drg_key                    INT           NOT NULL,
    drg_code                   VARCHAR(12)   NOT NULL,
    drg_description            VARCHAR(64)   NOT NULL,
    clinical_category          VARCHAR(24)   NOT NULL,
    severity_tier              VARCHAR(16)   NOT NULL,
    cms_benchmark_los_days     DECIMAL(5,2)  NOT NULL,
    case_mix_weight            DECIMAL(6,4)  NOT NULL,
    std_daily_direct_cost_usd  DECIMAL(10,2) NOT NULL,
    CONSTRAINT PK_dim_drg_procedure PRIMARY KEY CLUSTERED (drg_key),
    CONSTRAINT UQ_dim_drg_code UNIQUE (drg_code),
    CONSTRAINT CK_dim_drg_severity CHECK (severity_tier IN ('Routine', 'Moderate_CC', 'High_MCC')),
    CONSTRAINT CK_dim_drg_metrics CHECK (
        cms_benchmark_los_days > 0
        AND case_mix_weight > 0
        AND std_daily_direct_cost_usd > 0
    )
);

-- 4. Payer & Contract Reimbursement Dimension
CREATE TABLE dbo.dim_payer (
    payer_key                INT          NOT NULL,
    payer_code               VARCHAR(12)  NOT NULL,
    payer_name               VARCHAR(48)  NOT NULL,
    payer_group              VARCHAR(24)  NOT NULL,
    reimbursement_model      VARCHAR(28)  NOT NULL,
    contract_rate_multiplier DECIMAL(5,4) NOT NULL,
    denial_rate_baseline     DECIMAL(5,4) NOT NULL,
    CONSTRAINT PK_dim_payer PRIMARY KEY CLUSTERED (payer_key),
    CONSTRAINT UQ_dim_payer_code UNIQUE (payer_code),
    CONSTRAINT CK_dim_payer_rates CHECK (
        contract_rate_multiplier > 0
        AND denial_rate_baseline >= 0
        AND denial_rate_baseline <= 1.0000
    )
);

-- 5. Transaction Fact Table: Discharged Inpatient Admissions
CREATE TABLE dbo.fact_inpatient_admissions (
    admission_id                 INT           NOT NULL,
    encounter_number             VARCHAR(20)   NOT NULL,
    patient_id                   VARCHAR(16)   NOT NULL,
    date_key                     INT           NOT NULL, -- Discharge Date (Active 1:* Relationship)
    admission_date_key           INT           NOT NULL, -- Admission Date (Inactive 1:* Relationship)
    admission_date               DATE          NOT NULL,
    discharge_date               DATE          NOT NULL,
    department_key               INT           NOT NULL,
    drg_key                      INT           NOT NULL,
    payer_key                    INT           NOT NULL,
    admission_source             VARCHAR(24)   NOT NULL,
    discharge_disposition        VARCHAR(24)   NOT NULL,
    actual_los_days              SMALLINT      NOT NULL,
    benchmark_los_days           DECIMAL(5,2)  NOT NULL,
    excess_los_days              DECIMAL(5,2)  NOT NULL,
    gross_billed_charges_usd     DECIMAL(12,2) NOT NULL,
    contractual_allowance_usd    DECIMAL(12,2) NOT NULL,
    denied_or_uncollected_usd    DECIMAL(12,2) NOT NULL,
    net_reimbursement_usd        DECIMAL(12,2) NOT NULL,
    direct_clinical_cost_usd     DECIMAL(12,2) NOT NULL,
    allocated_bed_overhead_usd   DECIMAL(12,2) NOT NULL,
    total_case_cost_usd          DECIMAL(12,2) NOT NULL,
    excess_los_cost_usd          DECIMAL(12,2) NOT NULL,
    case_contribution_margin_usd DECIMAL(12,2) NOT NULL,
    is_denial_flag               BIT           NOT NULL,
    CONSTRAINT PK_fact_inpatient_admissions PRIMARY KEY CLUSTERED (admission_id),
    CONSTRAINT UQ_fact_encounter_number UNIQUE (encounter_number),
    CONSTRAINT FK_fact_adm_discharge_date FOREIGN KEY (date_key)           REFERENCES dbo.dim_date (date_key),
    CONSTRAINT FK_fact_adm_admit_date     FOREIGN KEY (admission_date_key) REFERENCES dbo.dim_date (date_key),
    CONSTRAINT FK_fact_adm_department     FOREIGN KEY (department_key)     REFERENCES dbo.dim_department (department_key),
    CONSTRAINT FK_fact_adm_drg            FOREIGN KEY (drg_key)            REFERENCES dbo.dim_drg_procedure (drg_key),
    CONSTRAINT FK_fact_adm_payer          FOREIGN KEY (payer_key)          REFERENCES dbo.dim_payer (payer_key),
    CONSTRAINT CK_fact_adm_dates CHECK (
        discharge_date >= admission_date
        AND actual_los_days >= 1
        AND benchmark_los_days > 0
        AND excess_los_days >= 0
    ),
    CONSTRAINT CK_fact_adm_amounts CHECK (
        gross_billed_charges_usd > 0
        AND contractual_allowance_usd >= 0
        AND denied_or_uncollected_usd >= 0
        AND net_reimbursement_usd >= 0
        AND direct_clinical_cost_usd > 0
        AND allocated_bed_overhead_usd >= 0
        AND total_case_cost_usd > 0
        AND excess_los_cost_usd >= 0
    )
);
GO

-- Analytical covering indexes for capacity, DRG variance, and readmission windowing
CREATE NONCLUSTERED INDEX IX_fact_adm_date_dept
    ON dbo.fact_inpatient_admissions (date_key, department_key)
    INCLUDE (actual_los_days, excess_los_days, excess_los_cost_usd, net_reimbursement_usd, total_case_cost_usd, case_contribution_margin_usd);

CREATE NONCLUSTERED INDEX IX_fact_adm_patient_dates
    ON dbo.fact_inpatient_admissions (patient_id, admission_date_key)
    INCLUDE (date_key, department_key, drg_key, payer_key);

CREATE NONCLUSTERED INDEX IX_fact_adm_payer_drg
    ON dbo.fact_inpatient_admissions (payer_key, drg_key)
    INCLUDE (actual_los_days, benchmark_los_days, gross_billed_charges_usd, net_reimbursement_usd, total_case_cost_usd, case_contribution_margin_usd, is_denial_flag);
GO
