"""Phase 3A Market Intelligence Pipeline CLI (read-only over Phase 2 outputs)."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.data.transformations.parquet_writer import write_parquet_atomic
from src.market_intelligence.events.registry import build_historical_event_registry
from src.market_intelligence.indicators.registry import build_indicator_registry
from src.market_intelligence.industry_mapping.mapper import build_industry_mapping
from src.market_intelligence.product_mapping.mapper import build_product_family_mapping
from src.market_intelligence.relationships.correlation import (
    compute_lagged_correlation,
    compute_rolling_correlation,
)
from src.market_intelligence.relationships.event_windows import compute_event_window_summary
from src.market_intelligence.trade_analysis.activity import build_trade_activity_table
from src.market_intelligence.trade_analysis.transformations import compute_yoy_change
from src.market_intelligence.validation.evidence_gate import evaluate_evidence_gate
from src.market_intelligence.validation.leakage import vintage_disclosure

TRANSFORM_VERSION = "3.0.0-phase3a"
SCHEMA_VERSION = "1.0.0"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _build_relationship_validation_df(activity_df: pd.DataFrame, event_reg: dict) -> pd.DataFrame:
    """Run illustrative, non-causal relationship checks on HS-6 aggregated import YoY vs. duty rate."""
    imp_val = activity_df[activity_df["metric_name"] == "import_gen_val_mo"].groupby("period", as_index=False)["metric_value"].sum().sort_values("period")
    imp_val["hs8481_imp_yoy"] = compute_yoy_change(imp_val["metric_value"], 12)

    duty_df = activity_df[(activity_df["metric_name"] == "effective_duty_rate") & (activity_df["metric_value"].notna())]
    duty_mo = duty_df.groupby("period", as_index=False)["metric_value"].median().rename(columns={"metric_value": "median_duty_rate"}).sort_values("period")
    merged = imp_val.merge(duty_mo, on="period", how="inner").sort_values("period")
    merged["duty_diff"] = merged["median_duty_rate"].diff()

    rows = []
    # Lagged correlations (stationary: duty_diff vs hs8481_imp_yoy)
    for lag in (1, 2, 3, 6):
        corr = compute_lagged_correlation(merged["duty_diff"], merged["hs8481_imp_yoy"], lag=lag, min_samples=36, transformation="first_diff_vs_yoy")
        roll = compute_rolling_correlation(merged["duty_diff"].shift(lag), merged["hs8481_imp_yoy"], window=24)
        gate = evaluate_evidence_gate(
            sample_size=corr["sample_size"],
            lag_respects_pub_delay=lag >= 2,
            stationary_transform_used=not corr["stationary_warning"],
            sign_flips=roll["sign_flips"],
        )
        rows.append({
            "check_type": "lagged_correlation",
            "pair_name": f"duty_rate_diff_vs_imp_yoy_lag{lag}",
            "event_id": "",
            "lag_months": lag,
            "sample_size": corr["sample_size"],
            "pearson_r": corr["pearson_r"],
            "spearman_r": corr["spearman_r"],
            "rolling_sign_flips": roll["sign_flips"],
            "pct_change_vs_pre": None,
            "gate_status": gate["gate_status"],
            "vintage_status": "single_snapshot_revised_no_alfred",
            "causal_claim": False,
        })

    # Event-window summaries for verified events (both announcement and effective months)
    for ev in event_reg["events"]:
        if ev["validation_status"] != "fact_verified":
            continue
        for date_kind in ("announcement_date", "effective_date"):
            dt_str = ev.get(date_kind)
            if not dt_str:
                continue
            ym = dt_str[:7]
            win = compute_event_window_summary(imp_val, "period", "metric_value", ym, pre_months=6, post_months=6)
            rows.append({
                "check_type": f"event_window_{date_kind}",
                "pair_name": f"{ev['event_id']}_{date_kind}",
                "event_id": ev["event_id"],
                "lag_months": 0,
                "sample_size": win["pre_n"] + win["post_n"],
                "pearson_r": None,
                "spearman_r": None,
                "rolling_sign_flips": 0,
                "pct_change_vs_pre": win["pct_change_vs_pre"],
                "gate_status": "OBSERVED_ASSOCIATION_ONLY",
                "vintage_status": "single_snapshot_revised_no_alfred",
                "causal_claim": False,
            })

    return pd.DataFrame(rows)


def run_phase3a(repo_dir: str | Path) -> dict:
    repo = Path(repo_dir).resolve()
    out_dir = repo / "Data" / "market_intelligence"
    reports_dir = repo / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    manifest_sha = _sha256_file(repo / "Data" / "processed" / "source_manifest.json")

    meta_common = {
        "schema_version": SCHEMA_VERSION,
        "transform_version": TRANSFORM_VERSION,
        "processing_snapshot_date": run_date,
        "phase2_source_manifest_path": "Data/processed/source_manifest.json",
        "phase2_source_manifest_sha256": manifest_sha,
        "vintage_status": "single_snapshot_revised_no_alfred",
    }

    # 1. Registries (JSON)
    ind_reg = build_indicator_registry()
    prod_map = build_product_family_mapping()
    ind_map = build_industry_mapping()
    evt_reg = build_historical_event_registry()

    (out_dir / "market_indicator_registry.json").write_text(json.dumps(ind_reg, indent=2), encoding="utf-8")
    (out_dir / "product_family_mapping.json").write_text(json.dumps(prod_map, indent=2), encoding="utf-8")
    (out_dir / "industry_mapping.json").write_text(json.dumps(ind_map, indent=2), encoding="utf-8")
    (out_dir / "historical_event_registry.json").write_text(json.dumps(evt_reg, indent=2), encoding="utf-8")

    # 2. Market activity Parquet (atomic, deterministic)
    activity_df = build_trade_activity_table(repo)
    activity_table = pa.Table.from_pandas(activity_df, preserve_index=False)
    activity_fp = write_parquet_atomic(
        activity_table,
        out_dir,
        filename="market_activity.parquet",
        sort_keys=["source_dataset", "hs_code", "metric_name", "period"],
        metadata={**meta_common, "dataset_family": "market_activity"},
    )

    # 3. Relationship validation Parquet (atomic, deterministic)
    rel_df = _build_relationship_validation_df(activity_df, evt_reg)
    rel_table = pa.Table.from_pandas(rel_df, preserve_index=False)
    rel_fp = write_parquet_atomic(
        rel_table,
        out_dir,
        filename="relationship_validation.parquet",
        sort_keys=["check_type", "pair_name"],
        metadata={**meta_common, "dataset_family": "relationship_validation"},
    )

    # 4. Validation report JSON (in both Data/market_intelligence/ and reports/)
    report = {
        "pipeline": "phase3a_market_intelligence",
        "transform_version": TRANSFORM_VERSION,
        "schema_version": SCHEMA_VERSION,
        "processing_date_utc": run_date,
        "phase2_source_manifest_sha256": manifest_sha,
        "vintage_disclosure": vintage_disclosure(),
        "counts": {
            "market_activity_rows": int(len(activity_df)),
            "market_activity_metrics": sorted(activity_df["metric_name"].unique().tolist()),
            "relationship_validation_rows": int(len(rel_df)),
            "indicators": ind_reg["indicator_count"],
            "product_mapping_records": len(prod_map["records"]),
            "industry_mapping_records": len(ind_map["records"]),
            "events_total": evt_reg["event_count"],
            "events_fact_verified": sum(1 for e in evt_reg["events"] if e["validation_status"] == "fact_verified"),
        },
        "outputs": {
            "market_activity_bytes": activity_fp.stat().st_size,
            "relationship_validation_bytes": rel_fp.stat().st_size,
        },
        "limitations": [
            "Public U.S. Census data only; not company/ERP demand.",
            "Single revised snapshot (single_snapshot_revised_no_alfred).",
            "PORT=1791 remains unresolved (258 rows, blank PORT_NAME, $109.3M air-only).",
            "848180* (Gate, Ball, Butterfly) and 848190* (parts) remain Unmapped pending official HTS-10 text.",
            "No causal claims made; no forecasting models trained.",
        ],
    }
    report_txt = json.dumps(report, indent=2)
    (out_dir / "validation_report.json").write_text(report_txt, encoding="utf-8")
    (reports_dir / "phase3a_validation_report.json").write_text(report_txt, encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 3A Market Intelligence pipeline.")
    parser.add_argument("--repo", default=".", help="Path to Valve repository root")
    args = parser.parse_args()
    summary = run_phase3a(args.repo)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
