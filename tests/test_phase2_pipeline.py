"""Phase 2 unit and integration tests (no network required, raw files untouched)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data.ingestion.census_parser import CensusParseError, parse_census_aoa_file
from src.data.reconciliation.reconciler import (
    reconcile_hs10_to_hs6,
    reconcile_imports_vs_country_world_total,
)
from src.data.reference.registry import (
    apply_exact_concordance,
    build_exact_concordance_map,
    hs10_to_hs6,
)
from src.data.transformations.normalize import (
    classify_cty_summary,
    classify_state_summary,
    infer_year_from_filename,
    parse_numeric,
    parse_numeric_safe,
    parse_year_month,
)
from src.data.transformations.parquet_writer import write_parquet_atomic


def test_parse_aoa_identical_duplicate_headers(tmp_path: Path) -> None:
    fp = tmp_path / "ok.json"
    fp.write_text(json.dumps([
        ["I_COMMODITY", "GEN_VAL_MO", "I_COMMODITY"],
        ["8481100020", "100", "8481100020"],
    ]), encoding="utf-8")
    parsed = parse_census_aoa_file(fp)
    assert parsed.headers == ["I_COMMODITY", "GEN_VAL_MO"]
    assert parsed.removed_duplicate_columns == ["I_COMMODITY"]
    assert parsed.rows == [["8481100020", "100"]]


def test_parse_aoa_conflicting_duplicate_headers_raises(tmp_path: Path) -> None:
    fp = tmp_path / "conflict.json"
    fp.write_text(json.dumps([
        ["I_COMMODITY", "GEN_VAL_MO", "I_COMMODITY"],
        ["8481100020", "100", "8481999999"],
    ]), encoding="utf-8")
    with pytest.raises(CensusParseError, match="conflicting duplicate header"):
        parse_census_aoa_file(fp)


def test_parse_aoa_invalid_json_and_malformed_row_length(tmp_path: Path) -> None:
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("error: unknown variable", encoding="utf-8")
    with pytest.raises(CensusParseError, match="invalid JSON"):
        parse_census_aoa_file(bad_json)

    bad_len = tmp_path / "len.json"
    bad_len.write_text(json.dumps([["a", "b"], ["1"]]), encoding="utf-8")
    with pytest.raises(CensusParseError, match="length mismatch"):
        parse_census_aoa_file(bad_len)


def test_leading_zero_preservation_and_hs10_to_hs6() -> None:
    assert hs10_to_hs6("8481100020") == "848110"
    with pytest.raises(ValueError):
        hs10_to_hs6("8481")


def test_numeric_parsing_blanks_suppressed_and_invalid() -> None:
    assert parse_numeric("1234.50") == (1234.5, "ok")
    assert parse_numeric("") == (None, "blank")
    assert parse_numeric(None) == (None, "null")
    assert parse_numeric("D") == (None, "suppressed")
    assert parse_numeric("(S)") == (None, "suppressed")
    assert parse_numeric_safe("NOT_A_NUM") == (None, "invalid")
    with pytest.raises(ValueError):
        parse_numeric("NOT_A_NUM")


def test_date_parsing_rejects_invalid() -> None:
    ym, dt = parse_year_month("2024-03")
    assert ym == "2024-03"
    assert str(dt) == "2024-03-01"
    with pytest.raises(ValueError):
        parse_year_month("2024-13")


def test_summary_row_classification() -> None:
    assert classify_cty_summary("-") == (True, "world_total")
    assert classify_cty_summary("0001") == (True, "opec_bloc")
    assert classify_cty_summary("0003") == (True, "european_union_bloc")
    assert classify_cty_summary("5200") == (False, "country_detail")
    assert classify_state_summary("-") == (True, "state_total")
    assert classify_state_summary("TX") == (False, "state_detail")


def test_infer_year_from_filename_with_provenance() -> None:
    assert infer_year_from_filename("aies2023_3329.json") == (2023, "inferred_from_filename")
    assert infer_year_from_filename("aies_hist_3329.json") == (None, "missing")


def test_many_to_many_concordance_exact() -> None:
    conc = build_exact_concordance_map([
        ("8481100020", "332911"),
        ("8481100020", "332912"),
        ("8481809050", "332919"),
    ])
    res = apply_exact_concordance(["8481100020", "9999999999"], conc)
    assert res["matched"] == {"8481100020": ["332911", "332912"]}
    assert res["unmatched"] == ["9999999999"]
    assert res["many_to_many_count"] == 1


def test_reconciliation_pass_and_fail_cases() -> None:
    imp_df = pd.DataFrame([
        {"hs10_code": "8481100020", "hs6_code": "848110", "year_month": "2024-01", "gen_val_mo": 100.0, "cal_dut_mo": 5.0},
    ])
    cty_ok = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "-", "entity_type": "world_total", "gen_val_mo": 100.0, "cal_dut_mo": 5.0},
    ])
    cty_bad = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "-", "entity_type": "world_total", "gen_val_mo": 150.0, "cal_dut_mo": 5.0},
    ])
    assert reconcile_imports_vs_country_world_total(imp_df, cty_ok)["status"] == "PASSED"
    assert reconcile_imports_vs_country_world_total(imp_df, cty_bad)["status"] == "REVIEW_REQUIRED"
    assert reconcile_hs10_to_hs6(imp_df, "gen_val_mo", ["hs6_code", "year_month"])["status"] == "PASSED"


def test_deterministic_parquet_write(tmp_path: Path) -> None:
    t1 = pa.table({"k": ["b", "a"], "v": [2.0, 1.0]})
    t2 = pa.table({"k": ["a", "b"], "v": [1.0, 2.0]})
    p1 = write_parquet_atomic(t1, tmp_path / "d1", "data.parquet", sort_keys=["k"])
    p2 = write_parquet_atomic(t2, tmp_path / "d2", "data.parquet", sort_keys=["k"])
    assert pq.read_table(p1).equals(pq.read_table(p2))


def test_integration_real_canonical_import_file() -> None:
    sample = Path(__file__).resolve().parents[1] / "Data" / "imports" / "8481100020.json"
    if not sample.exists():
        pytest.skip("Real repository sample not present")
    parsed = parse_census_aoa_file(sample, "Data/imports/8481100020.json")
    assert parsed.removed_duplicate_columns == ["I_COMMODITY"]
    assert len(parsed.rows) > 0
