# Phase 3 Readiness Assessment

**Repository:** `Sriram-Rajasekaran/Valve`  
**Branch:** `feature/enterprise-data-foundation`  
**Baseline Commit:** `471822e8f5b0a8b45f964ea040d4f7092e709c6f`  
**Assessment Date:** `2026-12-15`

---

## 1. Existing Repository Capabilities (Ready to Reuse)
- **8 validated, typed Parquet tables** (`Data/processed/`) with embedded provenance & persisted `source_manifest.json`.
- **Exact key-level reconciliation** (`0.0` diff across all `10,065` country, `990` port, `990` state, and `10,065` import-vs-world keys).
- **Explicit entity classification** separating `1` world total, `13` country groups, `7` regional aggregates, `215` individual countries (`4000` = Iceland), `PORT = '-'`, and `STATE = '-'`.
- **Atomic deterministic Parquet writer** (`src/data/transformations/parquet_writer.py`) and **exact many-to-many concordance helpers** (`src/data/reference/registry.py`).
- **34 passing portable tests** and clean `.gitignore` hygiene.

## 2. Missing Capabilities (To Build in Phase 3)
- `src/market_intelligence/` analytical package (trend aggregations, HHI/concentration, YoY/MoM transforms, effective duty-rate metrics).
- Machine-readable registries under `Data/market_intelligence/`: indicator registry, product-family mapping, industry mapping, historical event registry.
- Reusable relationship-validation & event-window analysis utilities with leakage-aware lag alignment.
- External macro indicator ingestion adapters (optional, Phase 3C).

## 3. Data Gaps & Pending Official References
1. **8 pending Phase 2 official references:** `hs10_hs6_descriptions` (blocks `848180` Gate/Ball/Butterfly mapping!), `port_1791_schedule_d` (`258` rows, `$109.3M`), `schedule_d_full_ports`, `state_code_lookup`, `mwts_data_type_codes`, `concordance_hts_schedule_b`, `concordance_hs_naics`, `concordance_naics_2017_2022`.
2. **No historical vintage archive (ALFRED):** Current Census files are a single revised snapshot through `2026-09` (`source_snapshot_date = "unknown"`).
3. **No internal company/ERP data:** All datasets measure public macro/trade flows, not actual manufacturer demand.

## 4. External Dependencies
- USITC HTS Search (`hts.usitc.gov`) & Census Schedule B for 10-digit valve descriptions (`848180*`).
- USTR / Federal Register / CBP for verified Section 301/232 tariff event dates & scope.
- FRED / BLS / EIA APIs if Phase 3C external macro series are approved.

## 5. Technical Risks & Mitigations
| Risk | Severity | Mitigation |
|---|---|---|
| Misclassifying `848180` (35 mixed codes) as a single valve family | **HIGH** | Keep `Unmapped` until official 10-digit USITC text is archived. |
| Spurious correlations on trending nominal USD series | **HIGH** | Require stationary transforms (YoY/MoM/diff) & rolling stability checks. |
| Claiming causality from co-occurring tariffs & trade moves | **HIGH** | Enforce 5-layer epistemic separation in event & validation schemas. |
| Look-ahead bias from revised single snapshot | **MEDIUM** | Apply publication lags & label all outputs `single_snapshot_revised_no_alfred`. |
| Mixing `NO`/`KG` units or leaking summary rows | **MEDIUM** | Reuse Phase 2 `is_summary_row == False` & `unit_qy1` guards. |

## 6. Recommended Implementation Sequence
1. **Phase 3A (First Milestone — Uses Existing Data + Official Event Citations):**
   - Build `src/market_intelligence/trade_analysis/` → `market_activity.parquet` (monthly trends, YoY/MoM, effective duty rates, country HHI/top-N concentration, port/state shares — preserving `PORT=1791` caveat).
   - Persist `market_indicator_registry.json` covering all existing indicators + external candidates.
   - Build `product_family_mapping.json` & `industry_mapping.json` schemas (HS-6 verified candidates; `848180*` explicitly `Unmapped` pending USITC download).
   - Build `historical_event_registry.json` schema + small set of verified federal trade-policy events (with official Federal Register / USTR URLs).
   - Build reusable `relationships/` & `validation/` modules with unit tests (synthetic fixtures + leakage checks).
2. **Phase 3B:** Retrieve official USITC HTS-10 text, concordances, MWTS dictionary, and archival `PORT = '1791'` verification.
3. **Phase 3C:** Retrieve approved external macro indicators (FRED/BLS/EIA) prioritizing series with ALFRED vintages.
4. **Phase 4 (Separate Approval):** Multi-target Chronos-2 / baseline forecasting, rolling-origin backtesting, scenario engine, and dashboard (using `Project-2` as UI reference).
