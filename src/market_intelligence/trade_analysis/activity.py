"""Long-form monthly market activity analytical table builder (read-only over Phase 2 Parquets)."""

from __future__ import annotations

from pathlib import Path
from typing import List

import pandas as pd
import pyarrow.parquet as pq

from src.market_intelligence.trade_analysis.concentration import compute_concentration_metrics
from src.market_intelligence.trade_analysis.transformations import (
    compute_effective_duty_rate,
    compute_mom_change,
    compute_yoy_change,
)

ACTIVITY_COLUMNS = [
    "period",
    "metric_name",
    "metric_value",
    "unit",
    "source_dataset",
    "source_grain",
    "hs_code",
    "geography_type",
    "geography_code",
    "geography_name",
    "is_summary_row",
    "confidence_level",
    "limitations",
]


def build_trade_activity_table(repo_dir: str | Path) -> pd.DataFrame:
    """Build unified long-form market_activity DataFrame from Phase 2 Parquet tables."""
    repo = Path(repo_dir)
    records: List[dict] = []

    # 1. Imports HS-10 (world total series from Data/imports/)
    imp = pq.read_table(repo / "Data/processed/trade/imports_hs10/data.parquet").to_pandas()
    imp = imp.sort_values(["hs10_code", "year_month"]).reset_index(drop=True)
    for (hs10, unit), grp in imp.groupby(["hs10_code", "unit_qy1"], sort=True):
        grp = grp.sort_values("year_month").reset_index(drop=True)
        val_mom = compute_mom_change(grp["gen_val_mo"])
        val_yoy = compute_yoy_change(grp["gen_val_mo"], 12)
        for i, row in grp.iterrows():
            ym = str(row["year_month"])
            base = {
                "period": ym, "source_dataset": "imports_hs10", "source_grain": "hs10_month",
                "hs_code": str(hs10), "geography_type": "world_total",
                "geography_code": "-", "geography_name": "TOTAL FOR ALL COUNTRIES",
                "is_summary_row": True, "confidence_level": "Verified",
                "limitations": "Public US Census trade flow; not company demand; single_snapshot_revised_no_alfred.",
            }
            records.append({**base, "metric_name": "import_gen_val_mo", "metric_value": float(row["gen_val_mo"]), "unit": "USD"})
            records.append({**base, "metric_name": "import_con_qty_mo", "metric_value": float(row["con_qy1_mo"]), "unit": str(unit)})
            if pd.notna(val_mom.iloc[i]):
                records.append({**base, "metric_name": "import_gen_val_mom_pct", "metric_value": float(val_mom.iloc[i]), "unit": "ratio"})
            if pd.notna(val_yoy.iloc[i]):
                records.append({**base, "metric_name": "import_gen_val_yoy_pct", "metric_value": float(val_yoy.iloc[i]), "unit": "ratio"})
            rate, reason = compute_effective_duty_rate(row["cal_dut_mo"], row["dut_val_mo"])
            if rate is not None:
                records.append({**base, "metric_name": "effective_duty_rate", "metric_value": rate, "unit": "ratio"})
            else:
                records.append({**base, "metric_name": "effective_duty_rate", "metric_value": None, "unit": "ratio", "limitations": f"Unavailable: {reason}. {base['limitations']}"})

    # 2. Exports HS-10 (world total series from Data/exports/)
    exp = pq.read_table(repo / "Data/processed/trade/exports_hs10/data.parquet").to_pandas()
    for (hs10, unit), grp in exp.groupby(["hs10_code", "unit_qy1"], sort=True):
        grp = grp.sort_values("year_month").reset_index(drop=True)
        val_mom = compute_mom_change(grp["all_val_mo"])
        val_yoy = compute_yoy_change(grp["all_val_mo"], 12)
        for i, row in grp.iterrows():
            ym = str(row["year_month"])
            base = {
                "period": ym, "source_dataset": "exports_hs10", "source_grain": "hs10_month",
                "hs_code": str(hs10), "geography_type": "world_total",
                "geography_code": "-", "geography_name": "TOTAL FOR ALL COUNTRIES",
                "is_summary_row": True, "confidence_level": "Verified",
                "limitations": "Schedule B export code (differs from HTS imports); single_snapshot_revised_no_alfred.",
            }
            records.append({**base, "metric_name": "export_all_val_mo", "metric_value": float(row["all_val_mo"]), "unit": "USD"})
            records.append({**base, "metric_name": "export_qty_mo", "metric_value": float(row["qty_1_mo"]), "unit": str(unit)})
            if pd.notna(val_mom.iloc[i]):
                records.append({**base, "metric_name": "export_all_val_mom_pct", "metric_value": float(val_mom.iloc[i]), "unit": "ratio"})
            if pd.notna(val_yoy.iloc[i]):
                records.append({**base, "metric_name": "export_all_val_yoy_pct", "metric_value": float(val_yoy.iloc[i]), "unit": "ratio"})

    # 3. Country sourcing concentration (individual_country ONLY)
    cty = pq.read_table(repo / "Data/processed/trade/country_imports_hs10/data.parquet").to_pandas()
    conc = compute_concentration_metrics(cty, ["hs10_code", "year_month"])
    cty_names = cty[cty["entity_type"] == "individual_country"].drop_duplicates("cty_code").set_index("cty_code")["cty_name"].to_dict()
    for _, row in conc.iterrows():
        if row["status"] != "ok":
            continue
        base = {
            "period": str(row["year_month"]), "source_dataset": "country_imports_hs10",
            "source_grain": "hs10_month", "hs_code": str(row["hs10_code"]),
            "geography_type": "individual_country_aggregate", "geography_code": str(row["top1_entity"]),
            "geography_name": str(cty_names.get(row["top1_entity"], "")),
            "is_summary_row": False, "confidence_level": "Verified",
            "limitations": "Computed on individual_country rows only (215 codes); excludes 21 aggregate/group/regional codes.",
        }
        records.append({**base, "metric_name": "country_hhi", "metric_value": float(row["hhi"]), "unit": "proportion_sq"})
        records.append({**base, "metric_name": "country_top3_share", "metric_value": float(row["top3_share"]), "unit": "ratio"})
        records.append({**base, "metric_name": "country_top5_share", "metric_value": float(row["top5_share"]), "unit": "ratio"})
        records.append({**base, "metric_name": "country_top1_share", "metric_value": float(row["top1_share"]), "unit": "ratio"})

    # 4. Port imports HS-6 totals & top-port shares (excluding PORT='-'; preserving 1791 caveat)
    port = pq.read_table(repo / "Data/processed/trade/port_imports_hs6/data.parquet").to_pandas()
    port_detail = port[~port["is_summary_row"]]
    port_hs6_tot = port_detail.groupby(["hs6_code", "year_month"], as_index=False)[["gen_val_mo", "ves_wgt_mo_kg", "air_wgt_mo_kg"]].sum()
    for _, row in port_hs6_tot.iterrows():
        base = {
            "period": str(row["year_month"]), "source_dataset": "port_imports_hs6",
            "source_grain": "hs6_month", "hs_code": str(row["hs6_code"]),
            "geography_type": "all_ports_excl_summary", "geography_code": "ALL_DETAIL_PORTS",
            "geography_name": "All detail ports (incl. unresolved 1791)",
            "is_summary_row": False, "confidence_level": "Strong proxy",
            "limitations": "HS-6 grain only (not valve-family specific). Includes unresolved PORT=1791 (258 rows, blank PORT_NAME, $109.3M air-only).",
        }
        records.append({**base, "metric_name": "port_gen_val_mo", "metric_value": float(row["gen_val_mo"]), "unit": "USD"})
        records.append({**base, "metric_name": "port_ves_wgt_mo_kg", "metric_value": float(row["ves_wgt_mo_kg"]), "unit": "KG"})
        records.append({**base, "metric_name": "port_air_wgt_mo_kg", "metric_value": float(row["air_wgt_mo_kg"]), "unit": "KG"})

    # 5. State imports HS-6 totals (excluding STATE='-')
    state = pq.read_table(repo / "Data/processed/trade/state_imports_hs6/data.parquet").to_pandas()
    state_detail = state[~state["is_summary_row"]]
    state_hs6_tot = state_detail.groupby(["hs6_code", "year_month"], as_index=False)[["gen_val_mo", "ves_wgt_mo_kg", "air_wgt_mo_kg"]].sum()
    for _, row in state_hs6_tot.iterrows():
        base = {
            "period": str(row["year_month"]), "source_dataset": "state_imports_hs6",
            "source_grain": "hs6_month", "hs_code": str(row["hs6_code"]),
            "geography_type": "all_states_excl_summary", "geography_code": "ALL_DETAIL_STATES",
            "geography_name": "All detail states/territories",
            "is_summary_row": False, "confidence_level": "Verified",
            "limitations": "HS-6 grain only (not valve-family specific); excludes STATE='-'.",
        }
        records.append({**base, "metric_name": "state_gen_val_mo", "metric_value": float(row["gen_val_mo"]), "unit": "USD"})
        records.append({**base, "metric_name": "state_ves_wgt_mo_kg", "metric_value": float(row["ves_wgt_mo_kg"]), "unit": "KG"})
        records.append({**base, "metric_name": "state_air_wgt_mo_kg", "metric_value": float(row["air_wgt_mo_kg"]), "unit": "KG"})

    return pd.DataFrame(records, columns=ACTIVITY_COLUMNS)
