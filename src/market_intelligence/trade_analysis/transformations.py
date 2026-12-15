"""Time-series transformation helpers (MoM, YoY, first difference) with safe zero handling."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_mom_change(series: pd.Series) -> pd.Series:
    """Month-over-month percent change; returns NaN when prior value is 0 or missing."""
    prev = series.shift(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        pct = (series - prev) / prev.where(prev != 0, np.nan)
    return pct.replace([np.inf, -np.inf], np.nan)


def compute_yoy_change(series: pd.Series, periods: int = 12) -> pd.Series:
    """Year-over-year percent change; returns NaN when prior value is 0 or missing."""
    prev = series.shift(periods)
    with np.errstate(divide="ignore", invalid="ignore"):
        pct = (series - prev) / prev.where(prev != 0, np.nan)
    return pct.replace([np.inf, -np.inf], np.nan)


def compute_first_diff(series: pd.Series) -> pd.Series:
    """First difference (x_t - x_{t-1})."""
    return series.diff()


def compute_effective_duty_rate(cal_dut_sum: float | None, dut_val_sum: float | None) -> tuple[float | None, str]:
    """Compute effective duty rate from aggregated numerator and denominator.

    Never averages row-level rates; returns (None, reason) on missing or zero denominator.
    """
    if cal_dut_sum is None or pd.isna(cal_dut_sum):
        return None, "missing_numerator"
    if dut_val_sum is None or pd.isna(dut_val_sum):
        return None, "missing_denominator"
    if dut_val_sum <= 0:
        return None, "zero_or_nonpositive_denominator"
    return float(cal_dut_sum) / float(dut_val_sum), "ok"
