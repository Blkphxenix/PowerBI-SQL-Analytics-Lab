// =============================================================================
// Project 03: Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement
// File:       powerquery/load_star_schema.pq
// Purpose:    Parameterized Power Query (M) loader for all 5 Star Schema CSVs.
// Usage:      In Power BI Desktop -> Manage Parameters -> create text parameter
//             named `SourceFolder` pointing to `.../projects/03-.../data`.
// =============================================================================

let
    // Helper function: UTF-8 ingestion, header promotion, and text trim/clean hygiene
    fnLoadCsv = (fileName as text, textColumns as list) as table =>
        let
            FilePath = Text.TrimEnd(SourceFolder, {"/", "\"}) & "/" & fileName,
            RawCsv   = Csv.Document(
                File.Contents(FilePath),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
            ),
            Promoted = Table.PromoteHeaders(RawCsv, [PromoteAllScalars = true]),
            Cleaned  = Table.TransformColumns(
                Promoted,
                List.Transform(
                    textColumns,
                    each {_, (val) => if val = null then null else Text.Trim(Text.Clean(Text.From(val))), type text}
                )
            )
        in
            Cleaned,

    // 1. dim_date
    dim_date = Table.TransformColumnTypes(
        fnLoadCsv("dim_date.csv", {"calendar_quarter", "month_name", "year_month"}),
        {
            {"date_key", Int64.Type},
            {"full_date", type date},
            {"day_seq", Int64.Type},
            {"calendar_year", Int64.Type},
            {"calendar_quarter", type text},
            {"calendar_month", Int64.Type},
            {"month_name", type text},
            {"year_month", type text},
            {"year_month_int", Int64.Type},
            {"days_in_month", Int64.Type},
            {"is_weekend", Int64.Type}
        }
    ),

    // 2. dim_department
    dim_department = Table.TransformColumnTypes(
        fnLoadCsv("dim_department.csv", {"department_code", "department_name", "service_line"}),
        {
            {"department_key", Int64.Type},
            {"department_code", type text},
            {"department_name", type text},
            {"service_line", type text},
            {"staffed_beds", Int64.Type},
            {"licensed_beds", Int64.Type},
            {"nurse_to_bed_ratio", type number},
            {"daily_bed_overhead_usd", Currency.Type}
        }
    ),

    // 3. dim_drg_procedure
    dim_drg_procedure = Table.TransformColumnTypes(
        fnLoadCsv("dim_drg_procedure.csv", {"drg_code", "drg_description", "clinical_category", "severity_tier"}),
        {
            {"drg_key", Int64.Type},
            {"drg_code", type text},
            {"drg_description", type text},
            {"clinical_category", type text},
            {"severity_tier", type text},
            {"cms_benchmark_los_days", type number},
            {"case_mix_weight", type number},
            {"std_daily_direct_cost_usd", Currency.Type}
        }
    ),

    // 4. dim_payer
    dim_payer = Table.TransformColumnTypes(
        fnLoadCsv("dim_payer.csv", {"payer_code", "payer_name", "payer_group", "reimbursement_model"}),
        {
            {"payer_key", Int64.Type},
            {"payer_code", type text},
            {"payer_name", type text},
            {"payer_group", type text},
            {"reimbursement_model", type text},
            {"contract_rate_multiplier", type number},
            {"denial_rate_baseline", Percentage.Type}
        }
    ),

    // 5. fact_inpatient_admissions
    fact_inpatient_admissions = Table.TransformColumnTypes(
        fnLoadCsv(
            "fact_inpatient_admissions.csv",
            {"encounter_number", "patient_id", "admission_source", "discharge_disposition"}
        ),
        {
            {"admission_id", Int64.Type},
            {"encounter_number", type text},
            {"patient_id", type text},
            {"date_key", Int64.Type},
            {"admission_date_key", Int64.Type},
            {"admission_date", type date},
            {"discharge_date", type date},
            {"department_key", Int64.Type},
            {"drg_key", Int64.Type},
            {"payer_key", Int64.Type},
            {"admission_source", type text},
            {"discharge_disposition", type text},
            {"actual_los_days", Int64.Type},
            {"benchmark_los_days", type number},
            {"excess_los_days", type number},
            {"gross_billed_charges_usd", Currency.Type},
            {"contractual_allowance_usd", Currency.Type},
            {"denied_or_uncollected_usd", Currency.Type},
            {"net_reimbursement_usd", Currency.Type},
            {"direct_clinical_cost_usd", Currency.Type},
            {"allocated_bed_overhead_usd", Currency.Type},
            {"total_case_cost_usd", Currency.Type},
            {"excess_los_cost_usd", Currency.Type},
            {"case_contribution_margin_usd", Currency.Type},
            {"is_denial_flag", Int64.Type}
        }
    ),

    ModelTables = [
        dim_date                  = dim_date,
        dim_department            = dim_department,
        dim_drg_procedure         = dim_drg_procedure,
        dim_payer                 = dim_payer,
        fact_inpatient_admissions = fact_inpatient_admissions
    ]
in
    ModelTables
