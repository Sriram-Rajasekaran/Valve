# Parquet Data Dictionary

All processed outputs live under `data/processed/` and are written atomically (Snappy compression, deterministic sort keys, embedded schema metadata: `dataset_family`, `schema_version = 1.0.0`, `transform_version = 2.0.0`, `vintage_status = single_snapshot_revised_no_alfred`).

| Output Path | Key Columns | Value / Metric Columns | Provenance Columns |
|---|---|---|---|
| `data/processed/trade/imports_hs10/data.parquet` | `hs10_code`, `hs6_code`, `cty_code`, `is_summary_row`, `summary_type`, `year_month`, `period_start_date`, `unit_qy1` | `con_val_mo`, `gen_val_mo`, `con_qy1_mo`, `cal_dut_mo`, `dut_val_mo` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/trade/exports_hs10/data.parquet` | `hs10_code`, `hs6_code`, `cty_code`, `is_summary_row`, `summary_type`, `year_month`, `period_start_date`, `unit_qy1` | `all_val_mo`, `qty_1_mo` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/trade/country_imports_hs10/data.parquet` | `hs10_code`, `hs6_code`, `comm_lvl`, `cty_code`, `cty_name`, `is_summary_row`, `summary_type`, `entity_type`, `reference_status`, `year_month`, `period_start_date`, `unit_qy1` | `gen_val_mo`, `gen_qy1_mo`, `cal_dut_mo` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/trade/port_imports_hs6/data.parquet` | `hs6_code`, `port_code`, `port_name`, `port_name_source`, `is_summary_row`, `summary_type`, `entity_type`, `reference_status`, `year_month`, `period_start_date` | `gen_val_mo`, `ves_wgt_mo_kg`, `air_wgt_mo_kg` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/trade/state_imports_hs6/data.parquet` | `hs6_code`, `state_code`, `is_summary_row`, `summary_type`, `year_month`, `period_start_date` | `gen_val_mo`, `con_val_mo`, `ves_wgt_mo_kg`, `air_wgt_mo_kg` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/manufacturing/data.parquet` | `survey_dataset`, `frequency`, `classification_vintage`, `classification_code`, `classification_label`, `year`, `year_source`, `metric_name` | `metric_value`, `value_status`, `raw_value` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/economic_census/data.parquet` | `census_year`, `year_source`, `frequency`, `classification_vintage`, `naics_code`, `naics_label`, `napcs_code`, `napcs_label`, `units_raw` | `napcs_dol`, `napcs_dol_status`, `napcs_qshp`, `napcs_qshp_status` | `source_file`, `transform_version`, `schema_version` |
| `data/processed/wholesale/data.parquet` | `category_code`, `data_type_code`, `seasonally_adj`, `time_slot_id`, `year_month`, `period_start_date` | `cell_value`, `value_status`, `raw_value` | `source_file`, `transform_version`, `schema_version` |
