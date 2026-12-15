"""Phase 2 Data Engineering Pipeline CLI."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.data.reconciliation.reconciler import run_reconciliation
from src.data.reference.registry import summarize_reference_coverage
from src.data.transformations.pipeline_transform import (
    SCHEMA_VERSION,
    TRANSFORM_VERSION,
    VINTAGE_STATUS,
    run_canonical_transforms,
)
from src.data.validation.quality_report import build_quality_report


def _git_info(repo_path: Path) -> dict:
    try:
        branch = subprocess.check_output(
            ["git", "-C", str(repo_path), "branch", "--show-current"], text=True
        ).strip()
        commit = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "HEAD"], text=True
        ).strip()
        return {"branch": branch, "commit": commit}
    except Exception:
        return {"branch": "unknown", "commit": "unknown"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Valve Phase 2 Canonical Data Engineering Pipeline")
    parser.add_argument("--repo", default=".", help="Path to Valve repository root")
    parser.add_argument("--validate", action="store_true", help="Run read-only raw data validation")
    parser.add_argument("--transform", action="store_true", help="Transform canonical JSONs to Parquet")
    parser.add_argument("--reconcile", action="store_true", help="Reconcile Parquet outputs against rules")
    parser.add_argument("--report", action="store_true", help="Write JSON reports to reports/")
    parser.add_argument("--dry-run", action="store_true", help="Run transforms without writing Parquet files")
    parser.add_argument("--only", nargs="*", default=None, help="Optional list of dataset families to transform")
    args = parser.parse_args()

    repo_path = Path(args.repo).resolve()
    reports_dir = repo_path / "reports"
    run_ts = datetime.now(timezone.utc).isoformat()
    git_meta = _git_info(repo_path)
    meta = {
        "run_timestamp_utc": run_ts,
        "git": git_meta,
        "transform_version": TRANSFORM_VERSION,
        "schema_version": SCHEMA_VERSION,
        "vintage_status": VINTAGE_STATUS,
    }

    if not any((args.validate, args.transform, args.reconcile, args.report)):
        args.validate = True
        args.dry_run = True

    exit_code = 0
    quality_res = None
    transform_res = None
    reconcile_res = None
    ref_res = summarize_reference_coverage(repo_path)

    if args.validate or args.report:
        quality_res = build_quality_report(repo_path)
        quality_res["pipeline_metadata"] = meta

    if args.transform:
        transform_res = run_canonical_transforms(repo_path, dry_run=args.dry_run, only_families=args.only)

    if args.reconcile:
        reconcile_res = run_reconciliation(repo_path)
        reconcile_res["pipeline_metadata"] = meta
        if reconcile_res["overall_status"] == "FAILED":
            exit_code = 1

    if args.report:
        reports_dir.mkdir(parents=True, exist_ok=True)
        if quality_res is not None:
            quality_res["transform_summary"] = transform_res
            quality_res["reference_pending"] = ref_res["pending_references"]
            (reports_dir / "phase2_data_quality_report.json").write_text(
                json.dumps(quality_res, indent=2), encoding="utf-8"
            )
        if reconcile_res is not None:
            (reports_dir / "phase2_reconciliation_report.json").write_text(
                json.dumps(reconcile_res, indent=2), encoding="utf-8"
            )
        ref_out = {"pipeline_metadata": meta, **ref_res}
        (reports_dir / "phase2_reference_coverage_report.json").write_text(
            json.dumps(ref_out, indent=2), encoding="utf-8"
        )

    print(json.dumps({
        "status": "ok" if exit_code == 0 else "failed",
        "dry_run": args.dry_run,
        "validated": quality_res is not None,
        "transformed_families": list(transform_res.keys()) if transform_res else [],
        "reconciliation_status": reconcile_res["overall_status"] if reconcile_res else None,
        "pending_references": len(ref_res["pending_references"]),
    }, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
