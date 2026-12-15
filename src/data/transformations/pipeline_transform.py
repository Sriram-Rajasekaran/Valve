"""Canonical transformation pipeline: raw Census JSONs -> validated, typed Parquet tables."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import pyarrow as pa

from src.data.ingestion.census_parser import parse_census_aoa_file
from src.data.ingestion.inventory import inventory_git_tracked
from src.data.reference.canonical_sources import classify_canonical_role
from src.data.reference.registry import hs10_to_hs6, load_country_grouping_reference, load_port_overrides
from src.data.transformations.normalize import (
    classify_cty_entity,
    classify_cty_summary,
    classify_port_entity,
    classify_state_summary,
    infer_year_from_filename,
    parse_numeric,
    parse_numeric_safe,
    parse_year_month,
    validate_year,
)
from src.data.transformations.parquet_writer import write_parquet_atomic

TRANSFORM_VERSION = "2.2.0"
SCHEMA_VERSION = "1.0.0"
VINTAGE_STATUS = "single_snapshot_revised_no_alfred"
SOURCE_MANIFEST_REL_PATH = "Data/processed/source_manifest.json"

# Explicit output subpaths under data/processed/
OUTPUT_DIRS = {
    "imports_hs10": "data/processed/trade/imports_hs10",
    "exports_hs10": "data/processed/trade/exports_hs10",
    "country_imports_hs10": "data/processed/trade/country_imports_hs10",
    "port_imports_hs6": "data/processed/trade/port_imports_hs6",
    "state_imports_hs6": "data/processed/trade/state_imports_hs6",
    "manufacturing": "data/processed/manufacturing",
    "economic_census": "data/processed/economic_census",
    "wholesale": "data/processed/wholesale",
}


def _git_snapshot_date(repo_path: Path) -> str:
    try:
        dt = subprocess.check_output(
            ["git", "-C", str(repo_path), "log", "-1", "--format=%cs", "HEAD"],
            text=True,
        ).strip()
        return dt if dt else "unknown"
    except Exception:
        return "unknown"


def _source_manifest_sha256(files: List[str], sha_map: Dict[str, str]) -> str:
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(f"{rel}:{sha_map.get(rel, 'unknown')}\n".encode("utf-8"))
    return h.hexdigest()


def _provenance_meta(
    family: str,
    files: List[str],
    sha_map: Dict[str, str],
    git_head_commit_date: str,
    processing_date_utc: str,
) -> Dict[str, str]:
    return {
        "dataset_family": family,
        "schema_version": SCHEMA_VERSION,
        "transform_version": TRANSFORM_VERSION,
        "vintage_status": VINTAGE_STATUS,
        "source_snapshot_date": "unknown",
        "source_snapshot_date_source": "census_extraction_date_not_recorded",
        "git_head_commit_date": git_head_commit_date,
        "processing_snapshot_date": processing_date_utc,
        "processing_snapshot_date_source": "pipeline_run_date_utc",
        "source_manifest_path": SOURCE_MANIFEST_REL_PATH,
        "source_file_count": str(len(files)),
        "source_files_manifest_sha256": _source_manifest_sha256(files, sha_map),
    }


def _build_imports_hs10(repo_path: Path, files: List[str]) -> pa.Table:
    rows = []
    for rel in sorted(files):
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        for r in parsed.rows:
            hs10 = str(r[idx["I_COMMODITY"]]).strip()
            hs6 = hs10_to_hs6(hs10)
            ym, pdate = parse_year_month(r[idx["time"]])
            cty = str(r[idx["CTY_CODE"]]).strip()
            is_sum, sum_type = classify_cty_summary(cty)
            con_val, _ = parse_numeric(r[idx["CON_VAL_MO"]])
            gen_val, _ = parse_numeric(r[idx["GEN_VAL_MO"]])
            con_qty, _ = parse_numeric(r[idx["CON_QY1_MO"]])
            cal_dut, _ = parse_numeric(r[idx["CAL_DUT_MO"]])
            dut_val, _ = parse_numeric(r[idx["DUT_VAL_MO"]])
            rows.append({
                "hs10_code": hs10,
                "hs6_code": hs6,
                "cty_code": cty,
                "is_summary_row": is_sum,
                "summary_type": sum_type,
                "year_month": ym,
                "period_start_date": pdate,
                "unit_qy1": str(r[idx["UNIT_QY1"]]).strip(),
                "con_val_mo": con_val,
                "gen_val_mo": gen_val,
                "con_qy1_mo": con_qty,
                "cal_dut_mo": cal_dut,
                "dut_val_mo": dut_val,
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
    schema = pa.schema([
        ("hs10_code", pa.string()), ("hs6_code", pa.string()), ("cty_code", pa.string()),
        ("is_summary_row", pa.bool_()), ("summary_type", pa.string()),
        ("year_month", pa.string()), ("period_start_date", pa.date32()),
        ("unit_qy1", pa.string()),
        ("con_val_mo", pa.float64()), ("gen_val_mo", pa.float64()),
        ("con_qy1_mo", pa.float64()), ("cal_dut_mo", pa.float64()), ("dut_val_mo", pa.float64()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def _build_exports_hs10(repo_path: Path, files: List[str]) -> pa.Table:
    rows = []
    for rel in sorted(files):
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        for r in parsed.rows:
            hs10 = str(r[idx["E_COMMODITY"]]).strip()
            hs6 = hs10_to_hs6(hs10)
            ym, pdate = parse_year_month(r[idx["time"]])
            cty = str(r[idx["CTY_CODE"]]).strip()
            is_sum, sum_type = classify_cty_summary(cty)
            all_val, _ = parse_numeric(r[idx["ALL_VAL_MO"]])
            qty, _ = parse_numeric(r[idx["QTY_1_MO"]])
            rows.append({
                "hs10_code": hs10,
                "hs6_code": hs6,
                "cty_code": cty,
                "is_summary_row": is_sum,
                "summary_type": sum_type,
                "year_month": ym,
                "period_start_date": pdate,
                "unit_qy1": str(r[idx["UNIT_QY1"]]).strip(),
                "all_val_mo": all_val,
                "qty_1_mo": qty,
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
    schema = pa.schema([
        ("hs10_code", pa.string()), ("hs6_code", pa.string()), ("cty_code", pa.string()),
        ("is_summary_row", pa.bool_()), ("summary_type", pa.string()),
        ("year_month", pa.string()), ("period_start_date", pa.date32()),
        ("unit_qy1", pa.string()),
        ("all_val_mo", pa.float64()), ("qty_1_mo", pa.float64()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def _build_country_imports_hs10(repo_path: Path, files: List[str], grouping_ref: Dict[str, dict]) -> pa.Table:
    schema = pa.schema([
        ("hs10_code", pa.string()), ("hs6_code", pa.string()), ("comm_lvl", pa.string()),
        ("cty_code", pa.string()), ("cty_name", pa.string()),
        ("is_summary_row", pa.bool_()), ("summary_type", pa.string()),
        ("entity_type", pa.string()), ("reference_status", pa.string()),
        ("year_month", pa.string()), ("period_start_date", pa.date32()),
        ("unit_qy1", pa.string()),
        ("gen_val_mo", pa.float64()), ("gen_qy1_mo", pa.float64()), ("cal_dut_mo", pa.float64()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    batches: List[pa.RecordBatch] = []
    for rel in sorted(files):
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        file_rows = []
        for r in parsed.rows:
            hs10 = str(r[idx["I_COMMODITY"]]).strip()
            hs6 = hs10_to_hs6(hs10)
            ym, pdate = parse_year_month(r[idx["time"]])
            cty = str(r[idx["CTY_CODE"]]).strip()
            cty_name = str(r[idx["CTY_NAME"]]).strip()
            is_sum, sum_type, ent_type, ref_status = classify_cty_entity(cty, cty_name, grouping_ref)
            gen_val, _ = parse_numeric(r[idx["GEN_VAL_MO"]])
            gen_qty, _ = parse_numeric(r[idx["GEN_QY1_MO"]])
            cal_dut, _ = parse_numeric(r[idx["CAL_DUT_MO"]])
            file_rows.append({
                "hs10_code": hs10,
                "hs6_code": hs6,
                "comm_lvl": str(r[idx["COMM_LVL"]]).strip(),
                "cty_code": cty,
                "cty_name": cty_name,
                "is_summary_row": is_sum,
                "summary_type": sum_type,
                "entity_type": ent_type,
                "reference_status": ref_status,
                "year_month": ym,
                "period_start_date": pdate,
                "unit_qy1": str(r[idx["UNIT_QY1"]]).strip(),
                "gen_val_mo": gen_val,
                "gen_qy1_mo": gen_qty,
                "cal_dut_mo": cal_dut,
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
        if file_rows:
            batches.append(pa.RecordBatch.from_pylist(file_rows, schema=schema))
    return pa.Table.from_batches(batches, schema=schema)


def _build_port_imports_hs6(repo_path: Path, files: List[str], port_overrides: Dict[str, str]) -> pa.Table:
    rows = []
    for rel in sorted(files):
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        for r in parsed.rows:
            port = str(r[idx["PORT"]]).strip()
            raw_name = "" if r[idx["PORT_NAME"]] is None else str(r[idx["PORT_NAME"]]).strip()
            is_sum, sum_type, ent_type, ref_status = classify_port_entity(port, raw_name, port_overrides)
            if raw_name:
                port_name, name_src = raw_name, "source"
            elif port in port_overrides:
                port_name, name_src = port_overrides[port], "verified_schedule_d_override"
            else:
                port_name, name_src = "", "missing_unresolved"
            ym, pdate = parse_year_month(r[idx["time"]])
            gen_val, _ = parse_numeric(r[idx["GEN_VAL_MO"]])
            ves_wgt, _ = parse_numeric(r[idx["VES_WGT_MO"]])
            air_wgt, _ = parse_numeric(r[idx["AIR_WGT_MO"]])
            rows.append({
                "hs6_code": str(r[idx["I_COMMODITY"]]).strip(),
                "port_code": port,
                "port_name": port_name,
                "port_name_source": name_src,
                "is_summary_row": is_sum,
                "summary_type": sum_type,
                "entity_type": ent_type,
                "reference_status": ref_status,
                "year_month": ym,
                "period_start_date": pdate,
                "gen_val_mo": gen_val,
                "ves_wgt_mo_kg": ves_wgt,
                "air_wgt_mo_kg": air_wgt,
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
    schema = pa.schema([
        ("hs6_code", pa.string()), ("port_code", pa.string()),
        ("port_name", pa.string()), ("port_name_source", pa.string()),
        ("is_summary_row", pa.bool_()), ("summary_type", pa.string()),
        ("entity_type", pa.string()), ("reference_status", pa.string()),
        ("year_month", pa.string()), ("period_start_date", pa.date32()),
        ("gen_val_mo", pa.float64()), ("ves_wgt_mo_kg", pa.float64()), ("air_wgt_mo_kg", pa.float64()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def _build_state_imports_hs6(repo_path: Path, files: List[str]) -> pa.Table:
    rows = []
    for rel in sorted(files):
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        for r in parsed.rows:
            state = str(r[idx["STATE"]]).strip()
            is_sum, sum_type = classify_state_summary(state)
            ym, pdate = parse_year_month(r[idx["time"]])
            gen_val, _ = parse_numeric(r[idx["GEN_VAL_MO"]])
            con_val, _ = parse_numeric(r[idx["CON_VAL_MO"]])
            ves_wgt, _ = parse_numeric(r[idx["VES_WGT_MO"]])
            air_wgt, _ = parse_numeric(r[idx["AIR_WGT_MO"]])
            rows.append({
                "hs6_code": str(r[idx["I_COMMODITY"]]).strip(),
                "state_code": state,
                "is_summary_row": is_sum,
                "summary_type": sum_type,
                "year_month": ym,
                "period_start_date": pdate,
                "gen_val_mo": gen_val,
                "con_val_mo": con_val,
                "ves_wgt_mo_kg": ves_wgt,
                "air_wgt_mo_kg": air_wgt,
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
    schema = pa.schema([
        ("hs6_code", pa.string()), ("state_code", pa.string()),
        ("is_summary_row", pa.bool_()), ("summary_type", pa.string()),
        ("year_month", pa.string()), ("period_start_date", pa.date32()),
        ("gen_val_mo", pa.float64()), ("con_val_mo", pa.float64()),
        ("ves_wgt_mo_kg", pa.float64()), ("air_wgt_mo_kg", pa.float64()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def _build_manufacturing_long(repo_path: Path, files: List[str]) -> pa.Table:
    """Normalize AIES/ASM annual surveys into a tidy long table preserving vintage & year provenance."""
    rows = []
    for rel in sorted(files):
        fn = rel.rsplit("/", 1)[-1]
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        code_col = next((c for c in ("NAICS2017", "NAICS2022", "NAICS", "PSCODE") if c in idx), None)
        label_col = next((c for c in ("NAICS2017_LABEL", "NAICS_TTL", "PSCODE_TTL") if c in idx), None)
        naics_vintage = "2017" if "NAICS2017" in idx else ("2022" if "NAICS2022" in idx else ("PSCODE" if "PSCODE" in idx else "unspecified"))
        metric_cols = [c for c in parsed.headers if c not in (code_col, label_col, "YEAR", "us")]

        for r in parsed.rows:
            if "YEAR" in idx and r[idx["YEAR"]] is not None:
                year, yr_src = validate_year(r[idx["YEAR"]]), "source_column"
            else:
                year, yr_src = infer_year_from_filename(fn)
            cls_code = str(r[idx[code_col]]).strip() if code_col else ""
            cls_label = str(r[idx[label_col]]).strip() if label_col and r[idx[label_col]] is not None else ""
            for mc in metric_cols:
                raw_val = None if r[idx[mc]] is None else str(r[idx[mc]])
                num_val, flag = parse_numeric_safe(raw_val)
                rows.append({
                    "survey_dataset": fn.removesuffix(".json"),
                    "frequency": "annual",
                    "classification_vintage": naics_vintage,
                    "classification_code": cls_code,
                    "classification_label": cls_label,
                    "year": year,
                    "year_source": yr_src,
                    "metric_name": mc,
                    "metric_value": num_val,
                    "value_status": flag,
                    "raw_value": "" if raw_val is None else raw_val,
                    "source_file": rel,
                    "transform_version": TRANSFORM_VERSION,
                    "schema_version": SCHEMA_VERSION,
                })
    schema = pa.schema([
        ("survey_dataset", pa.string()), ("frequency", pa.string()),
        ("classification_vintage", pa.string()), ("classification_code", pa.string()),
        ("classification_label", pa.string()), ("year", pa.int32()), ("year_source", pa.string()),
        ("metric_name", pa.string()), ("metric_value", pa.float64()),
        ("value_status", pa.string()), ("raw_value", pa.string()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def _build_economic_census(repo_path: Path, files: List[str]) -> pa.Table:
    rows = []
    for rel in sorted(files):
        fn = rel.rsplit("/", 1)[-1]
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        vintage = "2017" if "2017" in fn else ("2022" if "2022" in fn else "unknown")
        naics_col = f"NAICS{vintage}" if f"NAICS{vintage}" in idx else "NAICS2017"
        napcs_col = f"NAPCS{vintage}" if f"NAPCS{vintage}" in idx else "NAPCS2017"
        naics_lbl_col = f"{naics_col}_LABEL" if f"{naics_col}_LABEL" in idx else None
        napcs_lbl_col = f"{napcs_col}_LABEL" if f"{napcs_col}_LABEL" in idx else None
        year_val, yr_src = infer_year_from_filename(fn)

        for r in parsed.rows:
            dol_val, dol_flag = parse_numeric_safe(r[idx["NAPCSDOL"]]) if "NAPCSDOL" in idx else (None, "null")
            qshp_val, qshp_flag = parse_numeric_safe(r[idx["NAPCSQSHP"]]) if "NAPCSQSHP" in idx else (None, "null")
            rows.append({
                "census_year": year_val,
                "year_source": yr_src,
                "frequency": "five_year_census",
                "classification_vintage": vintage,
                "naics_code": str(r[idx[naics_col]]).strip() if naics_col in idx else "",
                "naics_label": str(r[idx[naics_lbl_col]]).strip() if naics_lbl_col and r[idx[naics_lbl_col]] is not None else "",
                "napcs_code": str(r[idx[napcs_col]]).strip() if napcs_col in idx else "",
                "napcs_label": str(r[idx[napcs_lbl_col]]).strip() if napcs_lbl_col and r[idx[napcs_lbl_col]] is not None else "",
                "napcs_dol": dol_val,
                "napcs_dol_status": dol_flag,
                "napcs_qshp": qshp_val,
                "napcs_qshp_status": qshp_flag,
                "units_raw": str(r[idx["UNITS"]]).strip() if "UNITS" in idx and r[idx["UNITS"]] is not None else "",
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
    schema = pa.schema([
        ("census_year", pa.int32()), ("year_source", pa.string()), ("frequency", pa.string()),
        ("classification_vintage", pa.string()),
        ("naics_code", pa.string()), ("naics_label", pa.string()),
        ("napcs_code", pa.string()), ("napcs_label", pa.string()),
        ("napcs_dol", pa.float64()), ("napcs_dol_status", pa.string()),
        ("napcs_qshp", pa.float64()), ("napcs_qshp_status", pa.string()),
        ("units_raw", pa.string()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def _build_wholesale_mwts(repo_path: Path, files: List[str]) -> pa.Table:
    rows = []
    for rel in sorted(files):
        parsed = parse_census_aoa_file(repo_path / rel, rel)
        idx = {c: i for i, c in enumerate(parsed.headers)}
        for r in parsed.rows:
            ym, pdate = parse_year_month(r[idx["time"]])
            raw_val = None if r[idx["cell_value"]] is None else str(r[idx["cell_value"]])
            num_val, flag = parse_numeric_safe(raw_val)
            rows.append({
                "category_code": str(r[idx["category_code"]]).strip(),
                "data_type_code": str(r[idx["data_type_code"]]).strip(),
                "seasonally_adj": str(r[idx["seasonally_adj"]]).strip(),
                "time_slot_id": str(r[idx["time_slot_id"]]).strip(),
                "year_month": ym,
                "period_start_date": pdate,
                "cell_value": num_val,
                "value_status": flag,
                "raw_value": "" if raw_val is None else raw_val,
                "source_file": rel,
                "transform_version": TRANSFORM_VERSION,
                "schema_version": SCHEMA_VERSION,
            })
    schema = pa.schema([
        ("category_code", pa.string()), ("data_type_code", pa.string()),
        ("seasonally_adj", pa.string()), ("time_slot_id", pa.string()),
        ("year_month", pa.string()), ("period_start_date", pa.date32()),
        ("cell_value", pa.float64()), ("value_status", pa.string()), ("raw_value", pa.string()),
        ("source_file", pa.string()), ("transform_version", pa.string()), ("schema_version", pa.string()),
    ])
    return pa.Table.from_pylist(rows, schema=schema)


def run_canonical_transforms(
    repo_dir: str | Path,
    dry_run: bool = False,
    only_families: List[str] | None = None,
) -> dict:
    """Transform canonical dataset families into data/processed/ Parquet outputs."""
    repo_path = Path(repo_dir)
    records = inventory_git_tracked(repo_path)
    sha_map = {r.rel_path: r.sha256 for r in records}
    git_head_commit_date = _git_snapshot_date(repo_path)
    processing_date_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    port_overrides = load_port_overrides(repo_path)
    grouping_ref = load_country_grouping_reference(repo_path)

    groups: Dict[str, List[str]] = {
        "imports_hs10": [],
        "exports_hs10": [],
        "country_imports_hs10": [],
        "port_imports_hs6": [],
        "state_imports_hs6": [],
        "manufacturing": [],
        "economic_census": [],
        "wholesale": [],
    }
    for rec in records:
        role = classify_canonical_role(rec.rel_path)
        if role == "canonical_trade_imports_hs10":
            groups["imports_hs10"].append(rec.rel_path)
        elif role == "canonical_trade_exports_hs10":
            groups["exports_hs10"].append(rec.rel_path)
        elif role == "canonical_trade_country_hs10":
            groups["country_imports_hs10"].append(rec.rel_path)
        elif role == "canonical_trade_port_hs6":
            groups["port_imports_hs6"].append(rec.rel_path)
        elif role == "canonical_trade_state_hs6":
            groups["state_imports_hs6"].append(rec.rel_path)
        elif role == "canonical_census_market_proxy":
            fn = rec.filename
            if fn.startswith("mwts_"):
                groups["wholesale"].append(rec.rel_path)
            elif fn.startswith("ecn"):
                groups["economic_census"].append(rec.rel_path)
            else:
                groups["manufacturing"].append(rec.rel_path)

    builders = {
        "imports_hs10": (lambda f: _build_imports_hs10(repo_path, f), ["hs10_code", "year_month"]),
        "exports_hs10": (lambda f: _build_exports_hs10(repo_path, f), ["hs10_code", "year_month"]),
        "country_imports_hs10": (lambda f: _build_country_imports_hs10(repo_path, f, grouping_ref), ["hs10_code", "year_month", "cty_code"]),
        "port_imports_hs6": (lambda f: _build_port_imports_hs6(repo_path, f, port_overrides), ["hs6_code", "year_month", "port_code"]),
        "state_imports_hs6": (lambda f: _build_state_imports_hs6(repo_path, f), ["hs6_code", "year_month", "state_code"]),
        "manufacturing": (lambda f: _build_manufacturing_long(repo_path, f), ["survey_dataset", "year", "classification_code", "metric_name"]),
        "economic_census": (lambda f: _build_economic_census(repo_path, f), ["census_year", "source_file", "naics_code", "napcs_code"]),
        "wholesale": (lambda f: _build_wholesale_mwts(repo_path, f), ["category_code", "data_type_code", "seasonally_adj", "year_month"]),
    }

    target_families = set(only_families) if only_families else set(builders.keys())
    summary: Dict[str, dict] = {}
    for family, (builder, sort_keys) in builders.items():
        if family not in target_families:
            continue
        files = groups[family]
        table = builder(files)
        out_path = repo_path / OUTPUT_DIRS[family] / "data.parquet"
        if not dry_run:
            written = write_parquet_atomic(
                table,
                target_dir=repo_path / OUTPUT_DIRS[family],
                filename="data.parquet",
                sort_keys=sort_keys,
                metadata=_provenance_meta(family, files, sha_map, git_head_commit_date, processing_date_utc),
            )
            size_bytes = written.stat().st_size
        else:
            size_bytes = 0
        summary[family] = {
            "source_file_count": len(files),
            "output_row_count": table.num_rows,
            "output_col_count": table.num_columns,
            "columns": table.column_names,
            "output_path": out_path.relative_to(repo_path).as_posix(),
            "output_size_bytes": size_bytes,
            "dry_run": dry_run,
        }

    if not dry_run:
        manifest_path = repo_path / SOURCE_MANIFEST_REL_PATH
        manifest_families: Dict[str, dict] = {}
        for fam in sorted(builders.keys()):
            fam_files = sorted(groups[fam])
            entries = [{"rel_path": rel, "sha256": sha_map.get(rel, "")} for rel in fam_files]
            manifest_families[fam] = {
                "source_file_count": len(entries),
                "manifest_sha256": _source_manifest_sha256(fam_files, sha_map),
                "files": entries,
            }
        manifest_doc = {
            "manifest_version": "1.0.0",
            "canonicalization": "sha256 of UTF-8 concatenated lines '{rel_path}:{sha256}\\n' sorted ascending by rel_path",
            "transform_version": TRANSFORM_VERSION,
            "schema_version": SCHEMA_VERSION,
            "source_snapshot_date": "unknown",
            "source_snapshot_date_source": "census_extraction_date_not_recorded",
            "git_head_commit_date": git_head_commit_date,
            "processing_snapshot_date": processing_date_utc,
            "processing_snapshot_date_source": "pipeline_run_date_utc",
            "families": manifest_families,
        }
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest_doc, indent=2), encoding="utf-8")

    return summary
