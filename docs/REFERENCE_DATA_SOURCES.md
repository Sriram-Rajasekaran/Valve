# Reference Data Sources

**Registry file:** `data/reference/reference_registry.json`  
**Retrieved / Reviewed Date:** `2026-12-14`

| Reference ID | Name | Status | Official Source / Publisher | Notes |
|---|---|---|---|---|
| `census_country_grouping_codes` | Country Grouping & Regional Codes | `verified` | U.S. Census Bureau (`Guide_to_International_Trade_Datasets.pdf`) | Classifies `1` `world_total` (`'-'`), `13` `country_group` (`0001`–`0028`), `7` `regional_aggregate` (`1XXX`–`7XXX`). Remaining `215` individual countries sum exactly to `world_total` (`diff = 0.00`). |
| `port_1791_schedule_d` | Schedule D Port Code `1791` | `pending_retrieval` | U.S. Census Bureau / CBP (`distcode.html`) | **Override NOT applied to canonical Parquet.** Current `distcode.html` lists Atlanta as `1704` and DHL-Hub LA as `2791`. Raw blank `PORT_NAME` preserved; `258` rows (`$109,317,646`, air-only `2,046,594` kg) flagged `unknown_unresolved`. |
| `freight_weight_units_census` | `VES_WGT_MO` / `AIR_WGT_MO` units | `verified` | U.S. Census Bureau (`census.gov/data/developers/data-sets/international-trade.html`) | Both report gross monthly shipping weight in **kilograms**. |
| `hs10_hs6_descriptions` | HS-10 / HS-6 Chapter 8481 descriptions | `pending_retrieval` | U.S. ITC / U.S. Census Bureau | Not fabricated; pending official download. |
| `schedule_d_full_ports` | Full Schedule D Port Code lookup | `pending_retrieval` | U.S. Census Bureau | Full table pending. `PORT='-'` classified as `port_aggregate`; code `1791` (`258` rows, blank source `PORT_NAME`) remains `unknown_unresolved` with override disabled. |
| `state_code_lookup` | State / Territory Code lookup | `pending_retrieval` | U.S. Census Bureau | `STATE = '-'` flagged as `is_summary_row = True`. |
| `mwts_data_type_codes` | MWTS `data_type_code` dictionary | `pending_retrieval` | U.S. Census Bureau EITS API | Pending direct variable dictionary retrieval; `E_*` definitions not fabricated. |
| `concordance_hts_schedule_b` | HTS-to-Schedule-B concordance | `pending_retrieval` | U.S. Census Bureau | Required before joining HS-10 imports and exports (many-to-many possible). |
| `concordance_hs_naics` | HS-to-NAICS concordance | `pending_retrieval` | U.S. Census Bureau | Required before linking HS 8481 trade to NAICS `33291`. |
| `concordance_naics_2017_2022` | NAICS 2017-to-2022 concordance | `pending_retrieval` | U.S. Census Bureau | Required before combining NAICS 2017 and 2022 vintages. |

No unofficial or fuzzy fallback lookups are permitted.
