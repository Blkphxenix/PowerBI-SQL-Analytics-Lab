"""Deterministic Star Schema generator, SQL/DAX reconciler, and 200-DPI dashboard plotter.

Project 02: Commercial Banking Loan Portfolio, Vintage Roll-Rates & ECL Provisioning
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
import sqlite3

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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

COST_OF_FUNDS_ANNUAL = 0.0485
BUCKET_ORDER = {"Current": 1, "30 DPD": 2, "60 DPD": 3, "90+ Default": 4}


def build_dimensions() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create the four conformed dimensions for the commercial banking Star Schema."""
    start = dt.date(2025, 10, 1)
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
            "is_month_end": [1 if d.is_month_end else 0 for d in dates],
        }
    )

    dim_branch = pd.DataFrame(
        [
            (1, "BRN-01", "SDQ Corporate Tower Hub", "Metro", "Corporate_Hub", 14, 11500.00),
            (2, "BRN-02", "Piantini Commercial Center", "Metro", "Commercial_Center", 11, 9200.00),
            (3, "BRN-03", "Naco Mid-Market Desk", "Metro", "Commercial_Center", 9, 8400.00),
            (4, "BRN-04", "Santiago Cibao Hub", "North", "Corporate_Hub", 12, 9800.00),
            (5, "BRN-05", "La Vega Agro-Credit Desk", "North", "Regional_Desk", 6, 4800.00),
            (6, "BRN-06", "Punta Cana Hospitality Center", "East", "Commercial_Center", 8, 7400.00),
            (7, "BRN-07", "San Pedro Trade Desk", "East", "Regional_Desk", 6, 5200.00),
            (8, "BRN-08", "Puerto Plata Port Desk", "North", "Regional_Desk", 5, 4900.00),
        ],
        columns=[
            "branch_key",
            "branch_code",
            "branch_name",
            "region",
            "branch_tier",
            "rm_headcount",
            "monthly_operating_cost_usd",
        ],
    )

    dim_borrower_segment = pd.DataFrame(
        [
            (1, "SEG-CORP", "Mid-Market Corporate", "Manufacturing and Logistics", "Prime", 0.0110),
            (2, "SEG-AGRI", "Agribusiness and Export", "Agro-Processing", "Near_Prime", 0.0185),
            (3, "SEG-CRE", "Commercial Real Estate", "Hospitality and Retail CRE", "Standard", 0.0260),
            (4, "SEG-SME", "SME Working Capital", "Wholesale and Services", "Watchlist", 0.0460),
            (5, "SEG-TRD", "Trade and Fleet Operators", "Transport and Distribution", "Subprime", 0.0720),
        ],
        columns=[
            "segment_key",
            "segment_code",
            "segment_name",
            "industry_focus",
            "risk_tier",
            "base_pd_12m",
        ],
    )

    dim_loan_product = pd.DataFrame(
        [
            (1, "PRD-CREM", "Commercial Mortgage Term", "Term_Loan", "Secured", 0.2500, 0.0875, 0.0100),
            (2, "PRD-EQPF", "Equipment and Fleet Finance", "Asset_Backed", "Secured", 0.3200, 0.1025, 0.0125),
            (3, "PRD-WCRL", "Working Capital Term Loan", "Term_Loan", "Partially_Secured", 0.4500, 0.1180, 0.0150),
            (4, "PRD-REVL", "Revolving Credit Line", "Revolving", "Partially_Secured", 0.5000, 0.1290, 0.0100),
            (5, "PRD-UNSC", "Unsecured Bridge Facility", "Bridge", "Unsecured", 0.6500, 0.1520, 0.0200),
        ],
        columns=[
            "product_key",
            "product_code",
            "product_name",
            "facility_type",
            "collateral_status",
            "lgd_rate",
            "base_interest_rate",
            "origination_fee_rate",
        ],
    )

    return dim_date, dim_branch, dim_borrower_segment, dim_loan_product


def _compute_snapshot_pd(base_pd: float, dpd_bucket: str, vintage: str, product_key: int) -> float:
    """Compute IFRS 9 stage-sensitive 12M/lifetime PD for ECL calculation."""
    vintage_mult = 1.25 if vintage in ("2026-Q1", "2026-Q2") else 1.00
    prod_mult = 1.15 if product_key in (4, 5) else 1.00
    if dpd_bucket == "Current":
        return round(min(0.12, base_pd * vintage_mult * prod_mult), 4)
    if dpd_bucket == "30 DPD":
        return round(min(0.45, max(0.18, base_pd * 5.8 * vintage_mult)), 4)
    if dpd_bucket == "60 DPD":
        return round(min(0.78, max(0.46, base_pd * 11.5 * vintage_mult)), 4)
    return 1.0000


def build_fact_loan_snapshots(
    dim_date: pd.DataFrame,
    dim_branch: pd.DataFrame,
    dim_borrower_segment: pd.DataFrame,
    dim_loan_product: pd.DataFrame,
) -> pd.DataFrame:
    """Generate 180 commercial loans across 4 quarterly vintages (1,224 monthly snapshots)."""
    rng = np.random.default_rng(20261228)

    month_ends = dim_date[dim_date["is_month_end"] == 1].sort_values("year_month_int").reset_index(drop=True)
    month_list = month_ends["year_month"].tolist()
    month_date_keys = dict(zip(month_ends["year_month"], month_ends["date_key"]))
    month_vintages = dict(zip(month_ends["year_month"], month_ends["calendar_quarter"]))

    seg_map = dim_borrower_segment.set_index("segment_key").to_dict("index")
    prod_map = dim_loan_product.set_index("product_key").to_dict("index")

    # 180 loans staggered across 12 origination months -> 1,224 monthly snapshots
    origination_counts = {
        "2025-10": 16,
        "2025-11": 16,
        "2025-12": 16,
        "2026-01": 16,
        "2026-02": 16,
        "2026-03": 16,
        "2026-04": 16,
        "2026-05": 16,
        "2026-06": 16,
        "2026-07": 12,
        "2026-08": 12,
        "2026-09": 12,
    }

    branch_weights = np.array([0.20, 0.16, 0.12, 0.16, 0.09, 0.11, 0.08, 0.08])

    rows: list[dict[str, object]] = []
    loan_seq = 1
    snapshot_seq = 1

    for orig_idx, orig_month in enumerate(month_list):
        n_loans = origination_counts[orig_month]
        orig_vintage = month_vintages[orig_month]

        for j in range(n_loans):
            loan_id = f"LN-{orig_month[:4]}-{loan_seq:04d}"
            loan_seq += 1

            # Ensure every branch has initial originations in 2025-10 so ActiveMonths = 12
            if orig_idx == 0 and j < len(dim_branch):
                branch_key = j + 1
            else:
                branch_key = int(rng.choice(dim_branch["branch_key"], p=branch_weights))

            # Assign borrower segment with realistic branch risk concentration
            if branch_key in (7, 8):
                seg_probs = [0.06, 0.10, 0.14, 0.34, 0.36]
            elif branch_key in (1, 4):
                seg_probs = [0.38, 0.22, 0.22, 0.12, 0.06]
            elif branch_key == 5:
                seg_probs = [0.12, 0.46, 0.12, 0.20, 0.10]
            elif branch_key == 6:
                seg_probs = [0.16, 0.08, 0.46, 0.20, 0.10]
            else:
                seg_probs = [0.24, 0.18, 0.24, 0.22, 0.12]
            segment_key = int(rng.choice(dim_borrower_segment["segment_key"], p=seg_probs))

            # Assign loan product conditional on segment & vintage
            if segment_key == 1:
                prod_probs = [0.35, 0.25, 0.25, 0.15, 0.00]
            elif segment_key == 2:
                prod_probs = [0.25, 0.38, 0.25, 0.10, 0.02]
            elif segment_key == 3:
                prod_probs = [0.65, 0.05, 0.15, 0.10, 0.05]
            elif segment_key == 4:
                prod_probs = [0.08, 0.22, 0.32, 0.24, 0.14] if orig_vintage not in ("2026-Q1", "2026-Q2") else [0.05, 0.16, 0.28, 0.27, 0.24]
            else:
                prod_probs = [0.02, 0.30, 0.22, 0.22, 0.24] if orig_vintage not in ("2026-Q1", "2026-Q2") else [0.02, 0.20, 0.22, 0.24, 0.32]
            product_key = int(rng.choice(dim_loan_product["product_key"], p=prod_probs))

            seg = seg_map[segment_key]
            prod = prod_map[product_key]

            # Principal sizing by segment & product
            base_ticket = {1: 420000.0, 2: 280000.0, 3: 360000.0, 4: 165000.0, 5: 135000.0}[segment_key]
            principal_orig = round(float(base_ticket * rng.uniform(0.70, 1.45)) / 1000.0, 0) * 1000.0
            interest_rate = round(float(prod["base_interest_rate"]) + (segment_key - 1) * 0.0045 + float(rng.uniform(-0.003, 0.004)), 4)
            lgd_rate = float(prod["lgd_rate"])

            # Risk factor for delinquency transitions (underwriting loosening in 2026-Q1/Q2)
            base_pd = float(seg["base_pd_12m"])
            vintage_shock = 1.75 if orig_vintage == "2026-Q1" else (1.55 if orig_vintage == "2026-Q2" else (0.90 if orig_vintage == "2026-Q3" else 0.70))
            branch_risk_mult = 1.45 if branch_key in (7, 8) else (0.75 if branch_key in (1, 4) else 1.00)
            prod_risk_mult = 1.30 if product_key in (4, 5) else 0.88
            risk_score = base_pd * vintage_shock * branch_risk_mult * prod_risk_mult

            ead = principal_orig
            dpd_bucket = "Current"
            dpd_days = 0

            for snap_idx in range(orig_idx, len(month_list)):
                snap_month = month_list[snap_idx]
                date_key = int(month_date_keys[snap_month])
                mob = snap_idx - orig_idx

                if mob > 0:
                    # Markov delinquency state transitions
                    if dpd_bucket == "Current":
                        p_roll_30 = min(0.14, max(0.015, 0.014 + risk_score * 0.82))
                        if rng.random() < p_roll_30:
                            dpd_bucket = "30 DPD"
                            dpd_days = int(rng.integers(31, 56))
                        else:
                            dpd_bucket = "Current"
                            dpd_days = 0 if rng.random() < 0.91 else int(rng.integers(4, 24))
                    elif dpd_bucket == "30 DPD":
                        p_cure = max(0.18, 0.42 - risk_score * 1.4)
                        p_roll_60 = min(0.58, 0.30 + risk_score * 1.6)
                        u = rng.random()
                        if u < p_cure:
                            dpd_bucket = "Current"
                            dpd_days = 0
                        elif u < p_cure + p_roll_60:
                            dpd_bucket = "60 DPD"
                            dpd_days = int(rng.integers(61, 88))
                        else:
                            dpd_bucket = "30 DPD"
                            dpd_days = int(rng.integers(34, 59))
                    elif dpd_bucket == "60 DPD":
                        p_cure = max(0.06, 0.16 - risk_score * 0.5)
                        p_stay = 0.18
                        p_roll_90 = 1.0 - p_cure - p_stay
                        u = rng.random()
                        if u < p_roll_90:
                            dpd_bucket = "90+ Default"
                            dpd_days = int(rng.integers(91, 125))
                        elif u < p_roll_90 + p_stay:
                            dpd_bucket = "60 DPD"
                            dpd_days = int(rng.integers(62, 89))
                        else:
                            dpd_bucket = "30 DPD"
                            dpd_days = int(rng.integers(32, 55))
                    else:  # 90+ Default (absorbing state with 4% restructuring cure)
                        if rng.random() < 0.04:
                            dpd_bucket = "60 DPD"
                            dpd_days = 72
                        else:
                            dpd_bucket = "90+ Default"
                            dpd_days = min(360, dpd_days + 30)

                    # EAD amortization (frozen when delinquent >= 30 DPD)
                    if dpd_bucket == "Current":
                        if prod["facility_type"] == "Revolving":
                            ead = round(min(principal_orig * 1.05, max(principal_orig * 0.45, ead * float(rng.uniform(0.95, 1.03)))), 2)
                        else:
                            amort = float(rng.uniform(0.011, 0.022))
                            ead = round(max(principal_orig * 0.35, ead * (1.0 - amort)), 2)

                if dpd_bucket == "Current":
                    ifrs9_stage = 1
                elif dpd_bucket in ("30 DPD", "60 DPD"):
                    ifrs9_stage = 2
                else:
                    ifrs9_stage = 3

                pd_12m = _compute_snapshot_pd(base_pd, dpd_bucket, orig_vintage, product_key)
                ecl_provision = round(ead * pd_12m * lgd_rate, 2)

                # Non-accrual interest on Stage 3 (90+ Default)
                monthly_interest = 0.00 if ifrs9_stage == 3 else round(ead * interest_rate / 12.0, 2)
                monthly_funding = round(ead * COST_OF_FUNDS_ANNUAL / 12.0, 2)
                monthly_ecl_charge = round(ecl_provision / 12.0, 2)
                risk_adj_net_income = round(monthly_interest - monthly_funding - monthly_ecl_charge, 2)

                rows.append(
                    {
                        "snapshot_id": snapshot_seq,
                        "loan_id": loan_id,
                        "date_key": date_key,
                        "branch_key": branch_key,
                        "segment_key": segment_key,
                        "product_key": product_key,
                        "origination_vintage": orig_vintage,
                        "origination_month": orig_month,
                        "loan_age_months": mob,
                        "principal_original_usd": principal_orig,
                        "ead_usd": ead,
                        "dpd_days": dpd_days,
                        "dpd_bucket": dpd_bucket,
                        "dpd_bucket_order": BUCKET_ORDER[dpd_bucket],
                        "ifrs9_stage": ifrs9_stage,
                        "pd_12m": pd_12m,
                        "lgd_rate": lgd_rate,
                        "ecl_provision_usd": ecl_provision,
                        "interest_rate_annual": interest_rate,
                        "monthly_interest_income_usd": monthly_interest,
                        "monthly_funding_cost_usd": monthly_funding,
                        "monthly_ecl_charge_usd": monthly_ecl_charge,
                        "risk_adjusted_net_income_usd": risk_adj_net_income,
                    }
                )
                snapshot_seq += 1

    return pd.DataFrame(rows)


def verify_dax_equivalents(tables: dict[str, pd.DataFrame], exec_sql: dict[str, object], trans_df: pd.DataFrame) -> dict[str, float]:
    """Independently compute DAX-semantic KPIs in pandas and assert exact reconciliation with SQL."""
    fact = tables["fact_loan_monthly_snapshots"].copy()
    dim_date = tables["dim_date"]
    fact = fact.merge(dim_date[["date_key", "year_month_int"]], on="date_key", how="left")

    max_date_key = int(fact["date_key"].max())
    latest = fact[fact["date_key"] == max_date_key]

    dax_ead = round(float(latest["ead_usd"].sum()), 2)
    dax_par30 = round(100.0 * float(latest.loc[latest["dpd_days"] >= 30, "ead_usd"].sum()) / dax_ead, 2)
    dax_par90 = round(100.0 * float(latest.loc[latest["dpd_days"] >= 90, "ead_usd"].sum()) / dax_ead, 2)
    dax_ecl = round(float((latest["ead_usd"] * latest["pd_12m"] * latest["lgd_rate"]).round(2).sum()), 2)
    dax_risk_adj_yield = round(
        1200.0 * float(fact["risk_adjusted_net_income_usd"].sum()) / float(fact["ead_usd"].sum()),
        2,
    )

    # Replicate DAX Roll-Rate 30-to-60 % & 60-to-90+ %
    fact_sorted = fact.sort_values(["loan_id", "year_month_int"]).copy()
    fact_sorted["prev_bucket"] = fact_sorted.groupby("loan_id")["dpd_bucket"].shift(1)
    obs30 = fact_sorted[fact_sorted["prev_bucket"] == "30 DPD"]
    obs60 = fact_sorted[fact_sorted["prev_bucket"] == "60 DPD"]
    dax_roll_30_60 = round(100.0 * float((obs30["dpd_bucket"] == "60 DPD").sum()) / len(obs30), 2)
    dax_roll_60_90 = round(100.0 * float((obs60["dpd_bucket"] == "90+ Default").sum()) / len(obs60), 2)
    dax_cure_30_curr = round(100.0 * float((obs30["dpd_bucket"] == "Current").sum()) / len(obs30), 2)

    sql_roll_30_60 = float(
        trans_df.loc[
            (trans_df["prior_dpd_bucket"] == "30 DPD") & (trans_df["current_dpd_bucket"] == "60 DPD"),
            "transition_rate_count_pct",
        ].iloc[0]
    )
    sql_roll_60_90 = float(
        trans_df.loc[
            (trans_df["prior_dpd_bucket"] == "60 DPD") & (trans_df["current_dpd_bucket"] == "90+ Default"),
            "transition_rate_count_pct",
        ].iloc[0]
    )

    assert abs(dax_ead - float(exec_sql["latest_total_ead_usd"])) < 0.01
    assert abs(dax_par30 - float(exec_sql["latest_par_30_pct"])) < 0.01
    assert abs(dax_par90 - float(exec_sql["latest_par_90_pct"])) < 0.01
    assert abs(dax_ecl - float(exec_sql["latest_total_ecl_usd"])) < 0.02
    assert abs(dax_risk_adj_yield - float(exec_sql["annualized_risk_adjusted_yield_pct"])) < 0.01
    assert abs(dax_roll_30_60 - sql_roll_30_60) < 0.01
    assert abs(dax_roll_60_90 - sql_roll_60_90) < 0.01

    return {
        "dax_latest_ead_usd": dax_ead,
        "dax_par_30_pct": dax_par30,
        "dax_par_90_pct": dax_par90,
        "dax_ecl_usd": dax_ecl,
        "dax_risk_adjusted_yield_pct": dax_risk_adj_yield,
        "roll_rate_30_to_60_pct": dax_roll_30_60,
        "roll_rate_60_to_90_pct": dax_roll_60_90,
        "cure_rate_30_to_current_pct": dax_cure_30_curr,
    }


def run_sql_reconciliation(tables: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Load Star Schema into SQLite, assert zero orphan keys, and execute analytical SQL queries."""
    conn = sqlite3.connect(":memory:")
    for name, df in tables.items():
        df.to_sql(name, conn, index=False, if_exists="replace")

    orphan_checks = {
        "date_orphans": "SELECT COUNT(*) FROM fact_loan_monthly_snapshots f LEFT JOIN dim_date d ON f.date_key = d.date_key WHERE d.date_key IS NULL",
        "branch_orphans": "SELECT COUNT(*) FROM fact_loan_monthly_snapshots f LEFT JOIN dim_branch b ON f.branch_key = b.branch_key WHERE b.branch_key IS NULL",
        "segment_orphans": "SELECT COUNT(*) FROM fact_loan_monthly_snapshots f LEFT JOIN dim_borrower_segment s ON f.segment_key = s.segment_key WHERE s.segment_key IS NULL",
        "product_orphans": "SELECT COUNT(*) FROM fact_loan_monthly_snapshots f LEFT JOIN dim_loan_product p ON f.product_key = p.product_key WHERE p.product_key IS NULL",
    }
    for check_name, sql in orphan_checks.items():
        cnt = int(conn.execute(sql).fetchone()[0])
        if cnt != 0:
            raise ValueError(f"Referential integrity violation: {check_name}={cnt}")

    sql_text = (BASE_DIR / "sql" / "02_analytical_sql_kpis.sql").read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]

    exec_summary = pd.read_sql_query(statements[0], conn).to_dict(orient="records")[0]
    trans_df = pd.read_sql_query(statements[1], conn)
    vintage_df = pd.read_sql_query(statements[2], conn)
    segment_df = pd.read_sql_query(statements[3], conn)
    branch_df = pd.read_sql_query(statements[4], conn)
    monthly_df = pd.read_sql_query(statements[5], conn)

    dax_reconciled = verify_dax_equivalents(tables, exec_summary, trans_df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([exec_summary]).to_csv(OUTPUT_DIR / "portfolio_executive_summary.csv", index=False)
    trans_df.to_csv(OUTPUT_DIR / "delinquency_transition_matrix.csv", index=False)
    vintage_df.to_csv(OUTPUT_DIR / "vintage_default_curves.csv", index=False)
    segment_df.to_csv(OUTPUT_DIR / "segment_credit_quality.csv", index=False)
    branch_df.to_csv(OUTPUT_DIR / "branch_risk_adjusted_quartiles.csv", index=False)
    monthly_df.to_csv(OUTPUT_DIR / "monthly_portfolio_trend.csv", index=False)

    summary = {
        "referential_integrity_orphans": 0,
        "executive_summary": exec_summary,
        "dax_reconciliation": dax_reconciled,
        "total_branch_risk_adj_profit_usd": round(float(branch_df["branch_risk_adj_profit_usd"].sum()), 2),
        "total_allocated_branch_ops_cost_usd": round(float(branch_df["allocated_ops_cost_usd"].sum()), 2),
        "transition_matrix": trans_df.to_dict(orient="records"),
        "vintage_curves": vintage_df.to_dict(orient="records"),
        "segment_breakdown": segment_df.to_dict(orient="records"),
        "branch_breakdown": branch_df.to_dict(orient="records"),
        "monthly_trend": monthly_df.to_dict(orient="records"),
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

    trans_df = pd.DataFrame(summary["transition_matrix"])
    vintage_df = pd.DataFrame(summary["vintage_curves"])
    segment_df = pd.DataFrame(summary["segment_breakdown"]).sort_values("risk_adjusted_yield_pct", ascending=True)
    branch_df = pd.DataFrame(summary["branch_breakdown"]).sort_values("branch_risk_adj_profit_usd", ascending=True)

    buckets = ["Current", "30 DPD", "60 DPD", "90+ Default"]
    rate_mat = np.zeros((4, 4))
    cnt_mat = np.zeros((4, 4), dtype=int)
    for _, row in trans_df.iterrows():
        i = int(row["prior_bucket_order"]) - 1
        j = int(row["current_bucket_order"]) - 1
        rate_mat[i, j] = float(row["transition_rate_count_pct"])
        cnt_mat[i, j] = int(row["transition_count"])

    # Figure 1: Delinquency Roll-Rate Transition Matrix & Vintage PAR 30+ Curves
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), dpi=200)
    fig.patch.set_facecolor(BG)

    cmap = LinearSegmentedColormap.from_list("sober_navy", ["#F8FAFC", "#CBD5E1", "#334155", "#0F172A"])
    ax1.imshow(rate_mat, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    ax1.set_xticks(np.arange(4))
    ax1.set_yticks(np.arange(4))
    ax1.set_xticklabels(buckets, fontsize=9.0, fontweight="bold", color=NAVY)
    ax1.set_yticklabels(buckets, fontsize=9.0, fontweight="bold", color=NAVY)
    ax1.set_xlabel("Month t Bucket", fontsize=9.5, color=SLATE, labelpad=8)
    ax1.set_ylabel("Month t-1 Bucket (LAG)", fontsize=9.5, color=SLATE, labelpad=8)
    ax1.set_title("Delinquency Roll-Rate Matrix (% of Prior Bucket)", fontsize=11, fontweight="bold", color=NAVY, pad=12)

    for spine in ax1.spines.values():
        spine.set_color("#CBD5E1")

    for i in range(4):
        for j in range(4):
            val = rate_mat[i, j]
            cnt = cnt_mat[i, j]
            is_deterioration = j > i and val > 0
            if val >= 55:
                txt_color = "#FFFFFF"
            elif is_deterioration and val >= 30:
                txt_color = CRIMSON
            else:
                txt_color = NAVY
            lbl = f"{val:.1f}%\n(n={cnt})" if cnt > 0 else "0.0%"
            ax1.text(j, i, lbl, ha="center", va="center", fontsize=8.7, fontweight="bold", color=txt_color)

    # Panel 2: Vintage PAR 30+ Curves by Months on Book (MOB)
    vintage_styles = {
        "2025-Q4": (SLATE, "-", "o", 1.9),
        "2026-Q1": (CRIMSON, "-", "s", 2.3),
        "2026-Q2": (NAVY, "--", "^", 2.0),
        "2026-Q3": (MUTED, ":", "d", 1.8),
    }
    style_axis(ax2)
    max_par = 0.0
    for vintage, (col, ls, mk, lw) in vintage_styles.items():
        sub = vintage_df[vintage_df["origination_vintage"] == vintage].sort_values("loan_age_months")
        if sub.empty:
            continue
        last_row = sub.iloc[-1]
        max_par = max(max_par, float(sub["par_30_pct"].max()))
        lbl_legend = f"{vintage} (MOB {int(last_row['loan_age_months'])}: {last_row['par_30_pct']:.1f}%)"
        ax2.plot(sub["loan_age_months"], sub["par_30_pct"], color=col, linestyle=ls, marker=mk, linewidth=lw, markersize=5, label=lbl_legend)

    ax2.set_title("Origination Vintage PAR 30+ Curves by Months on Book", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax2.set_xlabel("Months on Book (MOB)", fontsize=9.5, color=SLATE)
    ax2.set_ylabel("PAR 30+ (% of Vintage EAD)", fontsize=9.5, color=SLATE)
    ax2.set_xlim(-0.3, 11.6)
    ax2.set_ylim(-0.8, max(20.0, max_par + 5.5))
    ax2.legend(frameon=False, fontsize=8.4, loc="upper left")

    plt.tight_layout(pad=2.0)
    fig.savefig(PLOTS_DIR / "01_delinquency_roll_rates_and_vintage_par.png", dpi=200, facecolor=BG)
    plt.close(fig)

    # Figure 2: Segment Risk-Adjusted Yield vs Gross Yield & Branch Risk-Adjusted Profit Quartiles
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.5), dpi=200)
    fig.patch.set_facecolor(BG)

    y_pos = np.arange(len(segment_df))
    h = 0.36
    ax1.barh(y_pos + h / 2, segment_df["gross_yield_pct"], height=h, color=MUTED, label="Gross Yield %")
    ray_colors = [CRIMSON if v < 0 else (SLATE if v < 4.0 else NAVY) for v in segment_df["risk_adjusted_yield_pct"]]
    ax1.barh(y_pos - h / 2, segment_df["risk_adjusted_yield_pct"], height=h, color=ray_colors, label="Risk-Adjusted Yield %")
    style_axis(ax1)
    ax1.axvline(0, color="#64748B", linewidth=1.0, linestyle="--")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(segment_df["segment_name"], fontsize=8.8)
    ax1.set_title("Borrower Segment Gross vs. Risk-Adjusted Yield (%)", fontsize=11, fontweight="bold", color=NAVY, pad=24)
    ax1.set_xlabel("Annualized Yield (% of Exposure)", fontsize=9.5, color=SLATE)
    min_y = float(segment_df["risk_adjusted_yield_pct"].min())
    max_y = float(segment_df["gross_yield_pct"].max())
    left_lim = min(-1.0, min_y - 9.0) if min_y < 0 else -0.5
    ax1.set_xlim(left_lim, max_y + 5.5)

    for yi, g_val, r_val, ecl in zip(
        y_pos,
        segment_df["gross_yield_pct"],
        segment_df["risk_adjusted_yield_pct"],
        segment_df["latest_ecl_usd"] / 1000.0,
    ):
        ax1.text(g_val + 0.3, yi + h / 2, f"{g_val:.2f}%", va="center", ha="left", fontsize=8.0, color=SLATE, fontweight="bold")
        r_offset = 0.3 if r_val >= 0 else -0.3
        r_ha = "left" if r_val >= 0 else "right"
        ax1.text(
            r_val + r_offset,
            yi - h / 2,
            f"{r_val:.2f}% (ECL ${ecl:,.0f}K)",
            va="center",
            ha=r_ha,
            fontsize=8.0,
            fontweight="bold",
            color=CRIMSON if r_val < 0 else NAVY,
        )
    ax1.legend(frameon=False, fontsize=8.4, loc="lower center", bbox_to_anchor=(0.5, 0.99), ncol=2)

    # Panel 2: Branch Risk-Adjusted Net Profit After 12M Ops Cost
    colors_b = [CRIMSON if v < 0 else (SLATE if q >= 3 else NAVY) for v, q in zip(branch_df["branch_risk_adj_profit_usd"], branch_df["profit_quartile"])]
    bars_b = ax2.barh(branch_df["branch_name"], branch_df["branch_risk_adj_profit_usd"] / 1000.0, color=colors_b, height=0.58)
    style_axis(ax2)
    ax2.axvline(0, color="#64748B", linewidth=1.0, linestyle="--")
    ax2.set_title("Branch Risk-Adjusted Net Profit After 12M Ops Cost ($K)", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax2.set_xlabel("Risk-Adjusted Net Profit ($ Thousands USD)", fontsize=9.5, color=SLATE)
    b_min = float((branch_df["branch_risk_adj_profit_usd"] / 1000.0).min())
    b_max = float((branch_df["branch_risk_adj_profit_usd"] / 1000.0).max())
    ax2.set_xlim(min(-140, b_min - 115), max(140, b_max + 95))

    for bar, val, q in zip(bars_b, branch_df["branch_risk_adj_profit_usd"] / 1000.0, branch_df["profit_quartile"]):
        offset = 8.0 if val >= 0 else -8.0
        ha = "left" if val >= 0 else "right"
        lbl = f"${val:,.1f}K (Q{int(q)})" if val >= 0 else f"-${abs(val):,.1f}K (Q{int(q)})"
        ax2.text(
            val + offset,
            bar.get_y() + bar.get_height() / 2,
            lbl,
            va="center",
            ha=ha,
            fontsize=8.2,
            fontweight="bold",
            color=CRIMSON if val < 0 else NAVY,
        )

    plt.tight_layout(pad=2.0)
    fig.savefig(PLOTS_DIR / "02_ecl_provisioning_and_branch_yield.png", dpi=200, facecolor=BG)
    plt.close(fig)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dim_date, dim_branch, dim_borrower_segment, dim_loan_product = build_dimensions()
    fact_snapshots = build_fact_loan_snapshots(dim_date, dim_branch, dim_borrower_segment, dim_loan_product)

    tables = {
        "dim_date": dim_date,
        "dim_branch": dim_branch,
        "dim_borrower_segment": dim_borrower_segment,
        "dim_loan_product": dim_loan_product,
        "fact_loan_monthly_snapshots": fact_snapshots,
    }
    for name, df in tables.items():
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)

    summary = run_sql_reconciliation(tables)
    generate_plots(summary)
    print(json.dumps(summary["executive_summary"], indent=2))
    print(json.dumps(summary["dax_reconciliation"], indent=2))
    print(f"Total Branch Risk-Adjusted Profit ($): {summary['total_branch_risk_adj_profit_usd']}")


if __name__ == "__main__":
    main()
