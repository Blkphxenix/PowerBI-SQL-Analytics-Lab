"""Deterministic Star Schema generator, SQL/DAX reconciler, and 200-DPI dashboard plotter.

Project 03: Hospital Inpatient Capacity, Length-of-Stay & Payer Reimbursement
"""

from __future__ import annotations

import calendar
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


def build_dimensions() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create the four conformed dimensions for the hospital inpatient Star Schema."""
    start = dt.date(2025, 10, 1)
    end = dt.date(2026, 9, 30)
    dates = pd.date_range(start, end, freq="D")

    dim_date = pd.DataFrame(
        {
            "date_key": [int(d.strftime("%Y%m%d")) for d in dates],
            "full_date": [d.strftime("%Y-%m-%d") for d in dates],
            "day_seq": [int((d.date() - start).days + 1) for d in dates],
            "calendar_year": [d.year for d in dates],
            "calendar_quarter": [f"{d.year}-Q{(d.month - 1) // 3 + 1}" for d in dates],
            "calendar_month": [d.month for d in dates],
            "month_name": [d.strftime("%B") for d in dates],
            "year_month": [d.strftime("%Y-%m") for d in dates],
            "year_month_int": [d.year * 100 + d.month for d in dates],
            "days_in_month": [calendar.monthrange(d.year, d.month)[1] for d in dates],
            "is_weekend": [1 if d.weekday() >= 5 else 0 for d in dates],
        }
    )

    dim_department = pd.DataFrame(
        [
            (1, "DEPT-MED", "General Internal Medicine", "Medical", 6, 7, 0.25, 420.00),
            (2, "DEPT-CARD", "Cardiology & CCU", "Cardiac", 4, 5, 0.38, 680.00),
            (3, "DEPT-SURG", "General & GI Surgery", "Surgical", 4, 4, 0.30, 590.00),
            (4, "DEPT-ORTH", "Orthopedics & Trauma", "Surgical", 3, 4, 0.28, 540.00),
            (5, "DEPT-PULM", "Pulmonology & Respiratory", "Medical", 4, 4, 0.33, 610.00),
            (6, "DEPT-NEUR", "Neurology & Stroke Unit", "Neurosciences", 2, 2, 0.35, 650.00),
        ],
        columns=[
            "department_key",
            "department_code",
            "department_name",
            "service_line",
            "staffed_beds",
            "licensed_beds",
            "nurse_to_bed_ratio",
            "daily_bed_overhead_usd",
        ],
    )

    dim_drg_procedure = pd.DataFrame(
        [
            (1, "DRG-291", "Heart Failure & Shock w/ MCC", "Cardiac", "High_MCC", 4.60, 1.4800, 1420.00),
            (2, "DRG-247", "Percutaneous CV Proc w/ Drug-Eluting Stent", "Cardiac", "Moderate_CC", 2.50, 2.1500, 2350.00),
            (3, "DRG-193", "Simple Pneumonia & Pleurisy w/ MCC", "Respiratory", "High_MCC", 4.30, 1.3200, 1180.00),
            (4, "DRG-189", "Pulmonary Edema & Respiratory Failure", "Respiratory", "High_MCC", 4.80, 1.4100, 1390.00),
            (5, "DRG-470", "Major Hip & Knee Joint Replacement", "Orthopedics", "Routine", 2.20, 1.9500, 2180.00),
            (6, "DRG-330", "Major Small & Large Bowel Proc w/ CC", "Surgical", "Moderate_CC", 5.10, 2.4200, 1760.00),
            (7, "DRG-065", "Intracranial Hemorrhage or Cerebral Infarct", "Neurosciences", "High_MCC", 4.40, 1.5600, 1520.00),
            (8, "DRG-871", "Septicemia or Severe Sepsis w/o MV >96h", "Medicine", "High_MCC", 5.00, 1.8800, 1490.00),
        ],
        columns=[
            "drg_key",
            "drg_code",
            "drg_description",
            "clinical_category",
            "severity_tier",
            "cms_benchmark_los_days",
            "case_mix_weight",
            "std_daily_direct_cost_usd",
        ],
    )

    dim_payer = pd.DataFrame(
        [
            (1, "PAY-COMM", "Commercial PPO Network", "Commercial", "DRG_Fixed_Plus_Outlier", 1.2800, 0.0250),
            (2, "PAY-MCAR", "Medicare Traditional FFS", "Government_Federal", "DRG_Fixed", 1.0000, 0.0320),
            (3, "PAY-MADV", "Medicare Advantage Plans", "Government_Managed", "DRG_Fixed", 0.9300, 0.0780),
            (4, "PAY-MCAD", "Medicaid Managed Care", "Government_State", "Per_Diem_Capped", 0.7700, 0.0950),
            (5, "PAY-SELF", "Self-Pay & Uninsured", "Self_Pay", "Sliding_Fee_Charity", 0.4200, 0.3400),
        ],
        columns=[
            "payer_key",
            "payer_code",
            "payer_name",
            "payer_group",
            "reimbursement_model",
            "contract_rate_multiplier",
            "denial_rate_baseline",
        ],
    )

    return dim_date, dim_department, dim_drg_procedure, dim_payer


def _choose_drg_for_dept(dept_key: int, month: int, rng: np.random.Generator) -> int:
    """Assign clinically coherent MS-DRG conditional on department and winter surge."""
    is_winter = month in (12, 1, 2)
    if dept_key == 1:  # General Internal Medicine
        probs = [0.22, 0.00, 0.28, 0.14, 0.00, 0.04, 0.04, 0.28] if is_winter else [0.20, 0.00, 0.20, 0.10, 0.00, 0.08, 0.06, 0.36]
    elif dept_key == 2:  # Cardiology & CCU
        probs = [0.58, 0.38, 0.00, 0.04, 0.00, 0.00, 0.00, 0.00]
    elif dept_key == 3:  # General & GI Surgery
        probs = [0.00, 0.00, 0.05, 0.05, 0.10, 0.68, 0.00, 0.12]
    elif dept_key == 4:  # Orthopedics & Trauma
        probs = [0.00, 0.00, 0.00, 0.00, 0.88, 0.12, 0.00, 0.00]
    elif dept_key == 5:  # Pulmonology & Respiratory
        probs = [0.06, 0.00, 0.44, 0.44, 0.00, 0.00, 0.00, 0.06]
    else:  # Neurology & Stroke Unit
        probs = [0.05, 0.00, 0.05, 0.05, 0.00, 0.00, 0.80, 0.05]
    return int(rng.choice([1, 2, 3, 4, 5, 6, 7, 8], p=probs))


def build_fact_inpatient_admissions(
    dim_date: pd.DataFrame,
    dim_department: pd.DataFrame,
    dim_drg_procedure: pd.DataFrame,
    dim_payer: pd.DataFrame,
) -> pd.DataFrame:
    """Generate 1,140 inpatient discharges across FY2026 (2025-10 to 2026-09)."""
    rng = np.random.default_rng(20261229)

    date_lookup = dim_date.set_index("full_date")["date_key"].to_dict()
    dept_map = dim_department.set_index("department_key").to_dict("index")
    drg_map = dim_drg_procedure.set_index("drg_key").to_dict("index")
    payer_map = dim_payer.set_index("payer_key").to_dict("index")

    # 1,320 discharges with realistic Jan-Feb winter respiratory/cardiac surge
    monthly_targets = {
        "2025-10": 104,
        "2025-11": 110,
        "2025-12": 118,
        "2026-01": 132,
        "2026-02": 122,
        "2026-03": 114,
        "2026-04": 104,
        "2026-05": 102,
        "2026-06": 100,
        "2026-07": 104,
        "2026-08": 104,
        "2026-09": 106,
    }

    # Build patient pool (~930 unique patients; some return for 30-day or >30-day readmissions)
    start_date = dt.date(2025, 10, 1)
    end_date = dt.date(2026, 9, 30)

    patient_last_discharge: dict[str, dt.date] = {}
    patient_payer: dict[str, int] = {}
    patient_seq = 1
    pending_readmissions: list[dict[str, object]] = []

    raw_encounters: list[dict[str, object]] = []

    for ym, target_count in monthly_targets.items():
        year, month = map(int, ym.split("-"))
        days_in_m = calendar.monthrange(year, month)[1]
        is_winter = month in (12, 1, 2)

        # Pull scheduled readmissions whose target discharge falls in this month
        month_scheduled = [r for r in pending_readmissions if r["target_ym"] == ym]
        pending_readmissions = [r for r in pending_readmissions if r["target_ym"] != ym]

        n_new = max(0, target_count - len(month_scheduled))
        encounters_this_month: list[dict[str, object]] = []

        # Process scheduled readmissions first
        for req in month_scheduled:
            encounters_this_month.append(req)

        # Generate fresh admissions for remaining monthly target
        dept_weights = (
            np.array([0.27, 0.19, 0.16, 0.12, 0.17, 0.09])
            if is_winter
            else np.array([0.24, 0.18, 0.18, 0.16, 0.14, 0.10])
        )
        for _ in range(n_new):
            dept_key = int(rng.choice(dim_department["department_key"], p=dept_weights))
            drg_key = _choose_drg_for_dept(dept_key, month, rng)

            # Payer mix varies slightly by service line (Orthopedics higher Commercial; Medicine higher Medicare/Medicaid)
            if dept_key == 4:
                payer_probs = [0.46, 0.26, 0.16, 0.09, 0.03]
            elif dept_key == 2:
                payer_probs = [0.28, 0.34, 0.22, 0.11, 0.05]
            elif dept_key in (1, 5):
                payer_probs = [0.20, 0.30, 0.23, 0.19, 0.08]
            else:
                payer_probs = [0.30, 0.28, 0.20, 0.16, 0.06]
            payer_key = int(rng.choice(dim_payer["payer_key"], p=payer_probs))

            pid = f"PAT-{patient_seq:04d}"
            patient_seq += 1
            patient_payer[pid] = payer_key

            # Choose discharge day in month ensuring admission_date >= 2025-10-01
            min_disch_day = 2 if (year == 2025 and month == 10) else 1
            disch_day = int(rng.integers(min_disch_day, days_in_m + 1))
            disch_date = dt.date(year, month, disch_day)
            encounters_this_month.append(
                {
                    "patient_id": pid,
                    "dept_key": dept_key,
                    "drg_key": drg_key,
                    "payer_key": payer_key,
                    "disch_date": disch_date,
                    "adm_date": None,
                    "is_readmission_follow": False,
                }
            )

        for enc in encounters_this_month:
            pid = str(enc["patient_id"])
            dept_key = int(enc["dept_key"])
            drg_key = int(enc["drg_key"])
            payer_key = int(enc["payer_key"])
            drg = drg_map[drg_key]
            dept = dept_map[dept_key]
            payer = payer_map[payer_key]

            bench_los = float(drg["cms_benchmark_los_days"])

            # Determine discharge disposition & excess LOS drivers
            if drg_key in (5, 2):  # Routine/moderate procedures rarely delay
                disp_probs = [0.70, 0.21, 0.08, 0.01]
            elif drg_key in (1, 4, 7, 8):
                disp_probs = [0.34, 0.28, 0.34, 0.04]
            else:
                disp_probs = [0.46, 0.28, 0.23, 0.03]
            disposition = str(
                rng.choice(["Home_Self_Care", "Home_Health", "SNF_Rehab", "AMA_or_Expired"], p=disp_probs)
            )

            # Length of stay simulation: SNF bottlenecks & winter occupancy spike drive excess LOS
            snf_delay = float(rng.uniform(1.0, 3.8)) if disposition == "SNF_Rehab" else 0.0
            winter_delay = float(rng.uniform(0.3, 1.4)) if is_winter and dept_key in (1, 5) else 0.0
            noise = float(rng.normal(0.0, 0.95))
            raw_los = round(bench_los + snf_delay + winter_delay + noise)
            actual_los = max(1, min(18, int(raw_los)))

            if enc["adm_date"] is not None:
                adm_date = enc["adm_date"]
                disch_date = adm_date + dt.timedelta(days=actual_los)
                if disch_date > end_date:
                    disch_date = end_date
                    actual_los = max(1, (disch_date - adm_date).days)
            else:
                disch_date = enc["disch_date"]
                adm_date = disch_date - dt.timedelta(days=actual_los)
                if adm_date < start_date:
                    adm_date = start_date
                    actual_los = max(1, (disch_date - adm_date).days)

            # Guard against overlapping stays for the same patient
            if pid in patient_last_discharge and adm_date <= patient_last_discharge[pid]:
                adm_date = patient_last_discharge[pid] + dt.timedelta(days=1)
                disch_date = min(end_date, adm_date + dt.timedelta(days=actual_los))
                actual_los = max(1, (disch_date - adm_date).days)

            if adm_date >= end_date:
                continue

            patient_last_discharge[pid] = disch_date

            # Admission source
            if drg_key in (5, 2) and rng.random() < 0.68:
                adm_source = "Elective_Scheduled"
            elif rng.random() < 0.12:
                adm_source = "Transfer_In"
            else:
                adm_source = "Emergency_ED"

            # Excess LOS & Cost Economics
            excess_los = round(max(0.0, actual_los - bench_los), 2)
            std_daily_direct = float(drg["std_daily_direct_cost_usd"])
            daily_overhead = float(dept["daily_bed_overhead_usd"])

            direct_cost = round(actual_los * std_daily_direct * float(rng.uniform(0.94, 1.07)), 2)
            bed_overhead = round(actual_los * daily_overhead, 2)
            total_cost = round(direct_cost + bed_overhead, 2)
            excess_los_cost = round(excess_los * (std_daily_direct + daily_overhead), 2)

            # Billed Charges & Payer Reimbursement Economics
            cmw = float(drg["case_mix_weight"])
            markup = float(rng.uniform(2.55, 2.95))
            gross_charges = round(total_cost * markup, 2)

            base_episode_cost = bench_los * (std_daily_direct + daily_overhead)
            rate_mult = float(payer["contract_rate_multiplier"])
            reimb_model = str(payer["reimbursement_model"])

            if reimb_model in ("DRG_Fixed", "DRG_Fixed_Plus_Outlier"):
                outlier_addon = (
                    max(0.0, excess_los - 4.0) * (std_daily_direct + daily_overhead) * 0.35
                    if reimb_model == "DRG_Fixed_Plus_Outlier"
                    else 0.0
                )
                allowed_amt = round(min(gross_charges, (base_episode_cost * 1.32 * rate_mult) + outlier_addon), 2)
            elif reimb_model == "Per_Diem_Capped":
                paid_days = min(float(actual_los), bench_los + 1.5)
                allowed_amt = round(min(gross_charges, paid_days * (std_daily_direct + daily_overhead) * 1.18 * rate_mult), 2)
            else:  # Sliding_Fee_Charity
                allowed_amt = round(min(gross_charges, base_episode_cost * 1.05 * rate_mult), 2)

            contractual_allowance = round(max(0.0, gross_charges - allowed_amt), 2)

            # Claim denial / uncollected write-off risk
            denial_prob = float(payer["denial_rate_baseline"]) + (0.03 if excess_los >= 3.0 and payer_key in (3, 4) else 0.0)
            is_denial = 1 if rng.random() < denial_prob else 0
            if is_denial == 1:
                loss_frac = float(rng.uniform(0.55, 0.88)) if payer_key == 5 else float(rng.uniform(0.18, 0.42))
                denied_amt = round(allowed_amt * loss_frac, 2)
            else:
                denied_amt = round(allowed_amt * float(rng.uniform(0.08, 0.22)), 2) if payer_key == 5 else 0.00

            net_reimb = round(max(0.0, allowed_amt - denied_amt), 2)
            case_margin = round(net_reimb - total_cost, 2)

            raw_encounters.append(
                {
                    "patient_id": pid,
                    "date_key": int(date_lookup[disch_date.strftime("%Y-%m-%d")]),
                    "admission_date_key": int(date_lookup[adm_date.strftime("%Y-%m-%d")]),
                    "admission_date": adm_date.strftime("%Y-%m-%d"),
                    "discharge_date": disch_date.strftime("%Y-%m-%d"),
                    "department_key": dept_key,
                    "drg_key": drg_key,
                    "payer_key": payer_key,
                    "admission_source": adm_source,
                    "discharge_disposition": disposition,
                    "actual_los_days": actual_los,
                    "benchmark_los_days": bench_los,
                    "excess_los_days": excess_los,
                    "gross_billed_charges_usd": gross_charges,
                    "contractual_allowance_usd": contractual_allowance,
                    "denied_or_uncollected_usd": denied_amt,
                    "net_reimbursement_usd": net_reimb,
                    "direct_clinical_cost_usd": direct_cost,
                    "allocated_bed_overhead_usd": bed_overhead,
                    "total_case_cost_usd": total_cost,
                    "excess_los_cost_usd": excess_los_cost,
                    "case_contribution_margin_usd": case_margin,
                    "is_denial_flag": is_denial,
                }
            )

            # Schedule a realistic 30-day (or >30-day) readmission for high-risk cohorts
            if not enc["is_readmission_follow"] and disch_date < (end_date - dt.timedelta(days=12)):
                base_readm_p = {1: 0.30, 2: 0.08, 3: 0.21, 4: 0.27, 5: 0.06, 6: 0.17, 7: 0.20, 8: 0.29}[drg_key]
                payer_bump = 1.30 if payer_key in (4, 5) else (1.15 if payer_key == 3 else 0.90)
                disp_bump = 1.25 if disposition in ("SNF_Rehab", "AMA_or_Expired") else 1.00
                if rng.random() < min(0.45, base_readm_p * payer_bump * disp_bump):
                    # 85% within 30 days, 15% at 31-65 days
                    lag_days = int(rng.integers(3, 29)) if rng.random() < 0.85 else int(rng.integers(32, 65))
                    next_adm = disch_date + dt.timedelta(days=lag_days)
                    if next_adm <= (end_date - dt.timedelta(days=3)):
                        next_ym = next_adm.strftime("%Y-%m")
                        # Usually returns to same department/medicine
                        next_dept = dept_key if rng.random() < 0.72 else 1
                        next_drg = _choose_drg_for_dept(next_dept, next_adm.month, rng)
                        pending_readmissions.append(
                            {
                                "patient_id": pid,
                                "dept_key": next_dept,
                                "drg_key": next_drg,
                                "payer_key": payer_key,
                                "disch_date": None,
                                "adm_date": next_adm,
                                "target_ym": next_ym,
                                "is_readmission_follow": True,
                            }
                        )

    # Sort chronologically by discharge date and assign sequential IDs
    fact_df = pd.DataFrame(raw_encounters).sort_values(["date_key", "admission_date_key", "patient_id"]).reset_index(drop=True)
    fact_df.insert(0, "admission_id", np.arange(1, len(fact_df) + 1))
    fact_df.insert(1, "encounter_number", [f"ENC-2026-{i:04d}" for i in range(1, len(fact_df) + 1)])
    return fact_df


def verify_dax_equivalents(
    tables: dict[str, pd.DataFrame],
    exec_sql: dict[str, object],
    dept_sql: pd.DataFrame,
) -> dict[str, float]:
    """Independently compute DAX-semantic KPIs in pandas and assert exact reconciliation with SQL."""
    fact = tables["fact_inpatient_admissions"].copy()
    dim_date = tables["dim_date"]
    dim_dept = tables["dim_department"]
    dim_drg = tables["dim_drg_procedure"]

    dax_discharges = int(len(fact))
    dax_bed_days = int(fact["actual_los_days"].sum())
    dax_avail_bed_days = int(dim_dept["staffed_beds"].sum()) * int(len(dim_date))
    dax_occupancy_pct = round(100.0 * dax_bed_days / dax_avail_bed_days, 2)
    dax_alos = round(float(fact["actual_los_days"].mean()), 2)
    dax_bench_alos = round(float(fact["benchmark_los_days"].mean()), 2)
    dax_excess_cost = round(float(fact["excess_los_cost_usd"].sum()), 2)
    dax_net_reimb = round(float(fact["net_reimbursement_usd"].sum()), 2)
    dax_gross_charges = round(float(fact["gross_billed_charges_usd"].sum()), 2)
    dax_net_reimb_ratio = round(100.0 * dax_net_reimb / dax_gross_charges, 2)
    dax_total_cost = round(float(fact["total_case_cost_usd"].sum()), 2)
    dax_cost_per_case = round(dax_total_cost / dax_discharges, 2)
    dax_margin = round(float(fact["case_contribution_margin_usd"].sum()), 2)

    # Replicate DAX 30-Day Readmission Rate % (all-cause next admission >= CurrDischDate)
    fact_dates = fact.copy()
    fact_dates["adm_dt"] = pd.to_datetime(fact_dates["admission_date"])
    fact_dates["dis_dt"] = pd.to_datetime(fact_dates["discharge_date"])

    readm_count = 0
    by_patient = fact_dates.groupby("patient_id")["adm_dt"].apply(list).to_dict()
    for _, row in fact_dates.iterrows():
        curr_dis = row["dis_dt"]
        candidates = [d for d in by_patient[row["patient_id"]] if d >= curr_dis]
        if candidates:
            next_adm = min(candidates)
            diff_days = (next_adm - curr_dis).days
            if 0 <= diff_days <= 30:
                readm_count += 1
    dax_readm_pct = round(100.0 * readm_count / dax_discharges, 2)

    # Reconcile Case Mix Index (CMI)
    merged_drg = fact.merge(dim_drg[["drg_key", "case_mix_weight"]], on="drg_key", how="left")
    dax_cmi = round(float(merged_drg["case_mix_weight"].mean()), 4)

    # Reconcile department occupancy per DAX formula
    dept_bed_days = fact.groupby("department_key")["actual_los_days"].sum().to_dict()
    for _, drow in dim_dept.iterrows():
        d_occ = round(100.0 * dept_bed_days[drow["department_key"]] / (drow["staffed_beds"] * len(dim_date)), 2)
        sql_occ = float(dept_sql.loc[dept_sql["department_code"] == drow["department_code"], "bed_occupancy_rate_pct"].iloc[0])
        assert abs(d_occ - sql_occ) < 0.01, f"Dept occupancy mismatch on {drow['department_code']}: {d_occ} vs {sql_occ}"

    assert dax_discharges == int(exec_sql["total_discharges"])
    assert dax_bed_days == int(exec_sql["total_bed_days"])
    assert dax_avail_bed_days == int(exec_sql["available_bed_days"])
    assert abs(dax_occupancy_pct - float(exec_sql["bed_occupancy_rate_pct"])) < 0.01
    assert abs(dax_alos - float(exec_sql["actual_alos_days"])) < 0.01
    assert abs(dax_bench_alos - float(exec_sql["benchmark_alos_days"])) < 0.01
    assert abs(dax_excess_cost - float(exec_sql["excess_los_cost_usd"])) < 0.01
    assert readm_count == int(exec_sql["readmissions_30d"])
    assert abs(dax_readm_pct - float(exec_sql["readmission_rate_30d_pct"])) < 0.01
    assert abs(dax_net_reimb - float(exec_sql["net_reimbursement_usd"])) < 0.01
    assert abs(dax_net_reimb_ratio - float(exec_sql["net_reimbursement_ratio_pct"])) < 0.01
    assert abs(dax_cost_per_case - float(exec_sql["cost_per_case_usd"])) < 0.01
    assert abs(dax_margin - float(exec_sql["case_contribution_margin_usd"])) < 0.01

    return {
        "dax_total_discharges": dax_discharges,
        "dax_bed_occupancy_rate_pct": dax_occupancy_pct,
        "dax_alos_days": dax_alos,
        "dax_excess_los_cost_usd": dax_excess_cost,
        "dax_readmission_rate_30d_pct": dax_readm_pct,
        "dax_net_reimbursement_ratio_pct": dax_net_reimb_ratio,
        "dax_cost_per_case_usd": dax_cost_per_case,
        "dax_case_contribution_margin_usd": dax_margin,
        "dax_case_mix_index": dax_cmi,
    }


def run_sql_reconciliation(tables: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Load Star Schema into SQLite, assert zero orphan keys, and execute analytical SQL queries."""
    conn = sqlite3.connect(":memory:")
    for name, df in tables.items():
        df.to_sql(name, conn, index=False, if_exists="replace")

    orphan_checks = {
        "discharge_date_orphans": "SELECT COUNT(*) FROM fact_inpatient_admissions f LEFT JOIN dim_date d ON f.date_key = d.date_key WHERE d.date_key IS NULL",
        "admit_date_orphans": "SELECT COUNT(*) FROM fact_inpatient_admissions f LEFT JOIN dim_date d ON f.admission_date_key = d.date_key WHERE d.date_key IS NULL",
        "department_orphans": "SELECT COUNT(*) FROM fact_inpatient_admissions f LEFT JOIN dim_department dp ON f.department_key = dp.department_key WHERE dp.department_key IS NULL",
        "drg_orphans": "SELECT COUNT(*) FROM fact_inpatient_admissions f LEFT JOIN dim_drg_procedure dr ON f.drg_key = dr.drg_key WHERE dr.drg_key IS NULL",
        "payer_orphans": "SELECT COUNT(*) FROM fact_inpatient_admissions f LEFT JOIN dim_payer py ON f.payer_key = py.payer_key WHERE py.payer_key IS NULL",
    }
    for check_name, sql in orphan_checks.items():
        cnt = int(conn.execute(sql).fetchone()[0])
        if cnt != 0:
            raise ValueError(f"Referential integrity violation: {check_name}={cnt}")

    sql_text = (BASE_DIR / "sql" / "02_analytical_sql_kpis.sql").read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]

    exec_summary = pd.read_sql_query(statements[0], conn).to_dict(orient="records")[0]
    dept_df = pd.read_sql_query(statements[1], conn)
    drg_df = pd.read_sql_query(statements[2], conn)
    payer_df = pd.read_sql_query(statements[3], conn)
    monthly_df = pd.read_sql_query(statements[4], conn)
    readm_df = pd.read_sql_query(statements[5], conn)

    dax_reconciled = verify_dax_equivalents(tables, exec_summary, dept_df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([exec_summary]).to_csv(OUTPUT_DIR / "hospital_executive_summary.csv", index=False)
    dept_df.to_csv(OUTPUT_DIR / "department_capacity_performance.csv", index=False)
    drg_df.to_csv(OUTPUT_DIR / "drg_los_variance_hotspots.csv", index=False)
    payer_df.to_csv(OUTPUT_DIR / "payer_reimbursement_bridge.csv", index=False)
    monthly_df.to_csv(OUTPUT_DIR / "monthly_capacity_trend.csv", index=False)
    readm_df.to_csv(OUTPUT_DIR / "readmission_window_buckets.csv", index=False)

    summary = {
        "referential_integrity_orphans": 0,
        "executive_summary": exec_summary,
        "dax_reconciliation": dax_reconciled,
        "department_breakdown": dept_df.to_dict(orient="records"),
        "drg_breakdown": drg_df.to_dict(orient="records"),
        "payer_breakdown": payer_df.to_dict(orient="records"),
        "monthly_trend": monthly_df.to_dict(orient="records"),
        "readmission_buckets": readm_df.to_dict(orient="records"),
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
    plt.rcParams["text.parse_math"] = False
    from matplotlib.patches import Patch

    dept_df = pd.DataFrame(summary["department_breakdown"]).sort_values("bed_occupancy_rate_pct", ascending=True)
    monthly_df = pd.DataFrame(summary["monthly_trend"])
    payer_df = pd.DataFrame(summary["payer_breakdown"]).sort_values("margin_per_case_usd", ascending=True)
    drg_df = pd.DataFrame(summary["drg_breakdown"]).sort_values("excess_los_cost_usd", ascending=True)

    # Figure 1: Department Bed Occupancy vs. Target & Monthly Capacity / Readmission Trend
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.4), dpi=200)
    fig.patch.set_facecolor(BG)

    dept_colors = [CRIMSON if v >= 85.0 else NAVY for v in dept_df["bed_occupancy_rate_pct"]]
    bars1 = ax1.barh(dept_df["department_name"], dept_df["bed_occupancy_rate_pct"], color=dept_colors, height=0.58)
    style_axis(ax1)
    ax1.axvline(85.0, color=SLATE, linestyle="--", linewidth=1.2, label="85.0% Safe Capacity Target")
    ax1.set_title("Department Bed Occupancy Rate (%) & Excess LOS Cost", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax1.set_xlabel("Bed Occupancy Rate (% of Staffed Bed-Days)", fontsize=9.5, color=SLATE)
    max_occ = float(dept_df["bed_occupancy_rate_pct"].max())
    ax1.set_xlim(0, max(145.0, max_occ + 48.0))

    for bar, occ, ex_cost in zip(
        bars1,
        dept_df["bed_occupancy_rate_pct"],
        dept_df["excess_los_cost_usd"] / 1000.0,
    ):
        ax1.text(
            occ + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{occ:.1f}%  (+${ex_cost:,.0f}K excess)",
            va="center",
            ha="left",
            fontsize=8.1,
            fontweight="bold",
            color=CRIMSON if occ >= 85.0 else NAVY,
        )
    ax1.legend(frameon=False, fontsize=8.4, loc="lower right")

    # Panel 2: Monthly Bed Occupancy % & 30-Day Readmission Rate % (excluding right-censored final month)
    x_idx = np.arange(len(monthly_df))
    style_axis(ax2)
    l1 = ax2.plot(
        x_idx,
        monthly_df["bed_occupancy_rate_pct"],
        color=NAVY,
        marker="o",
        linewidth=2.2,
        markersize=5,
        label="Bed Occupancy % (Left)",
    )
    ax2.axhline(85.0, color=MUTED, linestyle=":", linewidth=1.1)
    ax2.set_xticks(x_idx)
    ax2.set_xticklabels(monthly_df["year_month"], rotation=38, ha="right", fontsize=8.2)
    ax2.set_ylabel("Bed Occupancy Rate (%)", fontsize=9.5, color=NAVY)
    ax2.set_ylim(55.0, max(108.0, float(monthly_df["bed_occupancy_rate_pct"].max()) + 9.0))
    ax2.set_title("Monthly Bed Occupancy Surge vs. 30-Day Readmission Rate", fontsize=11, fontweight="bold", color=NAVY, pad=12)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["right"].set_color("#CBD5E1")
    ax2_r.tick_params(colors=CRIMSON, labelsize=9)
    uncensored = monthly_df.iloc[:-1]
    l2 = ax2_r.plot(
        np.arange(len(uncensored)),
        uncensored["readmission_rate_30d_pct"],
        color=CRIMSON,
        linestyle="--",
        marker="s",
        linewidth=2.0,
        markersize=4.5,
        label="30-Day Readmission % (Right, uncensored)",
    )
    ax2_r.set_ylabel("30-Day Readmission Rate (%)", fontsize=9.5, color=CRIMSON)
    ax2_r.set_ylim(0.0, max(18.0, float(uncensored["readmission_rate_30d_pct"].max()) + 5.5))

    # Annotate peak occupancy month
    peak_i = int(monthly_df["bed_occupancy_rate_pct"].idxmax())
    peak_occ = float(monthly_df.loc[peak_i, "bed_occupancy_rate_pct"])
    peak_ym = str(monthly_df.loc[peak_i, "year_month"])
    ax2.annotate(
        f"Winter Peak {peak_ym}: {peak_occ:.1f}%",
        xy=(peak_i, peak_occ),
        xytext=(min(len(monthly_df) - 4, max(0, peak_i - 1)), min(106.0, peak_occ + 5.5)),
        fontsize=8.1,
        fontweight="bold",
        color=NAVY,
        arrowprops={"arrowstyle": "->", "color": SLATE, "lw": 0.9},
    )

    lines = l1 + l2
    labels = [ln.get_label() for ln in lines]
    ax2.legend(lines, labels, frameon=False, fontsize=8.1, loc="lower left")

    plt.tight_layout(pad=2.0)
    fig.savefig(PLOTS_DIR / "01_capacity_alos_and_readmissions.png", dpi=200, facecolor=BG)
    plt.close(fig)

    # Figure 2: Payer Reimbursement vs Cost per Case & DRG Excess LOS Cost Pareto
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.6, 5.6), dpi=200)
    fig.patch.set_facecolor(BG)

    y_pos = np.arange(len(payer_df))
    h = 0.36
    reimb_k = payer_df["reimbursement_per_case_usd"] / 1000.0
    cost_k = payer_df["cost_per_case_usd"] / 1000.0
    reimb_colors = [CRIMSON if m < 0 else NAVY for m in payer_df["margin_per_case_usd"]]

    ax1.barh(y_pos + h / 2, reimb_k, height=h, color=reimb_colors)
    ax1.barh(y_pos - h / 2, cost_k, height=h, color=MUTED)
    style_axis(ax1)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(payer_df["payer_name"], fontsize=8.8)
    ax1.set_title("Payer Net Reimbursement vs. Total Cost per Case ($K)", fontsize=11, fontweight="bold", color=NAVY, pad=24)
    ax1.set_xlabel("Amount per Inpatient Case ($ Thousands USD)", fontsize=9.5, color=SLATE)
    max_x1 = max(float(reimb_k.max()), float(cost_k.max()))
    ax1.set_xlim(0, max_x1 + 7.2)

    for yi, rk, ck, mk in zip(y_pos, reimb_k, cost_k, payer_df["margin_per_case_usd"] / 1000.0):
        sign = "+" if mk >= 0 else "-"
        ax1.text(
            rk + 0.22,
            yi + h / 2,
            f"${rk:.2f}K ({sign}${abs(mk):.2f}K margin)",
            va="center",
            ha="left",
            fontsize=8.0,
            fontweight="bold",
            color=CRIMSON if mk < 0 else NAVY,
        )
        ax1.text(
            ck + 0.22,
            yi - h / 2,
            f"${ck:.2f}K cost",
            va="center",
            ha="left",
            fontsize=8.0,
            color=SLATE,
        )
    legend_handles = [
        Patch(facecolor=NAVY, label="Net Reimbursement / Case ($K)"),
        Patch(facecolor=MUTED, label="Total Cost / Case ($K)"),
    ]
    ax1.legend(handles=legend_handles, frameon=False, fontsize=8.3, loc="lower center", bbox_to_anchor=(0.5, 0.99), ncol=2)

    # Panel 2: MS-DRG Excess LOS Cost ($K) & 30-Day Readmission Rate
    short_names = {
        "DRG-291": "DRG-291 Heart Failure w/ MCC",
        "DRG-871": "DRG-871 Sepsis w/o MV >96h",
        "DRG-193": "DRG-193 Pneumonia w/ MCC",
        "DRG-189": "DRG-189 Pulmonary Edema & Resp.",
        "DRG-330": "DRG-330 Major Bowel Proc. w/ CC",
        "DRG-065": "DRG-065 Stroke / Hemorrhage",
        "DRG-470": "DRG-470 Hip & Knee Replacement",
        "DRG-247": "DRG-247 Percutaneous CV Stent",
    }
    drg_labels = [short_names.get(c, c) for c in drg_df["drg_code"]]
    drg_colors = [
        CRIMSON if (r >= 9.0 or p >= 15.0) else SLATE
        for r, p in zip(drg_df["readmission_rate_30d_pct"], drg_df["excess_cost_pareto_pct"])
    ]
    bars2 = ax2.barh(drg_labels, drg_df["excess_los_cost_usd"] / 1000.0, color=drg_colors, height=0.58)
    style_axis(ax2)
    ax2.set_title("MS-DRG Excess LOS Cost ($K) & 30-Day Readmission %", fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax2.set_xlabel("Uncompensated Excess LOS Cost ($ Thousands USD)", fontsize=9.5, color=SLATE)
    max_x2 = float((drg_df["excess_los_cost_usd"] / 1000.0).max())
    ax2.set_xlim(0, max_x2 + 265.0)

    for bar, ex_k, share, readm in zip(
        bars2,
        drg_df["excess_los_cost_usd"] / 1000.0,
        drg_df["excess_cost_pareto_pct"],
        drg_df["readmission_rate_30d_pct"],
    ):
        is_hot = readm >= 9.0 or share >= 15.0
        ax2.text(
            ex_k + 8.0,
            bar.get_y() + bar.get_height() / 2,
            f"${ex_k:,.1f}K ({share:.1f}% | {readm:.1f}% readm.)",
            va="center",
            ha="left",
            fontsize=8.0,
            fontweight="bold",
            color=CRIMSON if is_hot else NAVY,
        )

    plt.tight_layout(pad=2.0)
    fig.savefig(PLOTS_DIR / "02_payer_reimbursement_and_drg_margin.png", dpi=200, facecolor=BG)
    plt.close(fig)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dim_date, dim_department, dim_drg_procedure, dim_payer = build_dimensions()
    fact_admissions = build_fact_inpatient_admissions(dim_date, dim_department, dim_drg_procedure, dim_payer)

    tables = {
        "dim_date": dim_date,
        "dim_department": dim_department,
        "dim_drg_procedure": dim_drg_procedure,
        "dim_payer": dim_payer,
        "fact_inpatient_admissions": fact_admissions,
    }
    for name, df in tables.items():
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)

    summary = run_sql_reconciliation(tables)
    generate_plots(summary)
    print(json.dumps(summary["executive_summary"], indent=2))
    print(json.dumps(summary["dax_reconciliation"], indent=2))


if __name__ == "__main__":
    main()
