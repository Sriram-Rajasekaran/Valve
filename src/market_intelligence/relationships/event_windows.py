"""Event-window summary helper distinguishing announcement_date and effective_date."""

from __future__ import annotations

import pandas as pd


def compute_event_window_summary(
    df: pd.DataFrame,
    period_col: str,
    value_col: str,
    event_ym: str,
    pre_months: int = 6,
    post_months: int = 6,
) -> dict:
    """Compare pre-window and post-window means around an event YYYY-MM month."""
    work = df[[period_col, value_col]].dropna().copy()
    work["p"] = pd.PeriodIndex(work[period_col], freq="M")
    evt_p = pd.Period(event_ym, freq="M")

    pre = work[(work["p"] >= evt_p - pre_months) & (work["p"] < evt_p)][value_col]
    post = work[(work["p"] >= evt_p) & (work["p"] < evt_p + post_months)][value_col]

    pre_mean = float(pre.mean()) if len(pre) else None
    post_mean = float(post.mean()) if len(post) else None
    pct_change = None
    if pre_mean not in (None, 0.0) and post_mean is not None:
        pct_change = (post_mean - pre_mean) / abs(pre_mean)

    return {
        "event_ym": event_ym,
        "pre_months": pre_months,
        "post_months": post_months,
        "pre_n": int(len(pre)),
        "post_n": int(len(post)),
        "pre_mean": pre_mean,
        "post_mean": post_mean,
        "pct_change_vs_pre": pct_change,
        "causal_claim": False,
        "note": "Observed association around event window only; does not establish causality.",
    }
