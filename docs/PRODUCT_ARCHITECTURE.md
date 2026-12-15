# Product Architecture — Enterprise Industrial Valve Intelligence & Forecasting Platform

**Repository:** `Sriram-Rajasekaran/Valve`  
**Status:** Design Baseline (Phase 1 — Data Foundation)  
**Dashboard & Baseline Reference:** `Sriram-Rajasekaran/Project-2` (read-only reference for dashboard UX/layout and Model A/B/C comparison concepts; not modified or merged)

---

## 1. Platform Vision

The platform provides **event-aware market intelligence, probabilistic forecasting, and scenario planning** for the industrial valve market. It is designed to answer:
1. What is happening in the industrial valve market (HS 8481 trade & NAICS manufacturing/wholesale)?
2. Which countries, ports, and states are gaining or losing share?
3. How do tariffs, trade restrictions, and known macro events align with market indicators?
4. How do baseline forecasts compare with event-conditioned forecasts and hypothetical scenarios (including uncertainty/interval shifts)?
5. Which historical events serve as useful analogs, and what should planners monitor?

> [!NOTE]
> Current repository data consists strictly of **public U.S. Census Bureau market/trade data**. It must never be presented as Bray or internal company sales/demand. Future internal ERP data integrates strictly through Layer 12.

---

## 2. Architecture Diagram

```mermaid
flowchart TD
    L1["1. Raw Data Ingestion (Public Census JSONs)"] --> L2["2. Data Validation & Quality Checks"]
    L2 --> L3["3. Canonical Dataset Transformation"]
    L4["4. Reference Data & Concordances (HS, Port, State, NAICS)"] --> L3
    L3 --> L5["5. Unified Monthly Market Indicators (Parquet)"]
    L5 --> L6["6. Event Intelligence Store (Historical & Known-Future)"]
    L5 --> L7["7. Chronos-2 Multi-Target Forecasting (Model A / B / C)"]
    L6 --> L7
    L7 --> L8["8. Scenario Engine (Future Covariates & Severity)"]
    L7 --> L9["9. Rolling-Origin Backtesting & Evaluation"]
    L8 --> L10["10. Enterprise Dashboard (Project-2 UI Reference)"]
    L9 --> L10
    L5 --> L10
    L10 --> L11["11. Monitoring & Automated Reporting"]
    L12["12. Future ERP Integration Adapter (Authorized / Private Only)"] -.-> L5
```

---

## 3. Layer-by-Layer Responsibilities

| Layer | Responsibility | Inputs | Outputs | Dependencies |
|---|---|---|---|---|
| **1. Raw Data Ingestion** | Read-only recursive discovery, checksums, and immutable cataloguing of source files without modifying originals. | `Data/`, `S&PC/`, `data/`, root JSONs | File inventory, SHA/MD5 registry | None |
| **2. Data Validation & Quality Checks** | Validate JSON integrity, detect duplicate files, duplicate API headers, embedded summary/bloc rows, mixed `NO`/`KG` units, and monthly gaps. | Raw files + Inventory registry | Structured quality report JSON/CSV | Layer 1 |
| **3. Canonical Dataset Transformation** | Map duplicates to canonical sources (without deleting raw copies yet), deduplicate headers, filter totals/blocs, normalize dates, and type-cast strings to numeric/categorical schemas. | Validated canonical raw files | Clean, typed Parquet tables | Layers 2, 4 |
| **4. Reference Data & Concordances** | Manage HS-10/HS-6 descriptions, HTS↔Schedule B mapping, `PORT`/`STATE` lookups (incl. code `1791`), MWTS `data_type_code` dictionary, and HS↔NAICS concordances. | Official Census lookup tables | Versioned reference Parquet/JSON tables | External public lookups |
| **5. Unified Monthly Market Indicators** | Build target-specific monthly panels (HS-10 imports/exports, country imports, HS-6 port/state imports, NAICS `33291`/`4237`/`4238` indicators) with unit separation and lineage metadata. | Canonical Parquet + Reference tables | Modeling-ready feature & target store | Layers 3, 4 |
| **6. Event Intelligence** | Curate structured events (tariffs, trade restrictions, disruptions) distinguishing historical observed, origin-known, future announced, and hypothetical events. | Curated event logs, trade policy announcements | Point-in-time event covariate tables | Layer 5 |
| **7. Chronos-2 Forecasting** | Generate probabilistic forecasts (`q10`/`q50`/`q90` or full quantiles) for each **separate target** under Model A, Model B, and Model C. | Target panels, historical & future covariates | Probabilistic forecast tables | Layers 5, 6 |
| **8. Scenario Engine** | Apply user-defined shocks (event timing, duration, severity) via Chronos-2 future covariates to compare baseline vs. scenario trajectories and uncertainty. | Trained/configured Model C + user scenario inputs | Counterfactual/scenario forecast deltas | Layers 6, 7 |
| **9. Backtesting & Model Evaluation** | Run leak-free rolling-origin backtests comparing Model A vs. B vs. C across horizons and targets (point error, quantile loss, interval coverage, uncertainty width). | Historical target panels + point-in-time events | Evaluation scorecards & leaderboards | Layers 5, 6, 7 |
| **10. Enterprise Dashboard** | Interactive market intelligence, target comparison, forecast-vs-actual, event analog, and scenario explorer UI (**Project-2 serves as the dashboard/UI reference**). | Market indicators, forecasts, scenarios, backtests | Interactive web views | Layers 5, 7, 8, 9 |
| **11. Monitoring & Reporting** | Track data refresh freshness, schema drift, forecast error drift, publication lags, and generate periodic executive summaries. | Pipeline logs, evaluation metrics, refresh metadata | Alerts & scheduled reports | Layers 2, 9, 10 |
| **12. Future ERP Integration** | Optional, isolated adapter for authorized internal company data (SKUs, sales orders, backlog, inventory) deployed strictly in a **private** environment. | Authorized ERP exports/APIs (future) | Internal demand series aligned with market indicators | Private infrastructure & governance approval |
