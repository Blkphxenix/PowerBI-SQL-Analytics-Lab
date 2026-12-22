// =============================================================================
// Project 01: Omnichannel Retail Margin, Promo Erosion & Store Performance BI
// File:       powerquery/load_star_schema.pq
// Purpose:    Parameterized Power Query (M) loader for all 6 Star Schema CSVs.
// Usage:      In Power BI Desktop -> Manage Parameters -> create text parameter
//             named `SourceFolder` pointing to `.../projects/01-.../data`.
// =============================================================================

let
    // Helper function for consistent UTF-8 CSV ingestion & whitespace hygiene
    fnLoadCsv = (fileName as text) as table =>
        let
            FilePath = Text.TrimEnd(SourceFolder, {"/", "\"}) & "/" & fileName,
            RawCsv   = Csv.Document(
                File.Contents(FilePath),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(RawCsv, [PromoteAllScalars = true])
        in
            Promoted,

    // 1. dim_date
    dim_date = Table.TransformColumnTypes(
        fnLoadCsv("dim_date.csv"),
        {
            {"date_key", Int64.Type},
            {"full_date", type date},
            {"calendar_year", Int64.Type},
            {"calendar_quarter", type text},
            {"calendar_month", Int64.Type},
            {"month_name", type text},
            {"year_month", type text},
            {"year_month_int", Int64.Type},
            {"day_of_week_iso", Int64.Type},
            {"is_weekend", Int64.Type}
        }
    ),

    // 2. dim_store
    dim_store = Table.TransformColumnTypes(
        fnLoadCsv("dim_store.csv"),
        {
            {"store_key", Int64.Type},
            {"store_code", type text},
            {"store_name", type text},
            {"region", type text},
            {"store_format", type text},
            {"sqft_area", Int64.Type},
            {"monthly_rent_usd", Currency.Type}
        }
    ),

    // 3. dim_product
    dim_product = Table.TransformColumnTypes(
        fnLoadCsv("dim_product.csv"),
        {
            {"product_key", Int64.Type},
            {"sku_code", type text},
            {"product_name", type text},
            {"category", type text},
            {"brand_tier", type text},
            {"list_price_usd", Currency.Type},
            {"standard_cost_usd", Currency.Type}
        }
    ),

    // 4. dim_channel
    dim_channel = Table.TransformColumnTypes(
        fnLoadCsv("dim_channel.csv"),
        {
            {"channel_key", Int64.Type},
            {"channel_code", type text},
            {"channel_name", type text},
            {"channel_group", type text},
            {"fulfillment_fee_rate", Percentage.Type}
        }
    ),

    // 5. dim_promotion
    dim_promotion = Table.TransformColumnTypes(
        fnLoadCsv("dim_promotion.csv"),
        {
            {"promo_key", Int64.Type},
            {"promo_code", type text},
            {"promo_name", type text},
            {"promo_mechanic", type text},
            {"planned_depth_rate", Percentage.Type},
            {"is_discounted", Int64.Type}
        }
    ),

    // 6. fact_retail_sales
    fact_retail_sales = Table.TransformColumnTypes(
        fnLoadCsv("fact_retail_sales.csv"),
        {
            {"order_line_id", Int64.Type},
            {"order_id", type text},
            {"date_key", Int64.Type},
            {"store_key", Int64.Type},
            {"product_key", Int64.Type},
            {"channel_key", Int64.Type},
            {"promo_key", Int64.Type},
            {"units_sold", Int64.Type},
            {"gross_sales_usd", Currency.Type},
            {"promo_discount_usd", Currency.Type},
            {"return_refund_usd", Currency.Type},
            {"net_sales_usd", Currency.Type},
            {"cogs_usd", Currency.Type},
            {"fulfillment_cost_usd", Currency.Type},
            {"contribution_margin_usd", Currency.Type},
            {"is_returned", Int64.Type}
        }
    ),

    ModelTables = [
        dim_date          = dim_date,
        dim_store         = dim_store,
        dim_product       = dim_product,
        dim_channel       = dim_channel,
        dim_promotion     = dim_promotion,
        fact_retail_sales = fact_retail_sales
    ]
in
    ModelTables
