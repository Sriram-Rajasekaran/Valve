# Data Engineering Plan

**Repository:** `Sriram-Rajasekaran/Valve`  
**Phase:** Design & Validation Foundation (raw files remain completely untouched)

---

## 1. Core Principles

1. **Preserve raw source history:** Never delete, overwrite, rename, or mutate the 281 original tracked files.
2. **Canonical mapping before cleanup:** Keep the 72 duplicate JSON files in place until a reproducible transformation pipeline proves that canonical outputs exactly match original figures.
3. **Reproducibility & lineage:** Record source relative path, MD5/Git SHA, extraction/snapshot date, transformation version, and schema version on every Parquet output.
4. **Fail loudly on data hazards:** Block silent double-counting, mixed-unit summation, duplicate header parsing, or malformed JSON ingestion.

---

## 2. Canonical-Source Mapping

| Dataset Family | Canonical Source | Duplicate / Invalid (Excluded from Transforms) |
|---|---|---|
| US Import Totals (HS-10) | `Data/imports/*.json` (61 files) | `data/*.json` (61 exact duplicates), `Data/imports/json` (placeholder) |
| US Export Totals (HS-10) | `Data/exports/*.json` (53 files) | `Data/exports/json2` (placeholder) |
| US Imports by Country (HS-10) | `S&PC/country_*.json` (61 files) | — |
| US Imports by Port (HS-6) | `S&PC/port_*.json` (6 files) | Root `port_*.json` (5 duplicates, missing `848140`) |
| US Imports by State (HS-6) | `S&PC/state_*.json` (6 files) | Root `state_*.json` (6 duplicates) |
| AIES / ASM / ECN / MWTS | 12 valid `.json` files in `Data/aies,asm/` | `asm_ind_shipments_test.json`, `ecn2017_lines.json`, `ecn2022_lines.json` (failed API errors), `json3` (placeholder) |
| Census API Catalog | `Data/aies,asm/_catalog.json` | — |
| Empty folder placeholder | *(none)* | `trade_geo/json4`, `S&PC/json5` |

---

## 3. Transformation Pipeline Steps

1. **JSON Parsing & Header Deduplication:**
   - Parse Census array-of-arrays format (`row[0]` = header).
   - Detect and deduplicate repeated column names (`I_COMMODITY`, `E_COMMODITY`, `NAICS`, `NAICS2017`, `NAICS2022`, `PSCODE`, `category_code`), preserving the first occurrence and verifying duplicate columns match identically.
2. **Summary & Bloc Row Isolation:**
   - Tag `CTY_CODE == '-'` (`world_total`), the **13 country-group codes** (`0001`–`0028`), the **7 regional aggregates** (`1XXX`–`7XXX`), `PORT == '-'` (`port_aggregate`), and `STATE == '-'` (`state_total`) with `is_summary_row = True` and explicit `entity_type` (retaining `4000` = Iceland as `individual_country`), so reconciliation totals remain auditable.
3. **Unit Preservation (`NO` vs. `KG`):**
   - Retain `UNIT_QY1` as an explicit key dimension. Enforce validation assertions so quantity columns are never aggregated across mixed units.
4. **Date Standardization:**
   - Standardize monthly `time` (`YYYY-MM`) to `period_start_date` (`YYYY-MM-01`) alongside string `year_month` (`YYYY-MM`).
   - Add explicit `year` column to `aies2023_3329.json` and `aies2024_3329.json` from filename metadata.
5. **HS-10 → HS-6 Aggregation:**
   - Derive `hs6 = LEFT(hs10, 6)` and build explicit, reconciled HS-6 rollups when joining with `S&PC/port_*` or `S&PC/state_*`.
6. **Code Preservation & Provenance:**
   - Keep `CTY_CODE`, `PORT`, `STATE`, `I_COMMODITY`, `E_COMMODITY`, `NAICS*`, `NAPCS*` as **strings** (preserving leading zeros such as `0906` or `0001`), plus `source_file` and `transform_version`.
7. **Planned Reference Tables & Concordances:**
   - HS-10 / HS-6 / Schedule B descriptions.
   - Official U.S. Census `PORT` code lookup (resolving 258 blank `PORT_NAME` rows for code `1791`).
   - Official `STATE` code lookup.
   - HTS ↔ Schedule B concordance (reconciling 12 import-only and 4 export-only HS-10 codes).
   - Official HS-to-NAICS concordance (for linking HS 8481 trade to NAICS `33291`).
   - MWTS `data_type_code` dictionary (`IM`, `IR`, `SM`, `MPCIM`, `MPCSM`, `E_*`).
   - NAICS 2017 ↔ NAICS 2022 concordance.
8. **Output Format:**
   - Write reproducible, schema-enforced **Parquet** tables into `data/processed/` using atomic temp-write → validate → promote (implemented in Phase 2 via `src/data/transformations/pipeline_transform.py`). See [PARQUET_DATA_DICTIONARY.md](PARQUET_DATA_DICTIONARY.md), [RECONCILIATION_RULES.md](RECONCILIATION_RULES.md), and [PHASE2_OPERATIONS.md](PHASE2_OPERATIONS.md).

---

## 4. Point-in-Time Availability & Vintage Limitations

- U.S. Census International Trade and MWTS series are published with a reporting lag (typically weeks after month-end) and may be **revised retroactively**.
- **Limitation:** The repository currently holds a single extracted snapshot (up to `2026-09`) with **no ALFRED or historical vintage archive**. Historical backtests using this snapshot must record `vintage_status = "single_snapshot_revised"` and explicitly apply conservative publication-lag offsets so results are not overstated as real-time vintage accuracy.
