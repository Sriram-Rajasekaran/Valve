# Phase 3 — Market Intelligence & Analytical Foundations Plan

**Repository:** `Sriram-Rajasekaran/Valve`  
**Branch:** `feature/enterprise-data-foundation`  
**Baseline Commit (Phase 2):** `471822e8f5b0a8b45f964ea040d4f7092e709c6f`  
**Planning Date:** `2026-12-15`  
**Product Positioning:** *Event-Aware Market Intelligence and Demand Forecasting for Industrial Valves*  
**Status:** Planning Deliverable — **NOT yet approved for implementation**

---

## 1. Strategic Objective

Build a validated, public-data **market intelligence layer** on top of the Phase 2 enterprise data foundation (`imports_hs10`, `exports_hs10`, `country_imports_hs10`, `port_imports_hs6`, `state_imports_hs6`, `manufacturing`, `economic_census`, `wholesale`) to answer:
- What is happening in the industrial valve market?
- Which indicators and trade corridors are changing?
- Which valve product families and customer industries could be affected?
- What historical evidence supports a potential relationship?
- How should validated signals and known events later inform demand forecasting (outperforming moving-average baselines)?

> [!IMPORTANT]
> Phase 3 is **market intelligence & analytical foundations only**. It does **not** include inventory optimization, safety stock, proprietary ERP data, or forecasting model training (Chronos-2, TimesFM, LightGBM, XGBoost belong to a later, separately approved phase).

---

## 2. Five Analytical Layers

1. **Layer A — Market Intelligence:** Structured monthly/annual views of U.S. HS 8481 imports/exports, sourcing-country concentration (e.g., HHI, top-N share), port/state logistics patterns, and NAICS `33291` / `4237` / `4238` activity.
2. **Layer B — Product & Industry Mapping:** Evidence-based crosswalk linking HS 8481 and NAICS codes to 6 target valve families (*Gate, Ball, Butterfly, Control, Safety, Check*) and 6 target industries (*Oil & Gas, Refineries, Petrochemical, Power, Water Treatment, Industrial Manufacturing*) using explicit confidence tiers (`Verified`, `Strong proxy`, `Weak proxy`, `Unmapped`). See [VALVE_PRODUCT_MAPPING_STRATEGY.md](VALVE_PRODUCT_MAPPING_STRATEGY.md).
3. **Layer C — Economic & Industrial Market Indicators:** Curated, machine-readable indicator registry distinguishing observed series from derived metrics, documenting publication lags and revision policies. See [MARKET_INDICATOR_CATALOG.md](MARKET_INDICATOR_CATALOG.md).
4. **Layer D — Historical Event Intelligence:** Structured registry of tariffs (Section 232/301), trade restrictions, energy/steel/logistics shocks, and policy events separating verified facts, observed moves, hypothesized mechanisms, measured associations, and hypothetical scenarios. See [HISTORICAL_EVENT_INTELLIGENCE_PLAN.md](HISTORICAL_EVENT_INTELLIGENCE_PLAN.md).
5. **Layer E — Historical Relationship Validation:** Leakage-aware statistical framework (lagged/rolling correlations, event windows, analogue checks, structural breaks, confounding checks) establishing minimum evidence gates before any indicator becomes a forecasting feature. See [RELATIONSHIP_VALIDATION_STRATEGY.md](RELATIONSHIP_VALIDATION_STRATEGY.md).

---

## 3. Proposed Technical Architecture (Reusing Phase 2)

```text
src/market_intelligence/          # New analytical package (reuses src/data/ Parquet writer & validation)
├── indicators/                   # Registry loader & derived indicator builders
├── trade_analysis/               # Import/export, country concentration, port/state trend tables
├── product_mapping/              # Evidence-based HS-to-valve-family mapper
├── industry_mapping/             # NAICS-to-customer-industry proxy mapper
├── events/                       # Historical event registry loader & window builder
├── relationships/                # Lagged/rolling correlation & event-window checks
├── validation/                   # Leakage checks, minimum-evidence gates, quality reports
└── reporting/                    # Structured JSON/Markdown analytical summaries

Data/market_intelligence/         # Output directory (mirrors existing Windows Data/ casing)
├── market_indicator_registry.json
├── product_family_mapping.json
├── industry_mapping.json
├── historical_event_registry.json
├── market_activity.parquet
├── indicator_observations.parquet
├── event_market_windows.parquet
└── relationship_validation.parquet
```

**Reuse Policy:** Reuse `src/data/transformations/parquet_writer.py` (atomic write, embedded provenance, deterministic sort) and `src/data/reference/registry.py` (exact many-to-many concordance helpers). Do **not** duplicate Phase 2 ingestion, duplicate detection, or raw-file checksum logic.

---

## 4. Work Breakdown & Dependencies

| Increment | Scope | Data Needed | Dependencies |
|---|---|---|---|
| **Phase 3A (First Implementation Milestone)** | Market activity tables from existing 8 Parquets; machine-readable indicator registry; HS-6/HS-10 mapping schema (pending official HTS text); event registry schema + initial sourced tariff/policy events; reusable relationship-validation module | **Existing Phase 2 data** + authoritative public citations for events | None — ready after plan approval |
| **Phase 3B (External Reference & Enrichment)** | Retrieve official HS-10 descriptions (USITC), MWTS `data_type_code` dictionary, HTS↔Schedule B, HS↔NAICS, NAICS 2017↔2022, archival Schedule D `1791` | External official government downloads | Official URLs reachable & archived with retrieval dates |
| **Phase 3C (External Macro Indicators)** | Ingest selected, high-value external macro series (e.g., FRED Industrial Production, PPI Metals/Valves, WTI/Henry Hub) with point-in-time vintage tracking where ALFRED exists | External public APIs (FRED/BLS/EIA) | Indicator approval & API terms review |
| **Phase 4 (Later, Separate Approval)** | Feature selection, Chronos-2 / baseline forecasting, rolling-origin backtesting, scenario engine, dashboard | Validated Phase 3 outputs | Sign-off on Phase 3 relationship gates |

---

## 5. Acceptance Criteria

1. Zero modifications to the 281 original raw Census files or Phase 2 Parquet outputs.
2. Every indicator, mapping, and event includes explicit source URL, evidence tier, and limitations.
3. No unsupported causal claims; no forecast model training in Phase 3.
4. All outputs written atomically under `Data/market_intelligence/` with embedded provenance (matching Phase 2 conventions).
5. All Phase 2 tests (34) remain green alongside new Phase 3 unit tests.
6. Public repository safety maintained (zero secrets, ERP, customer, or proprietary data).
