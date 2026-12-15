"""Phase 2.2 validation tests: key-level reconciliation, offsetting errors, doc consistency."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.data.reconciliation.reconciler import reconcile_by_keys
from src.data.reference.registry import load_port_overrides
from src.data.transformations.normalize import classify_cty_entity


def test_offsetting_period_errors_fail_key_level_reconciliation() -> None:
    """Grand totals match (100 == 100), but per-month keys fail (+10 / -10)."""
    left = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "gen_val_mo": 60.0},
        {"hs10_code": "8481100020", "year_month": "2024-02", "gen_val_mo": 40.0},
    ])
    right = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "gen_val_mo": 50.0},
        {"hs10_code": "8481100020", "year_month": "2024-02", "gen_val_mo": 50.0},
    ])
    res = reconcile_by_keys(left, right, ["hs10_code", "year_month"], "gen_val_mo", "offset_test")
    assert res["left_grand_total"] == res["right_grand_total"] == 100.0
    assert res["status"] == "FAILED"
    assert res["mismatched_keys"] == 2
    assert res["max_abs_diff"] == 10.0


def test_key_level_reconciliation_passes_when_exact() -> None:
    left = pd.DataFrame([
        {"hs6_code": "848110", "year_month": "2024-01", "gen_val_mo": 100.0},
        {"hs6_code": "848120", "year_month": "2024-01", "gen_val_mo": 50.0},
    ])
    right = pd.DataFrame([
        {"hs6_code": "848110", "year_month": "2024-01", "gen_val_mo": 100.0},
        {"hs6_code": "848120", "year_month": "2024-01", "gen_val_mo": 50.0},
    ])
    res = reconcile_by_keys(left, right, ["hs6_code", "year_month"], "gen_val_mo", "exact_test")
    assert res["status"] == "PASSED"
    assert res["keys_tested"] == 2
    assert res["mismatched_keys"] == 0


def test_iceland_4000_is_individual_country() -> None:
    assert classify_cty_entity("4000", "ICELAND")[2] == "individual_country"


def test_repo_port_1791_override_remains_disabled() -> None:
    repo = Path(__file__).resolve().parents[1]
    assert "1791" not in load_port_overrides(repo)


def test_no_stale_21622_or_1791_resolved_claims_in_docs() -> None:
    repo = Path(__file__).resolve().parents[1]
    for rel in ["DATA_README.md", "docs/REFERENCE_DATA_SOURCES.md", "docs/DATA_ENGINEERING_PLAN.md"]:
        text = (repo / rel).read_text(encoding="utf-8")
        assert "21,622" not in text, f"Stale 21,622 found in {rel}"
        assert "resolved via verified override" not in text.lower(), f"Stale 1791 claim in {rel}"
    reg = json.loads((repo / "data/reference/reference_registry.json").read_text(encoding="utf-8"))
    by_id = {s["reference_id"]: s for s in reg["sources"]}
    assert by_id["port_1791_schedule_d"]["status"] == "pending_retrieval"
    assert by_id["census_country_grouping_codes"]["status"] == "verified"
