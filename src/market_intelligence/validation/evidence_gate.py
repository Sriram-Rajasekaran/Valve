"""Transparent minimum-evidence gate for candidate market indicators."""

from __future__ import annotations


def evaluate_evidence_gate(
    sample_size: int,
    lag_respects_pub_delay: bool,
    stationary_transform_used: bool,
    sign_flips: int,
    min_samples: int = 36,
    max_sign_flips: int = 2,
) -> dict:
    """Evaluate whether a statistical relationship passes Phase 3A evidence gates."""
    checks = {
        "sample_adequacy": sample_size >= min_samples,
        "publication_delay_safe": bool(lag_respects_pub_delay),
        "stationary_transform": bool(stationary_transform_used),
        "rolling_stability": sign_flips <= max_sign_flips,
    }
    passed = all(checks.values())
    return {
        "gate_status": "CANDIDATE_PASS" if passed else "REVIEW_REQUIRED",
        "checks": checks,
        "auto_promote_to_forecasting": False,
        "causal_claim": False,
    }
