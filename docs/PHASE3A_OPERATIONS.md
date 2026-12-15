# Phase 3A Operations Guide

## Running the Market Intelligence Pipeline

```powershell
$env:PYTHONPATH = "D:\Valve\repo"
python -m src.market_intelligence.pipeline --repo D:\Valve\repo
```

## Running Tests

```powershell
$env:PYTHONPATH = "D:\Valve\repo"
python -m pytest D:\Valve\repo\tests -v
```

## Outputs (`Data/market_intelligence/`)
- `market_indicator_registry.json` — 11 indicators (7 available, 4 external candidates not retrieved)
- `product_family_mapping.json` — 6 HS-6 records (`848180` and `848190` remain `Unmapped`)
- `industry_mapping.json` — 6 customer-industry NAICS proxy records
- `historical_event_registry.json` — 4 events (3 primary-source verified, 1 `pending_verification`)
- `market_activity.parquet` — 148,635 long-form rows (19 metrics)
- `relationship_validation.parquet` — 10 non-causal correlation / event-window rows
- `validation_report.json` — mirror of `reports/phase3a_validation_report.json`
