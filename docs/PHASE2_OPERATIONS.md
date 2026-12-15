# Phase 2 Operations Guide

## Running the Pipeline

```powershell
$env:PYTHONPATH = "D:\Valve\repo"

# Safe dry-run (default if no flags provided)
python -m src.data.pipeline --repo D:\Valve\repo --dry-run

# Full validate + transform + reconcile + report
python -m src.data.pipeline --repo D:\Valve\repo --validate --transform --reconcile --report
```

## Running Tests

```powershell
$env:PYTHONPATH = "D:\Valve\repo"
python -m pytest D:\Valve\repo\tests -v
```

## Generated Outputs
- **Parquet tables:** `data/processed/` (atomic write-to-temp, validated, then promoted; original raw files untouched).
- **JSON reports:**
  - `reports/phase2_data_quality_report.json`
  - `reports/phase2_reconciliation_report.json`
  - `reports/phase2_reference_coverage_report.json`

## Interpreting Status Codes
- **`PASSED`:** All checks within explicit tolerance (`0.01`) and zero duplicate business keys.
- **`REVIEW_REQUIRED`:** Non-fatal cross-dataset discrepancy requiring analyst review (e.g., vintage or rounding difference between `Data/imports` and `S&PC/country` world total).
- **`FAILED`:** Critical error (duplicate business keys or HS-10→HS-6 rollup mismatch); CLI exits with code `1`.
