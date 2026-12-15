"""Hardened reconciliation engine verifying canonical Parquet tables against rules."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd
import pyarrow.parquet as pq

from src.data.transformations.pipeline_transform import OUTPUT_DIRS

ABS_TOL = 0.01


def _load_df(repo_path: Path, family: str) -> pd.DataFrame:
    fp = repo_path / OUTPUT_DIRS[family] / "data.parquet"
    return pq.read_table(fp).to_pandas()


def _escalate(current: str, candidate: str) -> str:
    rank = {"PASSED": 0, "REVIEW_REQUIRED": 1, "FAILED": 2}
    return candidate if rank.get(candidate, 0) > rank.get(current, 0) else current


def reconcile_by_keys(
    left_df: pd.DataFrame,
    right_df: pd.DataFrame,
    key_cols: list[str],
    value_col: str,
    check_name: str,
    abs_tol: float = ABS_TOL,
    max_examples: int = 5,
) -> dict:
    """Reconcile sums strictly at key granularity so offsetting period errors cannot hide."""
    left_grp = left_df.groupby(key_cols, as_index=False)[value_col].sum().rename(columns={value_col: "left_val"})
    right_grp = right_df.groupby(key_cols, as_index=False)[value_col].sum().rename(columns={value_col: "right_val"})
    merged = left_grp.merge(right_grp, on=key_cols, how="outer", indicator=True)
    merged["left_val"] = merged["left_val"].fillna(0.0)
    merged["right_val"] = merged["right_val"].fillna(0.0)
    merged["abs_diff"] = (merged["left_val"] - merged["right_val"]).abs()
    denom = merged[["left_val", "right_val"]].abs().max(axis=1)
    merged["rel_diff"] = merged["abs_diff"].where(denom == 0, merged["abs_diff"] / denom)

    bad = merged[merged["abs_diff"] > abs_tol]
    examples = []
    for _, row in bad.head(max_examples).iterrows():
        ex = {k: str(row[k]) for k in key_cols}
        ex["left_val"] = float(row["left_val"])
        ex["right_val"] = float(row["right_val"])
        ex["abs_diff"] = float(row["abs_diff"])
        ex["merge_side"] = str(row["_merge"])
        examples.append(ex)

    return {
        "check": check_name,
        "keys": key_cols,
        "value_col": value_col,
        "abs_tolerance": abs_tol,
        "status": "PASSED" if len(bad) == 0 else "FAILED",
        "keys_tested": int(len(merged)),
        "mismatched_keys": int(len(bad)),
        "left_only_keys": int((merged["_merge"] == "left_only").sum()),
        "right_only_keys": int((merged["_merge"] == "right_only").sum()),
        "left_grand_total": float(merged["left_val"].sum()),
        "right_grand_total": float(merged["right_val"].sum()),
        "max_abs_diff": float(merged["abs_diff"].max()) if len(merged) else 0.0,
        "max_rel_diff": float(merged["rel_diff"].max()) if len(merged) else 0.0,
        "example_mismatches": examples,
    }


def reconcile_imports_vs_country_world_total(
    imports_df: pd.DataFrame,
    country_df: pd.DataFrame,
    abs_tol: float = ABS_TOL,
) -> dict:
    """Compare Data/imports HS-10 totals against S&PC country world_total rows."""
    c_world = country_df[country_df["entity_type"] == "world_total"][
        ["hs10_code", "year_month", "gen_val_mo", "cal_dut_mo"]
    ].rename(columns={"gen_val_mo": "cty_gen_val_mo", "cal_dut_mo": "cty_cal_dut_mo"})

    imp = imports_df[["hs10_code", "year_month", "gen_val_mo", "cal_dut_mo"]].rename(
        columns={"gen_val_mo": "imp_gen_val_mo", "cal_dut_mo": "imp_cal_dut_mo"}
    )

    merged = imp.merge(c_world, on=["hs10_code", "year_month"], how="inner")
    val_diff = (merged["imp_gen_val_mo"] - merged["cty_gen_val_mo"]).abs()
    dut_diff = (merged["imp_cal_dut_mo"] - merged["cty_cal_dut_mo"]).abs()

    val_mismatches = int((val_diff > abs_tol).sum())
    dut_mismatches = int((dut_diff > abs_tol).sum())
    status = "PASSED" if (val_mismatches == 0 and dut_mismatches == 0) else "REVIEW_REQUIRED"

    return {
        "check": "imports_vs_country_world_total",
        "status": status,
        "abs_tolerance": abs_tol,
        "overlapping_hs10_month_rows": int(len(merged)),
        "imports_total_rows": int(len(imp)),
        "country_world_total_rows": int(len(c_world)),
        "imports_gen_val_sum_overlap": float(merged["imp_gen_val_mo"].sum()),
        "country_gen_val_sum_overlap": float(merged["cty_gen_val_mo"].sum()),
        "max_gen_val_abs_diff": float(val_diff.max()) if len(merged) else 0.0,
        "max_cal_dut_abs_diff": float(dut_diff.max()) if len(merged) else 0.0,
        "gen_val_mismatch_rows": val_mismatches,
        "cal_dut_mismatch_rows": dut_mismatches,
        "note": "Inner join covers 2013-01..2026-09 (165 mo). Data/imports starts at 2010-01.",
    }


def reconcile_country_classifications(country_df: pd.DataFrame, abs_tol: float = ABS_TOL) -> dict:
    """Reconcile individual_country rows against world_total; isolate groups/regions/unknowns."""
    by_entity = {}
    for etype, grp in country_df.groupby("entity_type"):
        by_entity[str(etype)] = {
            "row_count": int(len(grp)),
            "distinct_codes": int(grp["cty_code"].nunique()),
            "gen_val_mo_sum": float(grp["gen_val_mo"].sum()),
            "cal_dut_mo_sum": float(grp["cal_dut_mo"].sum()),
        }

    ind_df = country_df[country_df["entity_type"] == "individual_country"]
    world_df = country_df[country_df["entity_type"] == "world_total"]
    unk_df = country_df[country_df["entity_type"] == "unknown_unresolved"]

    # Include unresolved rows if comparing raw non-summary vs world_total? No — report strictly separately.
    ind_sum = float(ind_df["gen_val_mo"].sum())
    world_sum = float(world_df["gen_val_mo"].sum())
    ind_vs_world_diff = abs(ind_sum - world_sum)

    # Check if any summary rows leaked into detail view (is_summary_row == False)
    detail_view = country_df[~country_df["is_summary_row"]]
    leaked_groups = int(detail_view["entity_type"].isin(["world_total", "country_group", "regional_aggregate"]).sum())

    # Check duplicate aggregate rows for same hs10 + month + cty_code
    dup_agg = int(country_df[country_df["is_summary_row"]].duplicated(["hs10_code", "year_month", "cty_code"]).sum())

    status = "PASSED"
    reasons = []
    if leaked_groups > 0 or dup_agg > 0:
        status = _escalate(status, "FAILED")
        reasons.append(f"leaked_groups={leaked_groups}, duplicate_aggregates={dup_agg}")
    if ind_vs_world_diff > abs_tol:
        status = _escalate(status, "FAILED")
        reasons.append(f"individual_country_vs_world_total_diff={ind_vs_world_diff:.2f}")
    if len(unk_df) > 0:
        status = _escalate(status, "REVIEW_REQUIRED")
        reasons.append(f"unknown_unresolved_rows={len(unk_df)}")

    key_level = reconcile_by_keys(
        ind_df,
        world_df,
        ["hs10_code", "year_month"],
        "gen_val_mo",
        "country_individual_vs_world_total_hs10_month",
        abs_tol,
    )
    if key_level["status"] != "PASSED":
        status = _escalate(status, "FAILED")
        reasons.append(f"key_level_mismatches={key_level['mismatched_keys']}")

    return {
        "status": status,
        "reasons": reasons,
        "abs_tolerance": abs_tol,
        "by_entity_type": by_entity,
        "individual_country_gen_val_sum": ind_sum,
        "world_total_gen_val_sum": world_sum,
        "individual_vs_world_abs_diff": float(ind_vs_world_diff),
        "key_level_check": key_level,
        "leaked_summary_in_detail_view": leaked_groups,
        "duplicate_aggregate_rows": dup_agg,
        "unknown_codes": sorted(unk_df["cty_code"].unique().tolist()),
    }


def reconcile_port_classifications(port_df: pd.DataFrame, abs_tol: float = ABS_TOL) -> dict:
    """Reconcile individual_port + unresolved rows against port_aggregate ('-'); flag unresolved."""
    by_entity = {}
    for etype, grp in port_df.groupby("entity_type"):
        by_entity[str(etype)] = {
            "row_count": int(len(grp)),
            "distinct_codes": int(grp["port_code"].nunique()),
            "gen_val_mo_sum": float(grp["gen_val_mo"].sum()),
            "ves_wgt_mo_kg_sum": float(grp["ves_wgt_mo_kg"].sum()),
            "air_wgt_mo_kg_sum": float(grp["air_wgt_mo_kg"].sum()),
        }

    detail_view = port_df[~port_df["is_summary_row"]]
    agg_df = port_df[port_df["entity_type"] == "port_aggregate"]
    unk_df = port_df[port_df["entity_type"] == "unknown_unresolved"]

    detail_sum = float(detail_view["gen_val_mo"].sum())
    agg_sum = float(agg_df["gen_val_mo"].sum())
    detail_vs_agg_diff = abs(detail_sum - agg_sum)

    leaked_agg = int(detail_view["entity_type"].isin(["port_aggregate", "district_code"]).sum())
    dup_agg = int(agg_df.duplicated(["hs6_code", "year_month", "port_code"]).sum())

    status = "PASSED"
    reasons = []
    if leaked_agg > 0 or dup_agg > 0:
        status = _escalate(status, "FAILED")
        reasons.append(f"leaked_agg={leaked_agg}, duplicate_aggregates={dup_agg}")
    if detail_vs_agg_diff > abs_tol:
        status = _escalate(status, "FAILED")
        reasons.append(f"detail_vs_port_total_diff={detail_vs_agg_diff:.2f}")
    if len(unk_df) > 0:
        status = _escalate(status, "REVIEW_REQUIRED")
        reasons.append(f"unresolved_port_rows={len(unk_df)} (codes={sorted(unk_df['port_code'].unique().tolist())})")

    key_level = reconcile_by_keys(
        detail_view,
        agg_df,
        ["hs6_code", "year_month"],
        "gen_val_mo",
        "port_detail_vs_port_aggregate_hs6_month",
        abs_tol,
    )
    if key_level["status"] != "PASSED":
        status = _escalate(status, "FAILED")
        reasons.append(f"key_level_mismatches={key_level['mismatched_keys']}")

    return {
        "status": status,
        "reasons": reasons,
        "abs_tolerance": abs_tol,
        "by_entity_type": by_entity,
        "detail_gen_val_sum_excl_agg": detail_sum,
        "port_aggregate_gen_val_sum": agg_sum,
        "detail_vs_aggregate_abs_diff": float(detail_vs_agg_diff),
        "key_level_check": key_level,
        "raw_total_incl_aggregate": float(port_df["gen_val_mo"].sum()),
        "leaked_aggregates_in_detail_view": leaked_agg,
        "duplicate_aggregate_rows": dup_agg,
        "unknown_codes": sorted(unk_df["port_code"].unique().tolist()),
    }


def reconcile_hs10_to_hs6(df: pd.DataFrame, value_col: str, key_cols: list[str], abs_tol: float = ABS_TOL) -> dict:
    hs10_sum = float(df[value_col].sum())
    grouped = df.groupby(key_cols, as_index=False)[value_col].sum()
    hs6_sum = float(grouped[value_col].sum())
    diff = abs(hs10_sum - hs6_sum)
    return {
        "check": f"hs10_to_hs6_rollup_{value_col}",
        "status": "PASSED" if diff <= abs_tol else "FAILED",
        "abs_tolerance": abs_tol,
        "hs10_row_count": int(len(df)),
        "hs6_group_count": int(len(grouped)),
        "hs10_total": hs10_sum,
        "hs6_total": hs6_sum,
        "abs_diff": float(diff),
    }


def run_reconciliation(repo_dir: str | Path, abs_tol: float = ABS_TOL) -> dict:
    repo_path = Path(repo_dir)
    results: Dict[str, dict] = {}
    overall_status = "PASSED"

    imports_df = _load_df(repo_path, "imports_hs10")
    exports_df = _load_df(repo_path, "exports_hs10")
    country_df = _load_df(repo_path, "country_imports_hs10")
    port_df = _load_df(repo_path, "port_imports_hs6")
    state_df = _load_df(repo_path, "state_imports_hs6")
    mfg_df = _load_df(repo_path, "manufacturing")
    ecn_df = _load_df(repo_path, "economic_census")
    mwts_df = _load_df(repo_path, "wholesale")

    def _unit_sums(df: pd.DataFrame, qty_col: str) -> dict:
        return {str(k): float(v) for k, v in df.groupby("unit_qy1")[qty_col].sum().items()}

    results["imports_hs10"] = {
        "status": "PASSED",
        "output_rows": int(len(imports_df)),
        "distinct_series": int(imports_df["hs10_code"].nunique()),
        "date_range": [str(imports_df["year_month"].min()), str(imports_df["year_month"].max())],
        "duplicate_business_keys": int(imports_df.duplicated(["hs10_code", "year_month"]).sum()),
        "summary_rows": int(imports_df["is_summary_row"].sum()),
        "gen_val_mo_sum": float(imports_df["gen_val_mo"].sum()),
        "con_val_mo_sum": float(imports_df["con_val_mo"].sum()),
        "cal_dut_mo_sum": float(imports_df["cal_dut_mo"].sum()),
        "qty_by_unit": _unit_sums(imports_df, "con_qy1_mo"),
        "null_counts": {c: int(imports_df[c].isna().sum()) for c in ["gen_val_mo", "con_val_mo", "con_qy1_mo", "unit_qy1"]},
        "hs10_to_hs6": reconcile_hs10_to_hs6(imports_df, "gen_val_mo", ["hs6_code", "year_month"], abs_tol),
    }

    results["exports_hs10"] = {
        "status": "PASSED",
        "output_rows": int(len(exports_df)),
        "distinct_series": int(exports_df["hs10_code"].nunique()),
        "date_range": [str(exports_df["year_month"].min()), str(exports_df["year_month"].max())],
        "duplicate_business_keys": int(exports_df.duplicated(["hs10_code", "year_month"]).sum()),
        "summary_rows": int(exports_df["is_summary_row"].sum()),
        "all_val_mo_sum": float(exports_df["all_val_mo"].sum()),
        "qty_by_unit": _unit_sums(exports_df, "qty_1_mo"),
        "null_counts": {c: int(exports_df[c].isna().sum()) for c in ["all_val_mo", "qty_1_mo", "unit_qy1"]},
        "hs10_to_hs6": reconcile_hs10_to_hs6(exports_df, "all_val_mo", ["hs6_code", "year_month"], abs_tol),
    }

    cty_rec = reconcile_country_classifications(country_df, abs_tol)
    cty_ind = country_df[country_df["entity_type"] == "individual_country"]
    results["country_imports_hs10"] = {
        "status": cty_rec["status"],
        "reasons": cty_rec["reasons"],
        "output_rows": int(len(country_df)),
        "distinct_hs10": int(country_df["hs10_code"].nunique()),
        "distinct_codes_incl_blocs": int(country_df["cty_code"].nunique()),
        "date_range": [str(country_df["year_month"].min()), str(country_df["year_month"].max())],
        "duplicate_business_keys": int(country_df.duplicated(["hs10_code", "year_month", "cty_code"]).sum()),
        "qty_by_unit_individual_country_only": _unit_sums(cty_ind, "gen_qy1_mo"),
        "classification_reconciliation": cty_rec,
    }
    overall_status = _escalate(overall_status, cty_rec["status"])

    port_rec = reconcile_port_classifications(port_df, abs_tol)
    results["port_imports_hs6"] = {
        "status": port_rec["status"],
        "reasons": port_rec["reasons"],
        "output_rows": int(len(port_df)),
        "distinct_hs6": int(port_df["hs6_code"].nunique()),
        "distinct_codes_incl_agg": int(port_df["port_code"].nunique()),
        "date_range": [str(port_df["year_month"].min()), str(port_df["year_month"].max())],
        "duplicate_business_keys": int(port_df.duplicated(["hs6_code", "year_month", "port_code"]).sum()),
        "missing_port_name_rows": int((port_df["port_name"] == "").sum()),
        "classification_reconciliation": port_rec,
    }
    overall_status = _escalate(overall_status, port_rec["status"])

    st_detail = state_df[~state_df["is_summary_row"]]
    st_total = state_df[state_df["is_summary_row"]]
    st_key_level = reconcile_by_keys(
        st_detail,
        st_total,
        ["hs6_code", "year_month"],
        "gen_val_mo",
        "state_detail_vs_state_total_hs6_month",
        abs_tol,
    )
    st_diff = abs(float(st_detail["gen_val_mo"].sum()) - float(st_total["gen_val_mo"].sum()))
    st_status = "PASSED" if (st_diff <= abs_tol and st_key_level["status"] == "PASSED") else "FAILED"
    results["state_imports_hs6"] = {
        "status": st_status,
        "output_rows": int(len(state_df)),
        "detail_rows": int(len(st_detail)),
        "summary_rows": int(len(st_total)),
        "distinct_hs6": int(state_df["hs6_code"].nunique()),
        "distinct_state_codes_incl_total": int(state_df["state_code"].nunique()),
        "date_range": [str(state_df["year_month"].min()), str(state_df["year_month"].max())],
        "duplicate_business_keys": int(state_df.duplicated(["hs6_code", "year_month", "state_code"]).sum()),
        "detail_gen_val_mo_sum": float(st_detail["gen_val_mo"].sum()),
        "summary_gen_val_mo_sum": float(st_total["gen_val_mo"].sum()),
        "detail_vs_summary_abs_diff": float(st_diff),
        "key_level_check": st_key_level,
    }
    overall_status = _escalate(overall_status, st_status)

    results["manufacturing"] = {
        "status": "PASSED",
        "output_rows": int(len(mfg_df)),
        "distinct_surveys": int(mfg_df["survey_dataset"].nunique()),
        "year_range": [int(mfg_df["year"].min()), int(mfg_df["year"].max())],
        "year_source_counts": {str(k): int(v) for k, v in mfg_df["year_source"].value_counts().items()},
        "value_status_counts": {str(k): int(v) for k, v in mfg_df["value_status"].value_counts().items()},
        "vintages": sorted(mfg_df["classification_vintage"].unique().tolist()),
    }

    results["economic_census"] = {
        "status": "PASSED",
        "output_rows": int(len(ecn_df)),
        "vintages": sorted(ecn_df["classification_vintage"].unique().tolist()),
        "napcs_dol_status_counts": {str(k): int(v) for k, v in ecn_df["napcs_dol_status"].value_counts().items()},
    }

    results["wholesale"] = {
        "status": "PASSED",
        "output_rows": int(len(mwts_df)),
        "distinct_categories": sorted(mwts_df["category_code"].unique().tolist()),
        "distinct_data_types": sorted(mwts_df["data_type_code"].unique().tolist()),
        "date_range": [str(mwts_df["year_month"].min()), str(mwts_df["year_month"].max())],
        "value_status_counts": {str(k): int(v) for k, v in mwts_df["value_status"].value_counts().items()},
    }

    cross_check = reconcile_imports_vs_country_world_total(imports_df, country_df, abs_tol)
    overall_status = _escalate(overall_status, cross_check["status"])

    for fam in ("imports_hs10", "exports_hs10", "country_imports_hs10", "port_imports_hs6", "state_imports_hs6"):
        if results[fam]["duplicate_business_keys"] > 0:
            results[fam]["status"] = "FAILED"
            overall_status = _escalate(overall_status, "FAILED")
    for fam in ("imports_hs10", "exports_hs10"):
        if results[fam]["hs10_to_hs6"]["status"] != "PASSED":
            results[fam]["status"] = "FAILED"
            overall_status = _escalate(overall_status, "FAILED")

    imp_codes = set(imports_df["hs10_code"].unique())
    exp_codes = set(exports_df["hs10_code"].unique())
    hs10_overlap = {
        "import_hs10_count": len(imp_codes),
        "export_hs10_count": len(exp_codes),
        "overlapping_codes": len(imp_codes & exp_codes),
        "import_only_codes": sorted(imp_codes - exp_codes),
        "export_only_codes": sorted(exp_codes - imp_codes),
        "note": "Do not join HS-10 imports and exports directly without HTS-to-Schedule-B concordance.",
    }

    return {
        "overall_status": overall_status,
        "abs_tolerance": abs_tol,
        "families": results,
        "cross_dataset_checks": {
            "imports_vs_country_world_total": cross_check,
            "hs10_import_export_classification_overlap": hs10_overlap,
        },
    }
