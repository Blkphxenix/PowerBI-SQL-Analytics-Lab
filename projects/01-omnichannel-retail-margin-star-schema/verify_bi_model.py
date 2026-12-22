"""Deterministic Star Schema generator, SQL/DAX reconciler, and 200-DPI dashboard plotter.

Project 01: Omnichannel Retail Margin, Promo Erosion & Store Performance BI
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
import sqlite3

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
PLOTS_DIR = BASE_DIR / "plots"

NAVY = "#0F172A"
SLATE = "#334155"
MUTED = "#94A3B8"
CRIMSON = "#DC2626"
BG = "#FFFFFF"


def build_dimensions() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create the five conformed dimensions for the retail Star Schema."""
    start = dt.date(2026, 4, 1)
    end = dt.date(2026, 9, 30)
    dates = pd.date_range(start, end, freq="D")
    dim_date = pd.DataFrame(
        {
            "date_key": [int(d.strftime("%Y%m%d")) for d in dates],
            "full_date": [d.strftime("%Y-%m-%d") for d in dates],
            "calendar_year": [d.year for d in dates],
            "calendar_quarter": [f"{d.year}-Q{(d.month - 1) // 3 + 1}" for d in dates],
            "calendar_month": [d.month for d in dates],
            "month_name": [d.strftime("%B") for d in dates],
            "year_month": [d.strftime("%Y-%m") for d in dates],
            "year_month_int": [d.year * 100 + d.month for d in dates],
            "day_of_week_iso": [d.isoweekday() for d in dates],
            "is_weekend": [1 if d.isoweekday() >= 6 else 0 for d in dates],
        }
    )

    dim_store = pd.DataFrame(
        [
            (1, "STR-01", "SDQ Agora Flagship", "Metro", "Flagship", 6800, 2650.00),
            (2, "STR-02", "SDQ BlueMall Anchor", "Metro", "Mall_Anchor", 5400, 2350.00),
            (3, "STR-03", "Piantini Urban Express", "Metro", "Urban_Express", 2600, 1450.00),
            (4, "STR-04", "Santiago Cibao Hub", "North", "Flagship", 5900, 2050.00),
            (5, "STR-05", "Punta Cana Resort Plaza", "East", "Mall_Anchor", 4800, 2100.00),
            (6, "STR-06", "San Isidro E-Fulfillment", "Metro", "Dark_Store", 7500, 1750.00),
            (7, "STR-07", "La Romana Coastal Outlet", "East", "Urban_Express", 3400, 1950.00),
            (8, "STR-08", "Puerto Plata Harbor Mall", "North", "Mall_Anchor", 4600, 2150.00),
        ],
        columns=[
            "store_key",
            "store_code",
            "store_name",
            "region",
            "store_format",
            "sqft_area",
            "monthly_rent_usd",
        ],
    )

    dim_product = pd.DataFrame(
        [
            (1, "SKU-101", "Ergonomic Mesh Task Chair", "Workspace", "Signature", 320.00, 152.00),
            (2, "SKU-102", "Dual-Motor Standing Desk", "Workspace", "Signature", 540.00, 268.00),
            (3, "SKU-103", "USB-C 4K Docking Station", "Electronics", "ProTech", 185.00, 88.00),
            (4, "SKU-104", "ANC Wireless Headset Pro", "Electronics", "ProTech", 240.00, 110.00),
            (5, "SKU-105", "27-Inch IPS QHD Monitor", "Electronics", "ProTech", 360.00, 198.00),
            (6, "SKU-106", "Mechanical Compact Keyboard", "Electronics", "CoreLine", 115.00, 52.00),
            (7, "SKU-107", "Modular Steel Shelving Unit", "Storage", "CoreLine", 210.00, 108.00),
            (8, "SKU-108", "Acoustic Desk Partition Pair", "Workspace", "Signature", 160.00, 74.00),
            (9, "SKU-109", "Smart LED Architect Lamp", "Lighting", "CoreLine", 85.00, 38.00),
            (10, "SKU-110", "Surge-Protected PDU Strip", "Accessories", "ValueBase", 58.00, 27.00),
            (11, "SKU-111", "Laptop Aluminum Riser Stand", "Accessories", "CoreLine", 68.00, 29.00),
            (12, "SKU-112", "Under-Desk Cable Spine Kit", "Accessories", "ValueBase", 45.00, 21.00),
            (13, "SKU-113", "Mobile Pedestal File Drawer", "Storage", "CoreLine", 175.00, 96.00),
            (14, "SKU-114", "Ambient Bias Monitor Lightbar", "Lighting", "ProTech", 98.00, 44.00),
            (15, "SKU-115", "Heavy-Duty Dual Monitor Arm", "Workspace", "ProTech", 145.00, 66.00),
            (16, "SKU-116", "Portable 1TB NVMe Vault SSD", "Electronics", "ProTech", 155.00, 86.00),
        ],
        columns=[
            "product_key",
            "sku_code",
            "product_name",
            "category",
            "brand_tier",
            "list_price_usd",
            "standard_cost_usd",
        ],
    )

    dim_channel = pd.DataFrame(
        [
            (1, "CHN-POS", "In-Store POS", "Physical", 0.0150),
            (2, "CHN-WEB", "Direct Web & App", "Digital_Owned", 0.0680),
            (3, "CHN-BOPIS", "Buy Online Pick Up In-Store", "Omnichannel", 0.0280),
            (4, "CHN-MKT", "3P Marketplace", "Third_Party", 0.1850),
        ],
        columns=[
            "channel_key",
            "channel_code",
            "channel_name",
            "channel_group",
            "fulfillment_fee_rate",
        ],
    )

    dim_promotion = pd.DataFrame(
        [
            (1, "PRM-NONE", "Full-Price Everyday", "No_Promo", 0.0000, 0),
            (2, "PRM-VIP10", "Loyalty Tier 10% Member", "Loyalty_Tier", 0.1000, 1),
            (3, "PRM-BND15", "Workspace Bundle 15%", "Cross_Sell_Bundle", 0.1500, 1),
            (4, "PRM-FLS30", "Flash Clearance 30%", "Flash_Markdown", 0.3000, 1),
            (5, "PRM-CPN40", "Stacked Influencer 40%", "Deep_Coupon", 0.4000, 1),
        ],
        columns=[
            "promo_key",
            "promo_code",
            "promo_name",
            "promo_mechanic",
            "planned_depth_rate",
            "is_discounted",
        ],
    )

    return dim_date, dim_store, dim_product, dim_channel, dim_promotion


def build_fact_sales(
    dim_date: pd.DataFrame,
    dim_store: pd.DataFrame,
    dim_product: pd.DataFrame,
    dim_channel: pd.DataFrame,
    dim_promotion: pd.DataFrame,
    n_rows: int = 1080,
) -> pd.DataFrame:
    """Generate deterministic omnichannel order lines with realistic promo & channel dynamics."""
    rng = np.random.default_rng(20261221)

    month_weights = {4: 0.145, 5: 0.155, 6: 0.165, 7: 0.170, 8: 0.195, 9: 0.170}
    date_probs = np.array([month_weights[m] * (1.18 if w else 1.0) for m, w in zip(dim_date["calendar_month"], dim_date["is_weekend"])])
    date_probs /= date_probs.sum()

    store_weights = np.array([0.19, 0.15, 0.10, 0.15, 0.13, 0.14, 0.07, 0.07])
    product_weights = np.array(
        [0.105, 0.095, 0.085, 0.080, 0.085, 0.060, 0.055, 0.050, 0.050, 0.040, 0.045, 0.035, 0.045, 0.045, 0.065, 0.060]
    )
    product_weights /= product_weights.sum()

    store_map = dim_store.set_index("store_key").to_dict("index")
    prod_map = dim_product.set_index("product_key").to_dict("index")
    chan_map = dim_channel.set_index("channel_key").to_dict("index")
    promo_map = dim_promotion.set_index("promo_key").to_dict("index")

    rows: list[dict[str, object]] = []
    order_seq = 10000

    for line_id in range(1, n_rows + 1):
        if line_id == 1 or rng.random() < 0.76:
            order_seq += 1
        order_id = f"ORD-2026-{order_seq}"

        d_idx = int(rng.choice(len(dim_date), p=date_probs))
        date_key = int(dim_date.iloc[d_idx]["date_key"])
        month_num = int(dim_date.iloc[d_idx]["calendar_month"])

        store_key = int(rng.choice(dim_store["store_key"], p=store_weights))
        s_fmt = store_map[store_key]["store_format"]

        if s_fmt == "Dark_Store":
            ch_probs = [0.00, 0.56, 0.06, 0.38]
        elif store_key in (7, 8):
            ch_probs = [0.36, 0.22, 0.10, 0.32]
        else:
            ch_probs = [0.48, 0.25, 0.17, 0.10]
        channel_key = int(rng.choice([1, 2, 3, 4], p=ch_probs))

        if channel_key == 4:
            pr_probs = [0.22, 0.12, 0.14, 0.28, 0.24]
        elif store_key in (7, 8):
            pr_probs = [0.24, 0.14, 0.14, 0.26, 0.22]
        elif month_num in (8, 9):
            pr_probs = [0.36, 0.18, 0.18, 0.17, 0.11]
        else:
            pr_probs = [0.48, 0.20, 0.17, 0.10, 0.05]
        promo_key = int(rng.choice([1, 2, 3, 4, 5], p=pr_probs))

        product_key = int(rng.choice(dim_product["product_key"], p=product_weights))
        prod = prod_map[product_key]
        promo = promo_map[promo_key]
        chan = chan_map[channel_key]

        base_units = [1, 2, 3, 4]
        unit_probs = [0.46, 0.33, 0.14, 0.07] if promo_key in (1, 2) else [0.34, 0.36, 0.20, 0.10]
        units = int(rng.choice(base_units, p=unit_probs))

        gross_sales = round(units * float(prod["list_price_usd"]), 2)
        depth = float(promo["planned_depth_rate"])
        if depth > 0:
            jitter = float(rng.uniform(-0.012, 0.018))
            eff_depth = min(max(depth + jitter, 0.03), 0.45)
            promo_discount = round(gross_sales * eff_depth, 2)
        else:
            promo_discount = 0.00

        ret_prob = 0.035
        if channel_key == 4:
            ret_prob += 0.085
        elif channel_key == 2:
            ret_prob += 0.035
        if promo_key in (4, 5):
            ret_prob += 0.065

        is_returned = 1 if rng.random() < ret_prob else 0
        discounted_gross = round(gross_sales - promo_discount, 2)
        if is_returned == 1:
            refund_share = 1.0 if rng.random() < 0.65 else 0.5
            return_refund = round(discounted_gross * refund_share, 2)
        else:
            return_refund = 0.00

        net_sales = round(gross_sales - promo_discount - return_refund, 2)
        # Returned units undergo partial salvage recovery (72% COGS recovery on full returns, 36% on half)
        retained_cost_factor = 1.0 if is_returned == 0 else (0.35 if return_refund >= discounted_gross * 0.99 else 0.68)
        cogs = round(units * float(prod["standard_cost_usd"]) * retained_cost_factor, 2)

        fee_rate = float(chan["fulfillment_fee_rate"])
        shipping_handling = 2.40 * units if channel_key in (2, 4) else (0.85 * units if channel_key == 3 else 0.35 * units)
        fulfillment_cost = round(discounted_gross * fee_rate + shipping_handling, 2)

        contribution_margin = round(net_sales - cogs - fulfillment_cost, 2)

        rows.append(
            {
                "order_line_id": line_id,
                "order_id": order_id,
                "date_key": date_key,
                "store_key": store_key,
                "product_key": product_key,
                "channel_key": channel_key,
                "promo_key": promo_key,
                "units_sold": units,
                "gross_sales_usd": gross_sales,
                "promo_discount_usd": promo_discount,
                "return_refund_usd": return_refund,
                "net_sales_usd": net_sales,
                "cogs_usd": cogs,
                "fulfillment_cost_usd": fulfillment_cost,
                "contribution_margin_usd": contribution_margin,
                "is_returned": is_returned,
            }
        )

    return pd.DataFrame(rows)


def run_sql_reconciliation(tables: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Load Star Schema into SQLite, assert zero orphan keys, and execute analytical SQL queries."""
    conn = sqlite3.connect(":memory:")
    for name, df in tables.items():
        df.to_sql(name, conn, index=False, if_exists="replace")

    orphan_checks = {
        "date_orphans": "SELECT COUNT(*) FROM fact_retail_sales f LEFT JOIN dim_date d ON f.date_key = d.date_key WHERE d.date_key IS NULL",
        "store_orphans": "SELECT COUNT(*) FROM fact_retail_sales f LEFT JOIN dim_store s ON f.store_key = s.store_key WHERE s.store_key IS NULL",
        "product_orphans": "SELECT COUNT(*) FROM fact_retail_sales f LEFT JOIN dim_product p ON f.product_key = p.product_key WHERE p.product_key IS NULL",
        "channel_orphans": "SELECT COUNT(*) FROM fact_retail_sales f LEFT JOIN dim_channel c ON f.channel_key = c.channel_key WHERE c.channel_key IS NULL",
        "promo_orphans": "SELECT COUNT(*) FROM fact_retail_sales f LEFT JOIN dim_promotion pr ON f.promo_key = pr.promo_key WHERE pr.promo_key IS NULL",
    }
    for check_name, sql in orphan_checks.items():
        cnt = int(conn.execute(sql).fetchone()[0])
        if cnt != 0:
            raise ValueError(f"Referential integrity violation: {check_name}={cnt}")

    sql_text = (BASE_DIR / "sql" / "02_analytical_sql_kpis.sql").read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]

    exec_summary = pd.read_sql_query(statements[0], conn).to_dict(orient="records")[0]
    promo_df = pd.read_sql_query(statements[1], conn)
    channel_df = pd.read_sql_query(statements[2], conn)
    store_df = pd.read_sql_query(statements[3], conn)
    monthly_df = pd.read_sql_query(statements[4], conn)
    pareto_df = pd.read_sql_query(statements[5], conn)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    promo_df.to_csv(OUTPUT_DIR / "promo_margin_erosion.csv", index=False)
    channel_df.to_csv(OUTPUT_DIR / "channel_unit_economics.csv", index=False)
    store_df.to_csv(OUTPUT_DIR / "store_operating_quartiles.csv", index=False)
    monthly_df.to_csv(OUTPUT_DIR / "monthly_trend_kpis.csv", index=False)
    pareto_df.to_csv(OUTPUT_DIR / "sku_abc_pareto.csv", index=False)

    summary = {
        "referential_integrity_orphans": 0,
        "executive_summary": exec_summary,
        "total_promo_unit_erosion_usd": round(float(promo_df["unit_margin_erosion_vs_fullprice_usd"].sum()), 2),
        "total_store_operating_profit_usd": round(float(store_df["store_operating_profit_usd"].sum()), 2),
        "total_allocated_rent_usd": round(float(store_df["allocated_rent_usd"].sum()), 2),
        "promo_breakdown": promo_df.to_dict(orient="records"),
        "channel_breakdown": channel_df.to_dict(orient="records"),
        "store_breakdown": store_df.to_dict(orient="records"),
        "monthly_trend": monthly_df.to_dict(orient="records"),
        "abc_counts": pareto_df["abc_margin_class"].value_counts().to_dict(),
        "top_5_skus": pareto_df.head(5).to_dict(orient="records"),
    }
    (OUTPUT_DIR / "verified_kpis.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    conn.close()
    return summary


def style_axis(ax: plt.Axes) -> None:
    ax.set_facecolor(BG)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors=SLATE, labelsize=9)


def generate_plots(summary: dict[str, object]) -> None:
    """Export two 200-DPI executive dashboard diagnostic figures."""
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"

    promo_df = pd.DataFrame(summary["promo_breakdown"]).sort_values("contribution_margin_pct", ascending=True)
    channel_df = pd.DataFrame(summary["channel_breakdown"]).sort_values("contribution_margin_pct", ascending=True)
    store_df = pd.DataFrame(summary["store_breakdown"]).sort_values("store_operating_profit_usd", ascending=True)
    monthly_df = pd.DataFrame(summary["monthly_trend"])

    # Figure 1: Promotional Margin Erosion & Channel Contribution Margin %
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200)
    fig.patch.set_facecolor(BG)

    colors_p = [CRIMSON if v < 20.0 else (SLATE if v < 40.0 else NAVY) for v in promo_df["contribution_margin_pct"]]
    bars1 = ax1.barh(promo_df["promo_name"], promo_df["contribution_margin_pct"], color=colors_p, height=0.58)
    style_axis(ax1)
    ax1.axvline(0, color="#94A3B8", linewidth=0.9)
    ax1.set_title("Contribution Margin % by Promotional Mechanic", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax1.set_xlabel("Contribution Margin (% of Net Sales)", fontsize=9.5, color=SLATE)
    ax1.set_xlim(-8, promo_df["contribution_margin_pct"].max() + 20)
    for bar, val, ero in zip(bars1, promo_df["contribution_margin_pct"], promo_df["unit_margin_erosion_vs_fullprice_usd"]):
        x_pos = val + 0.9 if val >= 0 else 0.9
        lbl = f"{val:.1f}% (-${ero:,.0f})" if ero > 0 else f"{val:.1f}% (Baseline)"
        ax1.text(
            x_pos,
            bar.get_y() + bar.get_height() / 2,
            lbl,
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color=CRIMSON if val < 0 else NAVY,
        )

    colors_c = [CRIMSON if v < 20.0 else (SLATE if v < 38.0 else NAVY) for v in channel_df["contribution_margin_pct"]]
    bars2 = ax2.barh(channel_df["channel_name"], channel_df["contribution_margin_pct"], color=colors_c, height=0.52)
    style_axis(ax2)
    ax2.set_title("Channel Contribution Margin % & Net Sales Share", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax2.set_xlabel("Contribution Margin (% of Net Sales)", fontsize=9.5, color=SLATE)
    ax2.set_xlim(0, channel_df["contribution_margin_pct"].max() + 28)
    for bar, val, share, ret in zip(
        bars2,
        channel_df["contribution_margin_pct"],
        channel_df["net_sales_share_pct"],
        channel_df["return_rate_pct"],
    ):
        ax2.text(
            val + 0.9,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}% | {share:.1f}% sales | {ret:.1f}% ret",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color=NAVY,
        )

    plt.tight_layout(pad=2.0)
    fig.savefig(PLOTS_DIR / "01_promo_erosion_and_channel_margins.png", dpi=200, facecolor=BG)
    plt.close(fig)

    # Figure 2: Store Operating Profit (After Rent) & Monthly Net Sales vs CM% Trend
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.5), dpi=200)
    fig.patch.set_facecolor(BG)

    colors_s = [CRIMSON if v < 0 else (SLATE if q >= 3 else NAVY) for v, q in zip(store_df["store_operating_profit_usd"], store_df["profit_quartile"])]
    bars_s = ax1.barh(store_df["store_name"], store_df["store_operating_profit_usd"] / 1000.0, color=colors_s, height=0.6)
    style_axis(ax1)
    ax1.axvline(0, color="#64748B", linewidth=1.0, linestyle="--")
    ax1.set_title("Store Operating Profit After 6M Allocated Rent ($K)", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax1.set_xlabel("Operating Profit ($ Thousands USD)", fontsize=9.5, color=SLATE)
    s_min = (store_df["store_operating_profit_usd"] / 1000.0).min()
    s_max = (store_df["store_operating_profit_usd"] / 1000.0).max()
    ax1.set_xlim(min(-18, s_min - 12), s_max + 15)
    for bar, val, q in zip(bars_s, store_df["store_operating_profit_usd"] / 1000.0, store_df["profit_quartile"]):
        offset = 0.8 if val >= 0 else -0.8
        ha = "left" if val >= 0 else "right"
        sign_lbl = f"${val:,.1f}K (Q{int(q)})" if val >= 0 else f"-${abs(val):,.1f}K (Q{int(q)})"
        ax1.text(
            val + offset,
            bar.get_y() + bar.get_height() / 2,
            sign_lbl,
            va="center",
            ha=ha,
            fontsize=8.3,
            fontweight="bold",
            color=CRIMSON if val < 0 else NAVY,
        )

    x = np.arange(len(monthly_df))
    net_k = monthly_df["net_sales_usd"] / 1000.0
    cm_k = monthly_df["contribution_margin_usd"] / 1000.0
    w = 0.36
    b_net = ax2.bar(x - w / 2, net_k, width=w, color=NAVY, label="Net Sales ($K)")
    b_cm = ax2.bar(x + w / 2, cm_k, width=w, color=SLATE, label="Contribution Margin ($K)")
    style_axis(ax2)
    ax2.set_xticks(x)
    ax2.set_xticklabels(monthly_df["year_month"], fontsize=8.8)
    ax2.set_title("Monthly Net Sales, Contribution Margin & Discount Depth", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax2.set_ylabel("USD ($ Thousands)", fontsize=9.5, color=SLATE)
    ax2.set_ylim(0, 96)

    ax2_t = ax2.twinx()
    ax2_t.spines["top"].set_visible(False)
    ax2_t.spines["left"].set_visible(False)
    ax2_t.spines["right"].set_color("#CBD5E1")
    ax2_t.plot(x + w / 2, monthly_df["discount_depth_pct"], color=CRIMSON, marker="o", linewidth=2.0, label="Discount Depth %")
    ax2_t.set_ylabel("Realized Discount Depth (%)", fontsize=9.0, color=CRIMSON)
    ax2_t.tick_params(axis="y", colors=CRIMSON, labelsize=8.5)
    ax2_t.set_ylim(0, 20.5)

    for bar, val in zip(b_net, net_k):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 1.3, f"${val:.1f}K", ha="center", va="bottom", fontsize=7.8, color=NAVY, fontweight="bold")
    for xi, d_val in zip(x + w / 2, monthly_df["discount_depth_pct"]):
        ax2_t.text(xi, d_val + 0.55, f"{d_val:.1f}%", ha="center", va="bottom", fontsize=7.8, color=CRIMSON, fontweight="bold")

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_t.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, frameon=False, fontsize=8.2, loc="upper left")

    plt.tight_layout(pad=2.0)
    fig.savefig(PLOTS_DIR / "02_store_profit_quartiles_and_monthly_trend.png", dpi=200, facecolor=BG)
    plt.close(fig)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dim_date, dim_store, dim_product, dim_channel, dim_promotion = build_dimensions()
    fact_sales = build_fact_sales(dim_date, dim_store, dim_product, dim_channel, dim_promotion, n_rows=1080)

    tables = {
        "dim_date": dim_date,
        "dim_store": dim_store,
        "dim_product": dim_product,
        "dim_channel": dim_channel,
        "dim_promotion": dim_promotion,
        "fact_retail_sales": fact_sales,
    }
    for name, df in tables.items():
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)

    summary = run_sql_reconciliation(tables)
    generate_plots(summary)
    print(json.dumps(summary["executive_summary"], indent=2))
    print(f"Total Promo Unit Margin Erosion ($): {summary['total_promo_unit_erosion_usd']}")
    print(f"Total Store Operating Profit ($): {summary['total_store_operating_profit_usd']}")


if __name__ == "__main__":
    main()
