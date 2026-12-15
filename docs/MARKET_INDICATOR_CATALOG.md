# Market Indicator Catalog (Candidate Registry)

**Date:** `2026-12-15`  
**Status:** Planning Catalog — Distinguishes **existing repository indicators** from **external research candidates**.  
**Rule:** Do not ingest an indicator solely because it is easy to retrieve; prioritize valve-market relevance and point-in-time availability.

---

## 1. Existing Repository Indicators (Available Today — Phase 2 Parquet)

| Indicator | Type | Official Source | Freq. | Unit | Coverage | Pub. Delay / Vintage | Valve Relevance & Limitations | Status |
|---|---|---|---|---|---|---|---|---|
| **HS-10 Import Value** (`gen_val_mo`, `con_val_mo`) | Observed | U.S. Census Int'l Trade (`imports_hs10`) | Monthly | USD | `2010-01`–`2026-09` | ~5–6 wk lag; revised single snapshot | Core product-level import market trend (61 codes); not company demand | **Available** |
| **HS-10 Import Duty** (`cal_dut_mo`, `dut_val_mo`) | Observed | U.S. Census Int'l Trade (`imports_hs10`, `country_imports_hs10`) | Monthly | USD | `2010-01` / `2013-01`–`2026-09` | ~5–6 wk lag; revised | Direct tariff burden proxy; derive effective duty rate (`cal_dut_mo / dut_val_mo`) | **Available** |
| **HS-10 Import Quantity** (`con_qy1_mo`, `gen_qy1_mo`) | Observed | U.S. Census Int'l Trade | Monthly | `NO` or `KG` *(never mix)* | `2010-01` / `2013-01`–`2026-09` | ~5–6 wk lag; revised | Volume proxy; split strictly by `unit_qy1` | **Available** |
| **HS-10 Export Value & Qty** (`all_val_mo`, `qty_1_mo`) | Observed | U.S. Census Int'l Trade (`exports_hs10`) | Monthly | USD / `NO` or `KG` | `2010-01`–`2026-09` | ~5–6 wk lag; revised | Export demand trend (53 codes; HTS≠Schedule B) | **Available** |
| **Country Sourcing Concentration** (HHI, top-N share) | Derived | Derived from `country_imports_hs10` (`individual_country` only) | Monthly | Ratio / % | `2013-01`–`2026-09` | Inherits source lag | Tracks China/EU/Mexico/Taiwan supply concentration | **Derivable (Phase 3A)** |
| **Port / State Import Shares** (`gen_val_mo`, `ves_wgt_mo_kg`, `air_wgt_mo_kg`) | Observed / Derived | `port_imports_hs6`, `state_imports_hs6` | Monthly | USD / kg | `2013-01`–`2026-09` | ~5–6 wk lag; revised | Freight mode & regional gateway trends; **`PORT=1791` unresolved** | **Available (w/ caveat)** |
| **NAICS `33291` Mfg. Output / Value Added / Emp.** | Observed | U.S. Census AIES/ASM (`manufacturing`) | Annual | USD (thousands*) / headcount | `2002`–`2024` | Annual lag; changing NAICS granularity | Domestic valve mfg. context (*verify exact Census unit scale per file*) | **Available (context)** |
| **MWTS NAICS `4237` / `4238` Wholesale** | Observed | U.S. Census EITS MWTS (`wholesale`) | Monthly | USD / ratio / % | `1992-01`–`2026-09` | ~6 wk lag; revised | Broad plumbing/machinery wholesale proxy (`data_type_code` dict pending) | **Available (caveat)** |
| **Economic Census NAPCS Product Shipments** | Observed | U.S. Census (`economic_census`) | 5-year | USD | `2017`, `2022` | Multi-year lag | Structural benchmark only (not for monthly forecasting) | **Available (benchmark)** |

---

## 2. External Candidate Indicators (Not Yet Retrieved — Phase 3C Research)

| Indicator | Official Source | URL | Freq. | Unit | Geo | Relevance / Target Valve Families | Vintage / Lag Note | Status |
|---|---|---|---|---|---|---|---|---|
| **U.S. Industrial Production (Total & Mfg.)** | Federal Reserve (FRED `INDPRO`, `IPMAN`) | `fred.stlouisfed.org/series/INDPRO` | Monthly | Index | US | Broad industrial capex/opex demand driver (all families) | ~2 wk lag; **ALFRED vintages available** | Research candidate |
| **Capacity Utilization (Mfg. / Total)** | Federal Reserve (FRED `TCU`, `MCUMFN`) | `fred.stlouisfed.org/series/MCUMFN` | Monthly | % | US | Expansion vs. maintenance capex proxy | ~2 wk lag; ALFRED available | Research candidate |
| **PPI — Industrial Valves & Fittings** | U.S. BLS / FRED | `bls.gov/ppi/` | Monthly | Index | US | Price vs. volume deflation & margin pressure (all families) | ~2 wk lag; 4-mo revision window | Research candidate |
| **PPI — Steel Mill Products** | U.S. BLS / FRED (`WPU1017`) | `fred.stlouisfed.org/series/WPU1017` | Monthly | Index | US | Input cost proxy (gate, ball, butterfly bodies) | ~2 wk lag; revised | Research candidate |
| **Global Nickel Price** | IMF / World Bank Commodity Pink Sheet / FRED | `fred.stlouisfed.org` | Monthly | USD/MT | Global | Alloy/stainless input cost (control, refineries, petrochem) | ~1 mo lag | Research candidate |
| **WTI Crude Oil / Henry Hub Natural Gas** | U.S. EIA / FRED (`MCOILWTICO`, `MHHNGSP`) | `eia.gov` | Monthly | USD/bbl, USD/MMBtu | US / Global | Oil & Gas / Refinery capex cycle proxy | Days–weeks lag; minimal revisions | Research candidate |
| **U.S. Rig Count** | Baker Hughes | `rigcount.bakerhughes.com` | Weekly / Monthly | Count | US | Upstream O&G valve demand proxy (gate, ball, safety, check) | Weekly; minimal revisions | Research candidate |
| **Construction Spending (Power / Water / Mfg.)** | U.S. Census Bureau (VIP) | `census.gov/construction/c30/` | Monthly | USD | US | Power, Water Treatment & Industrial Mfg. project demand | ~1 mo lag; revised | Research candidate |
| **U.S. Mfg. New Orders / Durable Goods** | U.S. Census Bureau (M3) | `census.gov/manufacturing/m3/` | Monthly | USD | US | Forward industrial equipment order cycle | ~4 wk lag; revised | Research candidate |
| **Global Supply Chain Pressure Index (GSCPI)** | NY Fed | `newyorkfed.org/research/policy/gscpi` | Monthly | Std. dev. | Global | Freight/lead-time disruption proxy | ~1 wk lag; revised | Research candidate |

*Every external candidate must be evaluated for API licensing, ALFRED/vintage availability, and Phase 3E minimum-evidence gates before entering any forecasting model.*
