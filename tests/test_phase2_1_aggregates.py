"""Phase 2.1 tests: Census country-group, regional, port-aggregate, override, and status rules."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.data.reconciliation.reconciler import (
    reconcile_country_classifications,
    reconcile_imports_vs_country_world_total,
    reconcile_port_classifications,
)
from src.data.reference.registry import load_port_overrides
from src.data.transformations.normalize import classify_cty_entity, classify_port_entity


def test_country_entity_classifications() -> None:
    # World total
    assert classify_cty_entity("-", "TOTAL FOR ALL COUNTRIES") == (
        True, "world_total", "world_total", "verified_grouping_reference"
    )
    # Country groups (sample across 0001..0028)
    for code in ("0001", "0003", "0014", "0017", "0020", "0021", "0022", "0023", "0024", "0025", "0026", "0027", "0028"):
        is_sum, _, ent, status = classify_cty_entity(code, "GROUP")
        assert is_sum is True
        assert ent == "country_group"
        assert status == "verified_grouping_reference"
    # Regional aggregates
    for code in ("1XXX", "2XXX", "3XXX", "4XXX", "5XXX", "6XXX", "7XXX"):
        is_sum, _, ent, status = classify_cty_entity(code, "REGION")
        assert is_sum is True
        assert ent == "regional_aggregate"
        assert status == "verified_grouping_reference"
    # Individual country (including 4000 = ICELAND!)
    assert classify_cty_entity("4000", "ICELAND") == (
        False, "country_detail", "individual_country", "source_named_country"
    )
    # Unknown / unresolved code
    assert classify_cty_entity("0099", "UNKNOWN GROUP") == (
        False, "unknown_unresolved", "unknown_unresolved", "unresolved"
    )


def test_port_entity_classifications() -> None:
    assert classify_port_entity("-", "TOTAL FOR ALL PORTS") == (
        True, "port_total", "port_aggregate", "verified_aggregate_code"
    )
    assert classify_port_entity("1700", "SAVANNAH DISTRICT") == (
        True, "district_aggregate", "district_code", "unresolved_district_check"
    )
    assert classify_port_entity("2704", "LOS ANGELES, CA") == (
        False, "port_detail", "individual_port", "source_named_port"
    )
    # Unresolved blank name (e.g., PORT 1791 when no verified override applied)
    assert classify_port_entity("1791", "", {}) == (
        False, "unknown_unresolved", "unknown_unresolved", "unresolved_blank_source_name"
    )


def test_unverified_port_override_is_not_applied(tmp_path: Path) -> None:
    ref_dir = tmp_path / "data" / "reference"
    ref_dir.mkdir(parents=True)
    (ref_dir / "verified_port_overrides.json").write_text(
        json.dumps({
            "apply_in_pipeline": False,
            "overrides": {
                "1791": {"candidate_port_name": "DHL Hub, Atlanta, GA", "status": "pending_retrieval", "apply": False}
            },
        }),
        encoding="utf-8",
    )
    assert load_port_overrides(tmp_path) == {}


def test_country_reconciliation_prevents_group_leakage_and_dup_agg() -> None:
    ok_df = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "-", "is_summary_row": True, "entity_type": "world_total", "gen_val_mo": 100.0, "cal_dut_mo": 5.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "0026", "is_summary_row": True, "entity_type": "country_group", "gen_val_mo": 80.0, "cal_dut_mo": 4.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "5XXX", "is_summary_row": True, "entity_type": "regional_aggregate", "gen_val_mo": 60.0, "cal_dut_mo": 3.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "5700", "is_summary_row": False, "entity_type": "individual_country", "gen_val_mo": 60.0, "cal_dut_mo": 3.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "4280", "is_summary_row": False, "entity_type": "individual_country", "gen_val_mo": 40.0, "cal_dut_mo": 2.0},
    ])
    res_ok = reconcile_country_classifications(ok_df)
    assert res_ok["status"] == "PASSED"
    assert res_ok["individual_vs_world_abs_diff"] == 0.0

    # Leaked summary row into detail view must FAIL
    leak_df = ok_df.copy()
    leak_df.loc[leak_df["cty_code"] == "0026", "is_summary_row"] = False
    assert reconcile_country_classifications(leak_df)["status"] == "FAILED"

    # Duplicate aggregate row must FAIL
    dup_df = pd.concat([ok_df, ok_df[ok_df["cty_code"] == "-"]], ignore_index=True)
    assert reconcile_country_classifications(dup_df)["status"] == "FAILED"

    # Unknown country code triggers REVIEW_REQUIRED (not PASSED)
    unk_df = pd.concat([
        ok_df,
        pd.DataFrame([{"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "0099", "is_summary_row": False, "entity_type": "unknown_unresolved", "gen_val_mo": 0.0, "cal_dut_mo": 0.0}]),
    ], ignore_index=True)
    assert reconcile_country_classifications(unk_df)["status"] == "REVIEW_REQUIRED"


def test_port_reconciliation_flags_unresolved_and_prevents_double_count() -> None:
    df_ok = pd.DataFrame([
        {"hs6_code": "848110", "year_month": "2024-01", "port_code": "-", "is_summary_row": True, "entity_type": "port_aggregate", "gen_val_mo": 100.0, "ves_wgt_mo_kg": 10.0, "air_wgt_mo_kg": 2.0},
        {"hs6_code": "848110", "year_month": "2024-01", "port_code": "2704", "is_summary_row": False, "entity_type": "individual_port", "gen_val_mo": 100.0, "ves_wgt_mo_kg": 10.0, "air_wgt_mo_kg": 2.0},
    ])
    assert reconcile_port_classifications(df_ok)["status"] == "PASSED"

    # Unresolved port (e.g. 1791) MUST return REVIEW_REQUIRED
    df_unk = pd.DataFrame([
        {"hs6_code": "848110", "year_month": "2024-01", "port_code": "-", "is_summary_row": True, "entity_type": "port_aggregate", "gen_val_mo": 110.0, "ves_wgt_mo_kg": 10.0, "air_wgt_mo_kg": 2.0},
        {"hs6_code": "848110", "year_month": "2024-01", "port_code": "2704", "is_summary_row": False, "entity_type": "individual_port", "gen_val_mo": 100.0, "ves_wgt_mo_kg": 10.0, "air_wgt_mo_kg": 2.0},
        {"hs6_code": "848110", "year_month": "2024-01", "port_code": "1791", "is_summary_row": False, "entity_type": "unknown_unresolved", "gen_val_mo": 10.0, "ves_wgt_mo_kg": 0.0, "air_wgt_mo_kg": 0.0},
    ])
    res_unk = reconcile_port_classifications(df_unk)
    assert res_unk["status"] == "REVIEW_REQUIRED"
    assert res_unk["detail_vs_aggregate_abs_diff"] == 0.0
    assert res_unk["unknown_codes"] == ["1791"]


def test_imports_vs_country_world_total_uses_entity_type() -> None:
    imp_df = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "gen_val_mo": 100.0, "cal_dut_mo": 5.0},
    ])
    cty_df = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "entity_type": "world_total", "gen_val_mo": 100.0, "cal_dut_mo": 5.0},
    ])
    assert reconcile_imports_vs_country_world_total(imp_df, cty_df)["status"] == "PASSED"
