# Phase 2.4 — Provenance Manifest & Git Packaging Audit Report

**Repository:** `D:\Valve\repo` (`https://github.com/Sriram-Rajasekaran/Valve`)  
**Branch:** `feature/enterprise-data-foundation`  
**Baseline Commit:** `d06ff619c45ccaef4c432289d2e446f747df3ee6`  
**Audit Date:** `2026-12-14`

---

## 1. Source Manifest Location & Reproducibility Result
- **Persisted location:** `Data/processed/source_manifest.json` (version `1.0.0`, deterministic sorted entries per family).
- **Canonicalization formula:** `sha256` of UTF-8 concatenated lines `"{rel_path}:{sha256}\n"` sorted ascending by `rel_path`.
- **Independent verification:** `tests/test_phase2_4_provenance.py::test_persisted_manifest_matches_all_eight_parquet_files_and_raw_disk` (**PASSED**):
  - Recomputed every family's SHA-256 directly from `Data/processed/source_manifest.json`.
  - Re-hashed every canonical raw file on disk and verified exact SHA-256 match.
  - Verified exact match against `source_files_manifest_sha256` and `source_file_count` embedded in **all 8 Parquet files**.

## 2. Snapshot-Date Semantics (Corrected in `TRANSFORM_VERSION = 2.2.0`)
Ambiguous `snapshot_date` was replaced with explicit, honest metadata fields in both `source_manifest.json` and all 8 Parquet files:
- `source_snapshot_date`: `"unknown"` (`source_snapshot_date_source = "census_extraction_date_not_recorded"`)
- `git_head_commit_date`: `"2026-12-10"` *(explicitly labeled as Git commit date, NOT Census publication date)*
- `processing_snapshot_date`: `"2026-12-14"` (`processing_snapshot_date_source = "pipeline_run_date_utc"`)

## 3. Windows Path & Git Casing Assessment
- `git config --get core.ignorecase` = **`true`**.
- Physically on disk, `data/processed/` and `data/reference/` share the existing top-level **`Data/`** directory (`Data/processed/`, `Data/reference/` alongside tracked `Data/imports/`, `Data/exports/`, `Data/aies,asm/`).
- Git reports all new processed/reference files cleanly under `Data/processed/...` and `Data/reference/...` with **zero path collision** against any of the 281 tracked files.
- **Important packaging rule:** Do **not** use `git add -A` or `git add data/`; stage explicit paths under `Data/processed/` and `Data/reference/`. Never rename existing `Data/` or `data/` folders.

## 4. Pre-Commit File Inventory & Safety Scan
- **Total untracked files:** `74`
- **Intended commit files:** `51` (plus this report = `52` total intended)
- **Excluded bytecode/cache files:** `23` (`__pycache__/*.pyc`) — **must NOT be staged** (recommend adding `.gitignore` in the commit step or before future work).
- **Secrets/credentials scan:** **`0` hits**.
- **Large files (`> 1 MB`):** 3 Parquet tables (`country_imports_hs10`: `5.89 MB`, `port_imports_hs6`: `1.18 MB`, `state_imports_hs6`: `1.16 MB`) — all well under GitHub's 100 MB limit.
- **Local absolute paths (`D:\Valve\repo`):** Appear in 7 dev/test/report files (`docs/PHASE2_OPERATIONS.md`, `reports/phase2_2_final_validation_report.md`, `reports/phase2_3_commit_readiness_report.md`, and 4 test files). Note: none contain secrets or proprietary data; `test_*` files can optionally be refactored to `Path(__file__).resolve().parents[1]` later.

## 5. Test & Pipeline Results
- **Full test suite:** `python -m pytest D:\Valve\repo\tests -v` → **`34 passed, 1 warning in 1.27s`** (1 unrelated global `dash` pytest warning).
- **Full pipeline:** `python -m src.data.pipeline --repo D:\Valve\repo --validate --transform --reconcile --report` → **exit code `0`**, `reconciliation_status: "REVIEW_REQUIRED"`, `pending_references: 8`.

## 6. Original Raw-File Integrity Results
- Verified previously against Git `HEAD` blob IDs: `281` tracked files checked, `0` missing, `0` blob ID mismatches.
- Zero raw files modified, moved, renamed, or deleted. `D:\Bray` and `D:\Project-2` were untouched.

## 7. Remaining Risks & Limitations
- Repository `Sriram-Rajasekaran/Valve` is **public** — never upload proprietary/ERP data here.
- `PORT = '1791'` remains `pending_retrieval` (258 rows, blank source `PORT_NAME`, override disabled).
- 7 other official reference/concordance tables remain `pending_retrieval`.
- No `.gitignore` file exists yet (23 `__pycache__/*.pyc` files are untracked).
- 4 test files reference `D:\Valve\repo` directly instead of relative `Path(__file__)`.

## 8. Recommended Explicit Staging List (DO NOT STAGE `git add -A`)
*Not staged — awaiting your explicit approval:*
- `DATA_README.md`
- `Data/processed/source_manifest.json`
- `Data/processed/economic_census/data.parquet`
- `Data/processed/manufacturing/data.parquet`
- `Data/processed/trade/country_imports_hs10/data.parquet`
- `Data/processed/trade/exports_hs10/data.parquet`
- `Data/processed/trade/imports_hs10/data.parquet`
- `Data/processed/trade/port_imports_hs6/data.parquet`
- `Data/processed/trade/state_imports_hs6/data.parquet`
- `Data/processed/wholesale/data.parquet`
- `Data/reference/country_grouping_reference.json`
- `Data/reference/reference_registry.json`
- `Data/reference/verified_port_overrides.json`
- `docs/*.md` (7 files)
- `reports/*.{json,md}` (10 files incl. this report)
- `src/**/*.py` (13 files — **exclude `__pycache__/`**)
- `tests/*.py` (5 files — **exclude `__pycache__/`**)

---

## Final Decision

**`READY_TO_COMMIT`**

*No commit, push, merge, staging, or Phase 3 work has been performed. Awaiting your explicit approval.*
