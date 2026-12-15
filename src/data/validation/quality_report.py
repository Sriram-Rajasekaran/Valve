"""Structured read-only data-quality report generator."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Dict, List

from src.data.ingestion.inventory import inventory_git_tracked
from src.data.reference.canonical_sources import classify_canonical_role
from src.data.validation.continuity import check_monthly_continuity
from src.data.validation.duplicate_detector import summarize_duplicates
from src.data.validation.schema_validator import validate_json_file
from src.data.validation.summary_rows import detect_summary_rows
from src.data.validation.units import validate_units


def build_quality_report(repo_dir: str | Path) -> dict:
    """Run all read-only validation checks across tracked files in repo_dir."""
    repo_path = Path(repo_dir)
    records = inventory_git_tracked(repo_path)
    role_counts = Counter(classify_canonical_role(r.rel_path) for r in records)
    dup_summary = summarize_duplicates(records)

    invalid_json: List[dict] = []
    duplicate_header_files: List[dict] = []
    mixed_unit_files: List[str] = []
    unit_totals: Counter = Counter()
    summary_row_totals: Dict[str, Counter] = {"CTY_CODE": Counter(), "STATE": Counter()}
    non_continuous_files: List[dict] = []

    for rec in records:
        if rec.is_empty_placeholder or rec.extension != "json":
            continue
        fp = repo_path / rec.rel_path
        schema = validate_json_file(fp, rec.rel_path)
        if not schema.is_valid_json:
            invalid_json.append(schema.to_dict())
            continue
        if schema.duplicate_columns:
            duplicate_header_files.append({
                "rel_path": rec.rel_path,
                "duplicate_columns": schema.duplicate_columns,
            })
        if schema.format_type != "census_array_of_arrays":
            continue

        # Deep row checks only on canonical datasets to avoid double-counting duplicates
        role = classify_canonical_role(rec.rel_path)
        if not role.startswith("canonical_"):
            continue

        raw = json.loads(fp.read_text(encoding="utf-8"))
        header, rows = raw[0], raw[1:]

        if "time" in header:
            t_idx = header.index("time")
            cont = check_monthly_continuity(r[t_idx] for r in rows if t_idx < len(r))
            if not cont.is_continuous:
                non_continuous_files.append({"rel_path": rec.rel_path, **cont.to_dict()})

        sr = detect_summary_rows(header, rows)
        for col, counts in sr.items():
            summary_row_totals.setdefault(col, Counter()).update(counts)

        unit_res = validate_units(header, rows)
        if unit_res is not None:
            unit_totals.update(unit_res.unit_counts)
            if unit_res.is_mixed:
                mixed_unit_files.append(rec.rel_path)

    return {
        "total_tracked_files": len(records),
        "total_size_bytes": sum(r.size_bytes for r in records),
        "role_counts": dict(sorted(role_counts.items())),
        "duplicates": {
            "duplicate_group_count": dup_summary["duplicate_group_count"],
            "redundant_file_count": dup_summary["redundant_file_count"],
        },
        "invalid_json_files": invalid_json,
        "duplicate_header_file_count": len(duplicate_header_files),
        "non_continuous_canonical_files": non_continuous_files,
        "canonical_summary_row_counts": {k: dict(v) for k, v in summary_row_totals.items() if v},
        "canonical_unit_counts": dict(unit_totals),
        "canonical_mixed_unit_file_count": len(mixed_unit_files),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run read-only Valve repository data-quality report.")
    parser.add_argument("--repo", default=".", help="Path to Valve repository root")
    parser.add_argument("--out", default="", help="Optional path to write JSON report")
    args = parser.parse_args()

    report = build_quality_report(args.repo)
    rendered = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
