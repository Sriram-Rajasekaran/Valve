# Historical Event Intelligence Plan

**Date:** `2026-12-15`  
**Status:** Schema & Evidence Standard (No unverified event impact percentages assumed)

---

## 1. Five-Layer Epistemic Separation (Mandatory)

Every event record and downstream analysis must strictly separate:
1. **Verified historical facts:** Official policy announcements, effective dates, scope, HS codes (cited to Federal Register / USTR / CBP / EIA).
2. **Observed market movements:** Measured changes in trade value, duty, quantity, or macro series around the event window.
3. **Hypothesized transmission mechanisms:** Domain reasoning explaining *how* an event *could* affect valve trade or demand (e.g., pull-forward buying ahead of tariffs, supply-chain rerouting).
4. **Measured historical associations:** Statistical results from `relationship_validation.parquet` (with sample size, lag, confounding caveats).
5. **Known-future scenario assumptions:** User-specified "what-if" parameters for later forecasting phases (never mixed into historical facts).

> [!CAUTION]
> **No automatic causal claims.** Never assume an import tariff automatically produces a fixed percentage change in valve demand simply because both occurred in the same period.

---

## 2. Event Taxonomy

| Category | Examples | Typical Primary Source |
|---|---|---|
| `trade_tariff` | Section 301 China tariffs (Lists 1–4A), Section 232 steel/aluminum tariffs | USTR, Federal Register, CBP CSMS |
| `trade_restriction` | Sanctions, export controls, anti-dumping / countervailing duty orders | BIS, OFAC, USITC |
| `infrastructure_policy` | Federal infrastructure/energy/water investment legislation | Congress.gov, EPA, DOE |
| `energy_shock` | Oil price collapses, refinery outages, geopolitical supply shocks | U.S. EIA, IEA |
| `supply_chain_disruption` | Port congestion, canal blockages, COVID-19 manufacturing shutdowns | Freight/port authorities, NY Fed GSCPI |
| `industrial_capacity` | Verified major refinery, LNG, or petrochemical capacity changes | U.S. EIA, company/public filings |

---

## 3. Required Event Schema (`historical_event_registry.json`)

| Field | Description |
|---|---|
| `event_id` | Stable unique identifier (e.g., `EVT-2018-SEC301-L1`) |
| `event_name` | Official descriptive title |
| `event_category` | From taxonomy above |
| `announcement_date` | Date publicly announced (`YYYY-MM-DD`) — **critical for point-in-time forecasting!** |
| `effective_date` | Date legally/operationally effective (`YYYY-MM-DD`) |
| `end_date` | Termination/expiration date (`YYYY-MM-DD` or `null` if ongoing) |
| `geographic_scope` | Countries/regions affected (e.g., `CN`, `US`, `Global`) |
| `affected_hs_codes` | Exact affected HS codes where officially listed (or `[]` if broad) |
| `affected_industries` | Target industries (`Oil & Gas`, `Refineries`, etc.) |
| `potentially_affected_valve_families` | Candidate families with confidence tag |
| `primary_evidence_source` | Publisher + official URL + retrieval date |
| `historical_analogues` | Related `event_id` references |
| `expected_transmission_mechanism` | Explicitly labeled hypothesis (pull-forward, substitution, cost pass-through) |
| `evidence_strength` | `high` / `medium` / `low` |
| `confidence_level` | `Verified` / `Partial` / `Research_candidate` |
| `validation_status` | `fact_verified` / `pending_verification` / `archived` |

---

## 4. Event-Window Validation Rules

- Always analyze **both** `announcement_date` (to capture front-running/pull-forward) and `effective_date` (to capture post-implementation shifts).
- Use `Data/processed/trade/imports_hs10` **effective duty rate** (`cal_dut_mo / dut_val_mo`) to verify whether tariff events actually show up in observed customs duty collections!
- Record pre-window, transition window, and post-window baselines explicitly alongside confounding macro events occurring in the same period.
