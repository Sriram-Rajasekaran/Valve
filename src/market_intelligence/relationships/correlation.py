"""Lagged and rolling correlation utilities with minimum-sample and stationarity flags."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_lagged_correlation(
    x: pd.Series,
    y: pd.Series,
    lag: int = 0,
    min_samples: int = 36,
    transformation: str = "yoy_pct",
) -> dict:
    """Compute Pearson and Spearman correlation between x_{t-lag} and y_t."""
    x_shifted = x.shift(lag)
    pair = pd.concat([x_shifted.rename("x"), y.rename("y")], axis=1).dropna()
    n = int(len(pair))
    stationary_warning = transformation == "raw_level"

    if n < min_samples or pair["x"].nunique() < 2 or pair["y"].nunique() < 2:
        return {
            "lag": lag,
            "transformation": transformation,
            "sample_size": n,
            "min_samples": min_samples,
            "pearson_r": None,
            "spearman_r": None,
            "stationary_warning": stationary_warning,
            "status": "insufficient_sample" if n < min_samples else "constant_series",
            "causal_claim": False,
        }

    pearson_r = float(pair["x"].corr(pair["y"], method="pearson"))
    spearman_r = float(pair["x"].corr(pair["y"], method="spearman"))
    return {
        "lag": lag,
        "transformation": transformation,
        "sample_size": n,
        "min_samples": min_samples,
        "pearson_r": None if np.isnan(pearson_r) else pearson_r,
        "spearman_r": None if np.isnan(spearman_r) else spearman_r,
        "stationary_warning": stationary_warning,
        "status": "review_non_stationary" if stationary_warning else "ok",
        "causal_claim": False,
    }


def compute_rolling_correlation(
    x: pd.Series,
    y: pd.Series,
    window: int = 24,
) -> dict:
    """Summarize rolling Pearson correlation stability (sign flips, min/max/mean)."""
    roll = x.rolling(window=window, min_periods=window).corr(y).dropna()
    if len(roll) == 0:
        return {"window": window, "periods": 0, "mean_r": None, "min_r": None, "max_r": None, "sign_flips": 0}
    signs = np.sign(roll[roll != 0])
    flips = int((signs.diff().fillna(0) != 0).sum()) if len(signs) > 1 else 0
    return {
        "window": window,
        "periods": int(len(roll)),
        "mean_r": float(roll.mean()),
        "min_r": float(roll.min()),
        "max_r": float(roll.max()),
        "sign_flips": flips,
    }
