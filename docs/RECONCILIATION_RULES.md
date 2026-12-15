# Reconciliation Rules

**Module:** `src/data/reconciliation/reconciler.py`  
**Default Absolute Numeric Tolerance:** `ABS_TOL = 0.01` (floating-point rounding safety for USD/unit totals stored as `float64`).

## Checks Enforced

1. **Duplicate Business Keys (`FAILED` if `> 0`):**
   - `imports_hs10`: `(hs10_code, year_month)`
   - `exports_hs10`: `(hs10_code, year_month)`
   - `country_imports_hs10`: `(hs10_code, year_month, cty_code)`
   - `port_imports_hs6`: `(hs6_code, year_month, port_code)`
   - `state_imports_hs6`: `(hs6_code, year_month, state_code)`
2. **Imports vs. Country World Total (`REVIEW_REQUIRED` if diff `> 0.01`):**
   - Inner-joins `imports_hs10` with `country_imports_hs10` filtered to `cty_code == '-'` on `(hs10_code, year_month)` across the overlapping window (`2013-01` to `2026-09`), comparing `gen_val_mo` and `cal_dut_mo`.
3. **HS-10 → HS-6 Rollup (`FAILED` if diff `> 0.01`):**
   - Verifies sum of HS-10 detail rows equals sum of HS-6 grouped totals for `imports_hs10` (`gen_val_mo`) and `exports_hs10` (`all_val_mo`).
4. **Entity-Type & Summary-Row Separation (Hardened in Phase 2.1):**
   - `country_imports_hs10`: separates `world_total` (`'-'`), `country_group` (`13` codes: `0001`–`0028`), `regional_aggregate` (`7` codes: `1XXX`–`7XXX`), `individual_country` (`215` codes), and `unknown_unresolved`. Fails if any summary row leaks into detail view, if duplicate aggregate rows exist, or if `individual_country` differs from `world_total` by `> 0.01`.
   - `port_imports_hs6`: separates `port_aggregate` (`'-'`), `district_code`, `individual_port` (`303` codes), and `unknown_unresolved` (`1791`, `258` rows). Returns `REVIEW_REQUIRED` whenever unresolved codes remain; fails on leaked aggregates or detail-vs-aggregate mismatch `> 0.01`.
   - Overall pipeline status escalates `PASSED` → `REVIEW_REQUIRED` → `FAILED`.
5. **Unit Separation:**
   - Reports quantity sums grouped strictly by `unit_qy1` (`NO` and `KG` separately).
6. **HS-10 Import/Export Overlap Report:**
   - Lists overlapping, import-only, and export-only HS-10 codes explicitly; prohibits assuming 1:1 joins without an official HTS-to-Schedule-B concordance.
