// =============================================================================
// Project 02: Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL BI
// File:       powerquery/load_star_schema.pq
// Purpose:    Parameterized Power Query (M) loader for all 5 Star Schema CSVs.
// Usage:      In Power BI Desktop -> Manage Parameters -> create text parameter
//             named `SourceFolder` pointing to `.../projects/02-.../data`.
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
            {"calendar_year", Int64.Type},
            {"calendar_quarter", type text},
            {"calendar_month", Int64.Type},
            {"month_name", type text},
            {"year_month", type text},
            {"year_month_int", Int64.Type},
            {"is_month_end", Int64.Type}
        }
    ),

    // 2. dim_branch
    dim_branch = Table.TransformColumnTypes(
        fnLoadCsv("dim_branch.csv", {"branch_code", "branch_name", "region", "branch_tier"}),
        {
            {"branch_key", Int64.Type},
            {"branch_code", type text},
            {"branch_name", type text},
            {"region", type text},
            {"branch_tier", type text},
            {"rm_headcount", Int64.Type},
            {"monthly_operating_cost_usd", Currency.Type}
        }
    ),

    // 3. dim_borrower_segment
    dim_borrower_segment = Table.TransformColumnTypes(
        fnLoadCsv("dim_borrower_segment.csv", {"segment_code", "segment_name", "industry_focus", "risk_tier"}),
        {
            {"segment_key", Int64.Type},
            {"segment_code", type text},
            {"segment_name", type text},
            {"industry_focus", type text},
            {"risk_tier", type text},
            {"base_pd_12m", Percentage.Type}
        }
    ),

    // 4. dim_loan_product
    dim_loan_product = Table.TransformColumnTypes(
        fnLoadCsv("dim_loan_product.csv", {"product_code", "product_name", "facility_type", "collateral_status"}),
        {
            {"product_key", Int64.Type},
            {"product_code", type text},
            {"product_name", type text},
            {"facility_type", type text},
            {"collateral_status", type text},
            {"lgd_rate", Percentage.Type},
            {"base_interest_rate", Percentage.Type},
            {"origination_fee_rate", Percentage.Type}
        }
    ),

    // 5. fact_loan_monthly_snapshots
    fact_loan_monthly_snapshots = Table.TransformColumnTypes(
        fnLoadCsv("fact_loan_monthly_snapshots.csv", {"loan_id", "origination_vintage", "origination_month", "dpd_bucket"}),
        {
            {"snapshot_id", Int64.Type},
            {"loan_id", type text},
            {"date_key", Int64.Type},
            {"branch_key", Int64.Type},
            {"segment_key", Int64.Type},
            {"product_key", Int64.Type},
            {"origination_vintage", type text},
            {"origination_month", type text},
            {"loan_age_months", Int64.Type},
            {"principal_original_usd", Currency.Type},
            {"ead_usd", Currency.Type},
            {"dpd_days", Int64.Type},
            {"dpd_bucket", type text},
            {"dpd_bucket_order", Int64.Type},
            {"ifrs9_stage", Int64.Type},
            {"pd_12m", Percentage.Type},
            {"lgd_rate", Percentage.Type},
            {"ecl_provision_usd", Currency.Type},
            {"interest_rate_annual", Percentage.Type},
            {"monthly_interest_income_usd", Currency.Type},
            {"monthly_funding_cost_usd", Currency.Type},
            {"monthly_ecl_charge_usd", Currency.Type},
            {"risk_adjusted_net_income_usd", Currency.Type}
        }
    ),

    ModelTables = [
        dim_date                    = dim_date,
        dim_branch                  = dim_branch,
        dim_borrower_segment        = dim_borrower_segment,
        dim_loan_product            = dim_loan_product,
        fact_loan_monthly_snapshots = fact_loan_monthly_snapshots
    ]
in
    ModelTables
