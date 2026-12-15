# Phase 3A Market Activity Report

**Source Baseline:** Phase 2 commit `471822e8f5b0a8b45f964ea040d4f7092e709c6f`  
**Phase 2 Manifest SHA-256:** `63af5e9f16d507a9eb8b6f1224f0290789e2f78868930bf709bb329d381e0af5`

## 1. HS-8481 Code Count Verification (Planning Audit Issue Resolved)
The earlier one-liner failed solely due to a PowerShell double-quote escaping `SyntaxError` inside `python -c` (not a data defect). Independent reproduction from Phase 2 Parquet tables confirms:
- **`imports_hs10`:** `12,261` rows, `0` duplicate `(hs10_code, year_month)` keys, **`61` distinct HS-10 codes** across 6 HS-6 subheadings (`848110`: 4, `848120`: 8, `848130`: 5, `848140`: 1, `848180`: 35, `848190`: 8).
- **`exports_hs10`:** `10,653` rows, `0` duplicate keys, **`53` distinct HS-10 codes** across 6 HS-6 subheadings (`848110`: 4, `848120`: 8, `848130`: 5, `848140`: 1, `848180`: 32, `848190`: 3).

## 2. Generated Metrics Summary (`market_activity.parquet`: `148,635` rows)
- **HS-10 Imports (`imports_hs10`):** `import_gen_val_mo`, `import_con_qty_mo` (`NO`/`KG` separated), `import_gen_val_mom_pct`, `import_gen_val_yoy_pct`, `effective_duty_rate` (`sum(cal_dut_mo) / sum(dut_val_mo)`, `None` on zero/missing denominator).
- **HS-10 Exports (`exports_hs10`):** `export_all_val_mo`, `export_qty_mo` (`NO`/`KG` separated), `export_all_val_mom_pct`, `export_all_val_yoy_pct`.
- **Country Sourcing Concentration (`country_imports_hs10`, `individual_country` only):** `country_hhi` (`sum(share^2)`), `country_top1_share`, `country_top3_share`, `country_top5_share`.
- **Port & State Activity (HS-6 grain):** `port_gen_val_mo`, `port_ves_wgt_mo_kg`, `port_air_wgt_mo_kg`, `state_gen_val_mo`, `state_ves_wgt_mo_kg`, `state_air_wgt_mo_kg`. **`PORT=1791` caveat preserved on every port row.**

## 3. Limitations
- Public U.S. Census trade data only — never represents internal company or ERP demand.
- Single revised snapshot (`single_snapshot_revised_no_alfred`).
- `848180*` (Gate/Ball/Butterfly) and `848190*` (parts) remain `Unmapped`.
- All relationship outputs set `causal_claim = False`.
