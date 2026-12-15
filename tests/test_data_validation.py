"""Unit tests for the initial data-validation foundation (synthetic fixtures)."""

from __future__ import annotations

import json
from pathlib import Path

from src.data.ingestion.inventory import FileRecord, inventory_directory
from src.data.reference.canonical_sources import classify_canonical_role, is_canonical_data_file
from src.data.validation.continuity import check_monthly_continuity
from src.data.validation.duplicate_detector import summarize_duplicates
from src.data.validation.schema_validator import validate_json_file
from src.data.validation.summary_rows import detect_summary_rows
from src.data.validation.units import validate_units


def test_inventory_directory_and_placeholders(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_text('[["x"], ["1"]]', encoding="utf-8")
    (tmp_path / "json").write_text("\n", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.json").write_text('[["x"], ["1"]]', encoding="utf-8")

    records = inventory_directory(tmp_path)
    assert len(records) == 3
    by_name = {r.filename: r for r in records}
    assert by_name["json"].is_empty_placeholder is True
    assert by_name["a.json"].is_empty_placeholder is False
    assert by_name["a.json"].sha256 == by_name["b.json"].sha256


def test_duplicate_detection() -> None:
    recs = [
        FileRecord("Data/imports/x.json", "x.json", "json", 10, "aaa", False),
        FileRecord("data/x.json", "x.json", "json", 10, "aaa", False),
        FileRecord("Data/exports/y.json", "y.json", "json", 12, "bbb", False),
    ]
    summary = summarize_duplicates(recs)
    assert summary["duplicate_group_count"] == 1
    assert summary["redundant_file_count"] == 1
    assert summary["groups"]["aaa"] == ["Data/imports/x.json", "data/x.json"]


def test_schema_validator_detects_duplicate_headers_and_invalid_json(tmp_path: Path) -> None:
    dup_file = tmp_path / "dup.json"
    dup_file.write_text(
        json.dumps([["I_COMMODITY", "GEN_VAL_MO", "I_COMMODITY", "time"], ["8481100020", "100", "8481100020", "2024-01"]]),
        encoding="utf-8",
    )
    res = validate_json_file(dup_file, "dup.json")
    assert res.is_valid_json is True
    assert res.format_type == "census_array_of_arrays"
    assert res.row_count == 1
    assert res.duplicate_columns == ["I_COMMODITY"]

    bad_file = tmp_path / "bad.json"
    bad_file.write_text("<html>404 Not Found</html>", encoding="utf-8")
    bad_res = validate_json_file(bad_file, "bad.json")
    assert bad_res.is_valid_json is False
    assert bad_res.format_type == "invalid"


def test_monthly_continuity() -> None:
    ok = check_monthly_continuity(["2024-01", "2024-02", "2024-03"])
    assert ok.is_continuous is True
    assert ok.missing_months == []

    gap = check_monthly_continuity(["2024-01", "2024-03", "2024-13"])
    assert gap.is_continuous is False
    assert gap.missing_months == ["2024-02"]
    assert gap.invalid_values == ["2024-13"]


def test_summary_row_detection() -> None:
    header = ["CTY_CODE", "STATE", "GEN_VAL_MO"]
    rows = [
        ["-", "-", "1000"],
        ["0001", "TX", "200"],
        ["0003", "CA", "300"],
        ["5200", "NY", "50"],
    ]
    found = detect_summary_rows(header, rows)
    assert found["CTY_CODE"] == {"-": 1, "0001": 1, "0003": 1}
    assert found["STATE"] == {"-": 1}


def test_mixed_unit_validation() -> None:
    header = ["UNIT_QY1", "QTY"]
    mixed = validate_units(header, [["NO", "10"], ["KG", "5"]])
    assert mixed is not None
    assert mixed.is_mixed is True
    assert mixed.unit_counts == {"NO": 1, "KG": 1}

    single = validate_units(header, [["NO", "10"], ["NO", "20"]])
    assert single is not None
    assert single.is_mixed is False


def test_canonical_source_classification() -> None:
    assert classify_canonical_role("Data/imports/8481100020.json") == "canonical_trade_imports_hs10"
    assert is_canonical_data_file("Data/imports/8481100020.json") is True
    assert classify_canonical_role("data/8481100020.json") == "duplicate_of_Data_imports"
    assert is_canonical_data_file("data/8481100020.json") is False
    assert classify_canonical_role("Data/aies,asm/ecn2017_lines.json") == "invalid_api_response"
    assert classify_canonical_role("trade_geo/json4") == "placeholder"
