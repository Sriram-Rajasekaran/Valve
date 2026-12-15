# DATA_README — Industrial Valve Market & Trade Datasets

This document describes the datasets currently stored in `Sriram-Rajasekaran/Valve` (audited at commit `d06ff619c45ccaef4c432289d2e446f747df3ee6` on `main`), independently of the product overview in `README.md`.

> [!WARNING]
> **DO NOT DOUBLE-COUNT OR MIX UNITS.**
> 1. **Duplicated files:** `data/` (61 files) is byte-for-byte identical to `Data/imports/`. Root `port_*.json` (5 files) and `state_*.json` (6 files) are byte-for-byte identical to `S&PC/port_*.json` and `S&PC/state_*.json` (root is missing `port_848140.json`). Never load both canonical and duplicate directories together.
> 2. **Embedded summary/bloc rows:** `S&PC/country_*.json` embeds **1 world total** (`'-'`, `10,065` rows), **13 country groups** (`0001`–`0028`, `104,348` rows), and **7 regional aggregates** (`1XXX`–`7XXX`, `51,916` rows) alongside **215 individual countries** (`335,573` rows). `S&PC/port_*.json` embeds **`PORT = '-'`** (`990` rows, *TOTAL FOR ALL PORTS*). `S&PC/state_*.json` embeds **`STATE = '-'`** (`990` rows). Always filter `is_summary_row == False` before summing.
> 3. **Mixed quantity units:** Quantity columns (`CON_QY1_MO`, `QTY_1_MO`, `GEN_QY1_MO`) mix **`NO`** (unit count) and **`KG`** (kilograms) across HS-10 codes. Never aggregate quantity values across different `UNIT_QY1` values.

---

## A. Dataset Overview

All **281 tracked files** (`76,198,457` bytes / `72.67 MB` uncompressed) were audited. The repository contains **public U.S. Census Bureau** international trade statistics for **Harmonized System (HS) Chapter 8481** (*taps, cocks, valves, and similar appliances for pipes, boiler shells, tanks, vats, or the like*), supplemented by **U.S. manufacturing, Economic Census, and wholesale trade survey indicators**.

The repository **does not** contain internal company/ERP data, Bray records, valve SKU-level sales, customer purchase orders, internal pricing, inventory balances, or supplier transactions. All current files represent **external market intelligence** and candidate forecasting covariates.

---

## B. Complete Dataset Inventory

| Location / Dataset Group | Files | Size (MB) | Rows | Time Coverage | Status |
|---|---:|---:|---:|---|---|
| `Data/imports/` (US Import Totals, HS-10) | 61 (+1 placeholder) | 1.25 | 12,261 | 2010-01 to 2026-09 | Canonical raw data (+1 empty placeholder) |
| `data/` (Duplicate of `Data/imports/`) | 61 | 1.25 | 12,261 | 2010-01 to 2026-09 | Duplicate (preserve until approved) |
| `Data/exports/` (US Export Totals, HS-10) | 53 (+1 placeholder) | 0.74 | 10,653 | 2010-01 to 2026-09 | Canonical raw data (+1 empty placeholder) |
| `S&PC/country_*.json` (US Imports by Country, HS-10) | 61 | 37.24 | 501,902 | 2013-01 to 2026-09 | Canonical raw data |
| `S&PC/port_*.json` (US Imports by Port, HS-6) | 6 | 7.24 | 115,150 | 2013-01 to 2026-09 | Canonical raw data |
| `S&PC/state_*.json` (US Imports by State, HS-6) | 6 | 2.93 | 52,598 | 2013-01 to 2026-09 | Canonical raw data |
| `S&PC/json5` (Placeholder) | 1 | 0.00 | 0 | N/A | Empty 1-byte placeholder |
| Root `port_*.json` and `state_*.json` (Duplicates of `S&PC/`) | 11 | 9.15 | 151,188 | 2013-01 to 2026-09 | Duplicate (`port_848140.json` missing at root) |
| `Data/aies,asm/` valid data files (AIES/ASM, ECN, MWTS) | 12 | 7.73 | 80,186 | 1992-01 to 2026-09 | Canonical external market proxies |
| `Data/aies,asm/_catalog.json` (Census API Catalog) | 1 | 5.14 | 1,817 | Snapshot | Reference metadata |
| `Data/aies,asm/` failed API responses | 3 | 0.00 | 0 | N/A | Invalid (not valid JSON) |
| `Data/aies,asm/json3` and `trade_geo/json4` (Placeholders) | 2 | 0.00 | 0 | N/A | Empty 1-byte placeholders |
| `README.md` | 1 | 0.00 | 1 line | N/A | Documentation (`# Valve`) |
| **TOTAL** | **281** | **72.67** | — | — | **100% inspected** |

---

## C. Individual Dataset Families

1. **U.S. Aggregate Trade Totals (`Data/imports/`, `Data/exports/`):**
   - Monthly world-total (`CTY_CODE = '-'`) U.S. imports and exports of HS 8481 commodities at the 10-digit level.
   - `Data/imports/` covers 61 HS-10 codes (`12,261` rows). `Data/exports/` covers 53 HS-10 codes (`10,653` rows).
   - Lowercase `data/` is an exact byte-for-byte duplicate of `Data/imports/` (61 files).
2. **Country-Level Imports (`S&PC/country_*.json`):**
   - Monthly U.S. imports by partner country across the same 61 HS-10 codes (`501,902` rows, **236** distinct `CTY_CODE` values: **1** `world_total` `'-'`, **13** `country_group` codes `0001`–`0028`, **7** `regional_aggregate` codes `1XXX`–`7XXX`, and **215** `individual_country` codes including `4000` = Iceland).
3. **Geographic Trade Flows (`S&PC/port_*.json`, `S&PC/state_*.json`):**
   - Monthly U.S. imports by **port of entry** (305 unique `PORT` codes, `115,150` rows) and **state of destination** (55 unique `STATE` codes including `'-'`, `52,598` rows) at the 6-digit HS-6 level (`848110`, `848120`, `848130`, `848140`, `848180`, `848190`).
   - Root-level `port_*.json` (5 files, missing `848140`) and `state_*.json` (6 files) are byte-for-byte duplicates of `S&PC/`.
4. **Manufacturing & Economic Census Surveys (`Data/aies,asm/` — 10 valid files):**
   - **AIES (Annual Integrated Economic Survey):** `aies2023_3329.json` (5 rows), `aies2024_3329.json` (5 rows), `aies_hist_3329.json` (75 rows, 2007–2024).
   - **ASM (Annual Survey of Manufactures):** `asm_area2017_3329.json` (20 rows, 2018–2021), `asm_industry_3329.json` (55 rows, 2002–2016), `asm_product_3329.json` (510 rows, 2002–2016).
   - **Economic Census (NAPCS Product Lines):** `ecn2017_napcs_3329.json` (240 rows), `ecn2022_napcs_3329.json` (159 rows), `ecn2017_prd_all.json` (32,641 rows, 94 in `33291*`), `ecn2022_prd_all.json` (32,024 rows, 75 in `33291*`).
5. **Monthly Wholesale Trade Survey (`mwts_4237.json`, `mwts_4238.json`):**
   - Monthly wholesale market series (`7,226` rows each) covering both seasonally adjusted (`yes`) and unadjusted (`no`) observations from `1992-01` to `2026-09`.
6. **Census API Data Catalog (`Data/aies,asm/_catalog.json`):**
   - Public U.S. Census Bureau JSON-LD dataset catalog containing `1,817` dataset entries (`accessLevel: public`, `publisher: U.S. Census Bureau`, all contact domains `census.gov`).
7. **Invalid API Error Responses (`Data/aies,asm/` — 3 files):**
   - `asm_ind_shipments_test.json` (31 B): plain text `"error: unknown variable 'VSHIP'"`.
   - `ecn2017_lines.json` and `ecn2022_lines.json` (427 B each): identical HTTP 404 HTML error pages saved with `.json` extensions.
8. **Empty Placeholder Files (5 files, 1 byte each in Git):**
   - `Data/imports/json`, `Data/exports/json2`, `Data/aies,asm/json3`, `trade_geo/json4`, `S&PC/json5` (created via GitHub web UI to keep directories non-empty).

---

## D. HS-10 vs. HS-6 Granularity

- **HS-10 (10-digit statistical reporting level):** Used in `Data/imports/`, `Data/exports/`, and `S&PC/country_*.json`. Distinguishes specific valve sub-types and materials (e.g., `8481100020`). Note that **49 HS-10 codes** overlap between imports (61) and exports (53); 12 codes are import-only and 4 are export-only due to HTS vs. Schedule B classification differences.
- **HS-6 (6-digit international Harmonized System subheading):** Used in `S&PC/port_*.json` and `S&PC/state_*.json`. Covers exactly 6 subheadings: `848110`, `848120`, `848130`, `848140`, `848180`, and `848190`. HS-10 files must be summed to HS-6 (`LEFT(code, 6)`) before joining with port or state files.

---

## E. NAICS Classifications (`33291`, `4237`, `4238`)

- **NAICS `33291` — Metal Valve Manufacturing:** Present in AIES/ASM/Economic Census files, along with 6-digit children observed in the files: `332911` (*Industrial valve manufacturing*), `332912` (*Fluid power valve and hose fitting manufacturing*), `332913` (*Plumbing fixture fitting and trim manufacturing*), and `332919` (*Other metal valve and pipe fitting manufacturing*).
- **NAICS `4237` — Hardware, and Plumbing and Heating Equipment and Supplies Merchant Wholesalers:** Tracked in `mwts_4237.json` (broader downstream wholesale market indicator).
- **NAICS `4238` — Machinery, Equipment, and Supplies Merchant Wholesalers:** Tracked in `mwts_4238.json` (broader industrial machinery wholesale indicator).

*(NAICS 4237 and 4238 are broad industry proxies and are not exclusively industrial valves.)*

---

## F. Time Coverage and Frequency

| Dataset Family | Frequency | Start | End | Unique Periods | Gaps |
|---|---|---|---|---:|---|
| `Data/imports/` | Monthly | `2010-01` | `2026-09` | 201 | 0 missing months |
| `Data/exports/` | Monthly | `2010-01` | `2026-09` | 201 | 0 missing months |
| `S&PC/country_*.json` | Monthly | `2013-01` | `2026-09` | 165 | 0 missing months |
| `S&PC/port_*.json` | Monthly | `2013-01` | `2026-09` | 165 | 0 missing months |
| `S&PC/state_*.json` | Monthly | `2013-01` | `2026-09` | 165 | 0 missing months |
| `mwts_4237.json`, `mwts_4238.json` | Monthly | `1992-01` | `2026-09` | 417 | Validate per `data_type_code` |
| `asm_industry_3329.json`, `asm_product_3329.json` | Annual | `2002` | `2016` | 15 | None |
| `aies_hist_3329.json` | Annual | `2007` | `2024` | 18 | Granularity changes (2→5 NAICS/yr) |
| `asm_area2017_3329.json` | Annual | `2018` | `2021` | 4 | None |
| `aies2023_3329.json`, `aies2024_3329.json` | Single-year snapshot | `2023` / `2024` | `2023` / `2024` | 1 each | No `YEAR` column in file |
| `ecn2017_*`, `ecn2022_*` | 5-year Economic Census | `2017` / `2022` | `2017` / `2022` | 1 each | Point-in-time snapshots |

---

## G. Important Fields and Units

All valid Census API JSON files use an **array-of-arrays** format where row `0` holds column names and rows `1..N` contain **string-encoded** values.

- **Trade value fields (U.S. Census International Trade):** `CON_VAL_MO` (imports for consumption value), `GEN_VAL_MO` (general imports value), `ALL_VAL_MO` (total exports value), `CAL_DUT_MO` (calculated duty), `DUT_VAL_MO` (dutiable value).
- **Quantity fields & units:** `CON_QY1_MO`, `QTY_1_MO`, `GEN_QY1_MO`, accompanied by `UNIT_QY1` containing either `NO` (number/count) or `KG` (kilograms).
- **Freight weight fields:** `VES_WGT_MO` (vessel weight) and `AIR_WGT_MO` (air weight) in port and state datasets — **verified** per U.S. Census Bureau International Trade documentation to report gross monthly shipping weight in **kilograms** (inclusive of wrappings/boxes, excluding outer container vans).
- **Time & geography keys:** `time` (`YYYY-MM`), `YEAR` (`YYYY`), `CTY_CODE`, `CTY_NAME`, `PORT`, `PORT_NAME`, `STATE`, `us`.
- **Survey fields:** `RCPT_TOT_VAL` / `RCPTOT` (total receipts/value of shipments), `VALUE_ADDED_DVAL` / `VALADD` (value added), `EMP_MAR12_NUM` / `EMP` (employment), `INV_E_FIN_VAL` (ending finished-goods inventory), `PRODVAL`, `NAPCSDOL`, `NAPCSQSHP`, `cell_value`, `data_type_code` (`IM`, `IR`, `SM`, `MPCIM`, `MPCSM`, and `E_*` variants), `seasonally_adj`.

---

## H. Known Data Quality Limitations

1. **Duplicate column headers in raw JSON:** All 61 `Data/imports/` (and `data/`) files duplicate `I_COMMODITY`; all 53 `Data/exports/` files duplicate `E_COMMODITY`; several `Data/aies,asm/` files duplicate `NAICS2017`, `NAICS`, `PSCODE`, or `category_code`.
2. **Missing `PORT_NAME`:** `S&PC/port_*.json` contains **258 rows** (`$109,317,646`, air-only `2,046,594` kg) with blank `PORT_NAME`, all corresponding to `PORT = '1791'`. **Phase 2.1 Status:** Override is held as **`pending_retrieval`** (NOT applied to canonical Parquet) because the current published Census Schedule D `distcode.html` lists Atlanta as `1704` and DHL-Hub Los Angeles as `2791`. Raw blank `PORT_NAME` is preserved and flagged `unknown_unresolved`. See [REFERENCE_DATA_SOURCES.md](docs/REFERENCE_DATA_SOURCES.md).
3. **Zero-value rows:** `S&PC/country_*.json` has `103,835` rows (`20.7%`) where both `GEN_VAL_MO == 0` and `GEN_QY1_MO == 0`, and `159,154` rows with `CAL_DUT_MO == 0`. `S&PC/port_*.json` has `29,826` rows (`25.9%`) with `GEN_VAL_MO == 0`.
4. **Embedded totals, groups & regional aggregates:** `S&PC/country_*.json` embeds **1 world total** (`'-'`), **13 country groups** (`0001`, `0003`, `0014`, `0017`, `0020`, `0021`, `0022`, `0023`, `0024`, `0025`, `0026`, `0027`, `0028`), and **7 regional aggregates** (`1XXX`–`7XXX`). Note that `4000` is **Iceland** (`individual_country`). `S&PC/port_*.json` embeds `PORT = '-'` and `S&PC/state_*.json` embeds `STATE = '-'`. Filter `is_summary_row == False` before aggregating detail rows.
5. **Overlapping AIES files:** `aies2023_3329.json` and `aies2024_3329.json` match `aies_hist_3329.json` on `RCPT_TOT_VAL` (`37,353,055` for 2023; `37,695,207` for 2024), add `VALUE_ADDED_DVAL`, and omit `YEAR`, `EMP_MAR12_NUM`, and `INV_E_FIN_VAL`.
6. **Unusable files:** 3 invalid API error responses (`asm_ind_shipments_test.json`, `ecn2017_lines.json`, `ecn2022_lines.json`) and 5 empty placeholder files.
7. **Case-variant directories:** `Data/` and `data/` coexist in Git `HEAD`, creating visual/tooling hazards on Windows and macOS.
8. **Missing human-readable descriptions:** HS-10/HS-6 trade files contain numeric commodity codes with no text descriptions.

---

## I. Known Join Keys and Relationships

| Left Dataset | Right Dataset | Join Key(s) | Notes |
|---|---|---|---|
| `Data/imports/` | `S&PC/country_*.json` | `I_COMMODITY` + `time` | Filter `S&PC` to `CTY_CODE == '-'` to reconcile against world totals. |
| `Data/imports/` | `Data/exports/` | `I_COMMODITY = E_COMMODITY` + `time` | Only 49 HS-10 codes overlap; roll up to HS-6 for clean trade balance. |
| `Data/imports/` or `S&PC/country` | `S&PC/port_*` / `S&PC/state_*` | `LEFT(I_COMMODITY, 6)` + `time` | Roll up HS-10 to HS-6 first. |
| `aies2023_3329` / `aies2024_3329` | `aies_hist_3329` | `NAICS2017 = NAICS` + `YEAR` | Add `YEAR` (`2023`/`2024`) from filename before joining. |
| `ecn2017/2022_napcs_3329` | `ecn2017/2022_prd_all` | `NAICS` + `NAPCS` | `napcs_3329` adds quantity/unit columns for NAICS `33291*`. |

No native join key links HS 8481 trade data to NAICS manufacturing/wholesale surveys; an official **U.S. Census HS-to-NAICS concordance** is required.

---

## J. Public Trade Activity vs. Actual Industrial Valve Demand

Public U.S. Census trade values measure **macro cross-border goods flows** (imports/exports clearing U.S. customs) and **industry-wide shipments/inventories**. They do **not** equal actual company sales, backlog, sell-through, or customer-level industrial valve demand. Treat them strictly as **external market intelligence** and **candidate forecasting covariates** until authorized internal ERP data is integrated via a dedicated adapter.

---

## K. Data-Source Attribution

- **Verified Publisher:** U.S. Census Bureau (`publisher: U.S. Census Bureau`, `accessLevel: public`, `contactPoint` domain `census.gov`, verified in `Data/aies,asm/_catalog.json`).
- **Source APIs observed in repository files:** U.S. Census Bureau International Trade API (HS 8481), Annual Integrated Economic Survey (AIES), Annual Survey of Manufactures (ASM), Economic Census (2017 & 2022), and Monthly Wholesale Trade Survey (MWTS).
- **Licensing:** No repository `LICENSE` file is present. U.S. federal government data produced by the U.S. Census Bureau is generally public domain in the United States, though exact redistribution/citation terms should be verified per endpoint in `_catalog.json`.

---

## L. Role in Market Intelligence & Forecasting

These datasets support **separate, target-specific** market intelligence and forecasting tasks:
- **HS-10 import/export values:** Product-category trade trend forecasting.
- **Country-level imports:** Sourcing-country diversification and tariff-exposure monitoring.
- **HS-6 port imports:** Freight gateway and logistics trend tracking.
- **HS-6 state imports:** Regional U.S. trade distribution analysis.
- **NAICS `33291` & `4237`/`4238` indicators:** Macroeconomic manufacturing and wholesale market context / candidate covariates.

---

## M. Safety & Governance Note

The GitHub repository `Sriram-Rajasekaran/Valve` is currently **public**. Although all audited files contain only public government data, **never upload internal, proprietary, customer, pricing, or ERP data** to this repository while it remains public.
