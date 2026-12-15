# Phase 3A Data Dictionary

## `Data/market_intelligence/market_activity.parquet` (`148,635` rows)

| Column | Type | Description |
|---|---|---|
| `period` | `string` | Monthly period (`YYYY-MM`) |
| `metric_name` | `string` | Metric identifier (19 metrics across imports, exports, duty rate, country HHI/top-N, port/state HS-6) |
| `metric_value` | `float64` | Numeric value (`NaN`/null when denominator invalid or unavailable) |
| `unit` | `string` | Explicit unit (`USD`, `NO`, `KG`, `ratio`, `proportion_sq`) — never mix `NO` and `KG` |
| `source_dataset` | `string` | Phase 2 source table (`imports_hs10`, `exports_hs10`, `country_imports_hs10`, `port_imports_hs6`, `state_imports_hs6`) |
| `source_grain` | `string` | Reporting grain (`hs10_month` or `hs6_month`) |
| `hs_code` | `string` | HS-10 or HS-6 code (leading zeros preserved) |
| `geography_type` | `string` | `world_total`, `individual_country_aggregate`, `all_ports_excl_summary`, or `all_states_excl_summary` |
| `geography_code` | `string` | Code identifier (e.g., `-`, top-1 country code, `ALL_DETAIL_PORTS`, `ALL_DETAIL_STATES`) |
| `geography_name` | `string` | Human-readable label |
| `is_summary_row` | `bool` | Whether the underlying source row is a summary aggregate |
| `confidence_level` | `string` | `Verified`, `Strong proxy`, `Weak proxy`, or `Unmapped` |
| `limitations` | `string` | Explicit caveats (incl. `PORT=1791` and `single_snapshot_revised_no_alfred`) |

**Embedded Schema Metadata:** `dataset_family`, `schema_version` (`1.0.0`), `transform_version` (`3.0.0-phase3a`), `processing_snapshot_date`, `phase2_source_manifest_path`, `phase2_source_manifest_sha256`, `vintage_status` (`single_snapshot_revised_no_alfred`).

## `Data/market_intelligence/relationship_validation.parquet` (`10` rows)

Columns: `check_type`, `pair_name`, `event_id`, `lag_months`, `sample_size`, `pearson_r`, `spearman_r`, `rolling_sign_flips`, `pct_change_vs_pre`, `gate_status`, `vintage_status`, `causal_claim` (always `False`).
