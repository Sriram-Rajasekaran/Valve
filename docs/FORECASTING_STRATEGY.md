# Forecasting & Modeling Strategy

**Reference Baseline:** `Sriram-Rajasekaran/Project-2` (conceptual & dashboard reference only — Project-2 remains completely separate and unmodified)

---

## 1. Multi-Target Forecasting Principle

Rather than collapsing all datasets into a single "demand" series, the platform maintains **separate forecasting targets** matched to distinct business questions:

| Forecasting Target | Source Granularity | Potential Use |
|---|---|---|
| **HS-10 import values** | Monthly (`2010-01` to `2026-09`, 61 codes) | Product-category import market trends |
| **HS-10 export values** | Monthly (`2010-01` to `2026-09`, 53 codes) | Export market trends |
| **Country-level imports** | Monthly (`2013-01` to `2026-09`, 61 HS-10 codes × partner countries) | Country-specific sourcing trends |
| **HS-6 port imports** | Monthly (`2013-01` to `2026-09`, 6 HS-6 codes × ports) | Trade gateway and logistics trends |
| **HS-6 state imports** | Monthly (`2013-01` to `2026-09`, 6 HS-6 codes × states) | Geographical trade distribution |
| **NAICS 33291 manufacturing indicators** | Annual (`2002`–`2024`, harmonized after concordance/lag audit) | Valve manufacturing market context |
| **NAICS 4237 / 4238 wholesale indicators** | Monthly (`1992-01` to `2026-09`) | Wholesale market context |

*Which covariates genuinely improve accuracy will be validated empirically through rolling-origin backtesting—no indicator is assumed helpful a priori.*

---

## 2. Model Comparison Framework (Model A / B / C)

| Model | Configuration | Description |
|---|---|---|
| **Model A** | Chronos-2 target-only baseline | Univariate probabilistic forecast using only the historical target series. |
| **Model B** | Chronos-2 + validated historical market covariates | Adds past-only covariates (e.g., macro/trade/wholesale indicators) available at forecast origin `t`. |
| **Model C** | Model B + known-future event covariates | Adds event features that are legitimately known at origin `t` or explicitly supplied as user-defined scenario inputs. |

**Important Discipline:**
- Do **not** assume Model C always outperforms Model B, or Model B always outperforms Model A.
- Conditional scenario outputs illustrate **model-implied associations**, not proven causal effects.

---

## 3. Event Taxonomy & Leakage Prevention

Every event covariate must carry an explicit knowledge-status tag:
1. **Historical observed events:** Past events fully observed before forecast origin `t`.
2. **Events known at a forecast origin:** Policies or announcements publicly known on or before `t` (with effective dates in the future).
3. **Future announced events:** Confirmed upcoming changes (e.g., scheduled tariff phase-ins) for live forecasting.
4. **Hypothetical user-defined scenarios:** "What-if" shocks supplied by planners in the Scenario Engine (never used in historical backtesting).

**Strict Anti-Leakage Rules:**
- Never feed future realized trade values, revised macro figures unavailable at origin `t`, or post-hoc event labels into historical backtests.
- Account for **U.S. Census publication lags** when aligning target dates and covariate cutoff dates.
- Where historical vintage archives (e.g., ALFRED) are unavailable, explicitly flag backtest results as *pseudo-out-of-sample on revised series*.

---

## 4. Evaluation Metrics & Backtesting Design

Use **rolling-origin backtesting** across multiple forecast origins, horizons (e.g., `h = 1, 3, 6, 12` months for monthly series), and target groups:

- **Point forecast accuracy:** MAE, RMSE, WAPE / sMAPE (avoid plain MAPE on zero-value trade rows).
- **Probabilistic accuracy:** Pinball / quantile loss (CRPS approximation across evaluated quantiles).
- **Prediction interval coverage:** Empirical coverage vs. nominal level (e.g., 80% PI covering ~80% of actuals).
- **Forecast uncertainty:** Mean prediction interval width (`q90 - q10`), comparing baseline vs. event-conditioned runs.
- **Segmented reporting:** Break down results separately by horizon, HS-6/HS-10 category, unit (`NO` vs. `KG`), and country/port/state slice.
