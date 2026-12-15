"""Phase 3A unit & integration tests (synthetic fixtures + read-only repo checks)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from src.market_intelligence.events.registry import REQUIRED_EVENT_FIELDS, build_historical_event_registry
from src.market_intelligence.indicators.registry import build_indicator_registry
from src.market_intelligence.industry_mapping.mapper import build_industry_mapping
from src.market_intelligence.product_mapping.mapper import ALLOWED_CONFIDENCE, build_product_family_mapping
from src.market_intelligence.relationships.correlation import (
    compute_lagged_correlation,
    compute_rolling_correlation,
)
from src.market_intelligence.relationships.event_windows import compute_event_window_summary
from src.market_intelligence.trade_analysis.concentration import compute_concentration_metrics
from src.market_intelligence.trade_analysis.transformations import (
    compute_effective_duty_rate,
    compute_mom_change,
    compute_yoy_change,
)
from src.market_intelligence.validation.evidence_gate import evaluate_evidence_gate
from src.market_intelligence.validation.leakage import (
    is_event_known_at_origin,
    is_period_available_at_origin,
    vintage_disclosure,
)


def test_effective_duty_rate_and_invalid_denominators() -> None:
    rate, reason = compute_effective_duty_rate(15.0, 300.0)
    assert reason == "ok" and pytest.approx(rate) == 0.05
    assert compute_effective_duty_rate(10.0, 0.0) == (None, "zero_or_nonpositive_denominator")
    assert compute_effective_duty_rate(10.0, None) == (None, "missing_denominator")
    assert compute_effective_duty_rate(None, 100.0) == (None, "missing_numerator")


def test_mom_and_yoy_handle_zeros() -> None:
    s = pd.Series([0.0, 100.0, 120.0])
    mom = compute_mom_change(s)
    assert pd.isna(mom.iloc[0])
    assert pd.isna(mom.iloc[1])  # prior was 0
    assert pytest.approx(mom.iloc[2]) == 0.2

    yoy = compute_yoy_change(pd.Series([100.0] * 12 + [125.0]), periods=12)
    assert pytest.approx(yoy.iloc[12]) == 0.25


def test_concentration_excludes_summary_and_groups() -> None:
    df = pd.DataFrame([
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "-", "is_summary_row": True, "entity_type": "world_total", "gen_val_mo": 100.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "0026", "is_summary_row": True, "entity_type": "country_group", "gen_val_mo": 90.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "5700", "is_summary_row": False, "entity_type": "individual_country", "gen_val_mo": 60.0},
        {"hs10_code": "8481100020", "year_month": "2024-01", "cty_code": "4280", "is_summary_row": False, "entity_type": "individual_country", "gen_val_mo": 40.0},
    ])
    res = compute_concentration_metrics(df, ["hs10_code", "year_month"])
    assert len(res) == 1
    assert res.loc[0, "status"] == "ok"
    assert res.loc[0, "total_individual_value"] == 100.0
    assert pytest.approx(res.loc[0, "hhi"]) == 0.52  # 0.6^2 + 0.4^2
    assert pytest.approx(res.loc[0, "top1_share"]) == 0.6
    assert pytest.approx(res.loc[0, "top3_share"]) == 1.0


def test_product_and_industry_mapping_policies() -> None:
    pm = build_product_family_mapping()
    by_code = {r["source_code"]: r for r in pm["records"]}
    assert all(r["confidence_level"] in ALLOWED_CONFIDENCE for r in pm["records"])
    assert by_code["848180"]["confidence_level"] == "Unmapped"
    assert by_code["848190"]["confidence_level"] == "Unmapped"
    assert by_code["848130"]["target_family"] == "Check"
    assert by_code["848140"]["target_family"] == "Safety"
    assert by_code["848110"]["target_family"] == "Control"

    im = build_industry_mapping()
    assert len(im["records"]) == 6
    assert all("does NOT identify the actual end customer" in r["limitations"] for r in im["records"])


def test_indicator_registry_marks_external_as_not_retrieved() -> None:
    reg = build_indicator_registry()
    ext = [i for i in reg["indicators"] if i["indicator_id"].startswith("EXT_")]
    assert len(ext) >= 1
    assert all(i["availability_status"] == "external_candidate_not_retrieved" for i in ext)


def test_event_registry_schema_and_pending_items() -> None:
    reg = build_historical_event_registry()
    for ev in reg["events"]:
        assert all(k in ev for k in REQUIRED_EVENT_FIELDS)
    by_id = {e["event_id"]: e for e in reg["events"]}
    assert by_id["EVT-2018-SEC301-L1"]["announcement_date"] == "2018-06-15"
    assert by_id["EVT-2018-SEC301-L1"]["effective_date"] == "2018-07-06"
    assert by_id["EVT-2018-SEC301-L3"]["validation_status"] == "pending_verification"


def test_lagged_and_rolling_correlation_and_stationarity_flag() -> None:
    rng = np.random.default_rng(42)
    x = pd.Series(rng.normal(0, 1, 60))
    y = x.shift(2).fillna(0) + rng.normal(0, 0.1, 60)

    good = compute_lagged_correlation(x, y, lag=2, min_samples=36, transformation="yoy_pct")
    assert good["status"] == "ok"
    assert good["pearson_r"] is not None and good["pearson_r"] > 0.9
    assert good["causal_claim"] is False

    raw = compute_lagged_correlation(x, y, lag=2, min_samples=36, transformation="raw_level")
    assert raw["stationary_warning"] is True
    assert raw["status"] == "review_non_stationary"

    short = compute_lagged_correlation(x.iloc[:10], y.iloc[:10], lag=1, min_samples=36)
    assert short["status"] == "insufficient_sample"

    roll = compute_rolling_correlation(x.shift(2), y, window=24)
    assert roll["periods"] > 0 and roll["mean_r"] > 0.9


def test_event_window_and_leakage_controls() -> None:
    df = pd.DataFrame({
        "period": pd.period_range("2020-01", periods=18, freq="M").strftime("%Y-%m"),
        "val": [100.0] * 6 + [120.0] * 6 + [120.0] * 6,
    })
    win = compute_event_window_summary(df, "period", "val", "2020-07", pre_months=6, post_months=6)
    assert pytest.approx(win["pct_change_vs_pre"]) == 0.2
    assert win["causal_claim"] is False

    assert is_event_known_at_origin("2018-06-15", "2018-06-14") is False
    assert is_event_known_at_origin("2018-06-15", "2018-06-15") is True
    assert is_event_known_at_origin(None, "2018-07-06") is False

    assert is_period_available_at_origin("2024-01-31", "2024-02-15", publication_delay_days=42) is False
    assert is_period_available_at_origin("2024-01-31", "2024-03-20", publication_delay_days=42) is True
    assert vintage_disclosure()["real_time_leakage_free_backtest_supported"] is False


def test_evidence_gate() -> None:
    ok = evaluate_evidence_gate(sample_size=48, lag_respects_pub_delay=True, stationary_transform_used=True, sign_flips=1)
    assert ok["gate_status"] == "CANDIDATE_PASS" and ok["auto_promote_to_forecasting"] is False
    bad = evaluate_evidence_gate(sample_size=20, lag_respects_pub_delay=False, stationary_transform_used=True, sign_flips=5)
    assert bad["gate_status"] == "REVIEW_REQUIRED"


def test_generated_phase3a_outputs_and_provenance() -> None:
    repo = Path(__file__).resolve().parents[1]
    out_dir = repo / "Data" / "market_intelligence"
    for name in [
        "market_indicator_registry.json",
        "product_family_mapping.json",
        "industry_mapping.json",
        "historical_event_registry.json",
        "market_activity.parquet",
        "relationship_validation.parquet",
        "validation_report.json",
    ]:
        assert (out_dir / name).exists(), f"Missing output {name}"

    schema = pq.read_schema(out_dir / "market_activity.parquet")
    meta = {k.decode(): v.decode() for k, v in (schema.metadata or {}).items() if k != b"ARROW:schema"}
    assert meta["dataset_family"] == "market_activity"
    assert meta["vintage_status"] == "single_snapshot_revised_no_alfred"
    assert len(meta["phase2_source_manifest_sha256"]) == 64

    # Verify PORT 1791 caveat preserved in market_activity limitations
    act = pq.read_table(out_dir / "market_activity.parquet", columns=["source_dataset", "limitations"]).to_pandas()
    port_rows = act[act["source_dataset"] == "port_imports_hs6"]
    assert len(port_rows) > 0
    assert port_rows["limitations"].str.contains("1791").all()
