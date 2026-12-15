# Relationship Validation Strategy

**Date:** `2026-12-15`  
**Status:** Design Specification (No forecasting models trained in Phase 3)

---

## 1. Objective

Establish disciplined, **leakage-free statistical gates** to test whether candidate market indicators and historical events show measurable, stable associations with industrial valve market activity (`imports_hs10`, `exports_hs10`, `country_imports_hs10`, `port_imports_hs6`, `state_imports_hs6`, `manufacturing`, `wholesale`) before any feature is approved for later forecasting phases.

---

## 2. Analytical Methods

| Method | Purpose | Output Metrics |
|---|---|---|
| **Lagged Cross-Correlation** | Identify potential leading/coincident/lagged relationships (test lags `k = 0..12` months on **stationary / YoY or MoM transformed** series, not raw levels!) | Pearson & Spearman `r`, `p-value`, sample `n`, lag `k` |
| **Rolling Correlation** | Test whether an indicator relationship is **stable across regimes** (e.g., 24- or 36-month rolling window) | Mean/min/max `r`, sign-flip count |
| **Event-Window Analysis** | Compare target behavior around `announcement_date` and `effective_date` (e.g., `[-6, -1]`, `[0, +3]`, `[+4, +12]` mo) | Mean/median % change vs. pre-window, z-score |
| **Before-and-After Comparison** | Quantify level/trend shifts while flagging concurrent shocks | Pre/post mean, median, variance, duty-rate change |
| **Historical Analogue Comparison** | Compare normalized trajectories of similar past events (e.g., overlapping tariff rounds) | Indexed path (`t=0` = 100), range across analogues |
| **Structural-Break Detection** | Detect regime shifts in level/trend (e.g., CUSUM / variance shift) | Break date, magnitude, overlap with documented events |
| **Sensitivity & Confounding Checks** | Re-run with/without outlier periods (e.g., 2020 COVID shock) and check concurrent macro drivers | Sensitivity delta, partial/controlled correlation |

---

## 3. Temporal Alignment & Anti-Leakage Controls

1. **Publication-delay alignment:** For every indicator, shift availability by its realistic publication lag (e.g., Census trade ≈ `5–6` weeks after month-end). Never align month `t` trade actuals as predictors of month `t` at forecast origin `t`.
2. **Announcement vs. Effective date:** Only events with `announcement_date <= origin_date` are treated as known at origin `t`.
3. **Single-snapshot vintage limitation:** Current repository data (`single_snapshot_revised_no_alfred`) holds revised historical figures with **no ALFRED vintage archive**. All validation reports must prominently label: `vintage_status = "single_snapshot_revised_no_alfred"` and **never** claim fully leakage-free real-time backtesting.
4. **Stationarity check:** Do not report spurious correlations between two trending nominal USD series; test YoY `%`, MoM `%`, or first-differenced series alongside raw levels.
5. **Unit integrity:** Never mix `NO` and `KG` quantities when testing volume relationships.
6. **Summary-row isolation:** Always filter `is_summary_row == False` (`individual_country` / detail-only) before correlation or concentration calculations.

---

## 4. Minimum Evidence Gate (Before Feature Promotion to Phase 4)

An indicator qualifies as a **candidate forecasting feature** only when all 5 criteria pass:
1. **Economic rationale:** Clear, documented transmission mechanism to HS 8481 trade or valve manufacturing.
2. **Sample adequacy:** Sufficient non-overlapping observations (e.g., `n >= 36` monthly pairs for lagged tests).
3. **Lag validity:** Respects realistic publication lag (strictly `<=` information available at forecast origin).
4. **Stability:** Consistent sign across rolling windows (not driven by a single outlier event like 2020 Q2).
5. **Transparency:** Explicit confidence note and confounding-variable disclosure in `relationship_validation.parquet`.

*Passing these gates establishes **predictive association**, not proof of causality.*
