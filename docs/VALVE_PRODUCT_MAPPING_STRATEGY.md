# Valve Product & Industry Mapping Strategy

**Date:** `2026-12-15`  
**Status:** Design Framework (Official 10-digit USITC HTS/Schedule B text downloads pending)  
**Access Note:** HS-6 official subheading scope verified against `hts.usitc.gov` / `census.gov` references on `2026-12-15`.

---

## 1. Confidence Taxonomy (Mandatory)

| Confidence Level | Definition | Permitted Analytical Use |
|---|---|---|
| **`Verified`** | Exact legal text of the official HS/HTS/Schedule B or NAICS code matches the target valve family/industry. | Direct reporting & target-specific modeling. |
| **`Strong proxy`** | Official description covers the target family plus minor closely related items, with dominant overlap. | Labeled proxy analytics & candidate covariate testing. |
| **`Weak proxy`** | Broad basket mixing the target family with unrelated products or downstream industries. | Macro context only; **never** report as family-specific volume. |
| **`Unmapped`** | Insufficient evidence or ambiguous basket (e.g., parts or mixed "other" categories). | Excluded from family-level totals; tracked explicitly. |

---

## 2. Actual Repository HS 8481 Breakdown (Verified Counts)

Heading **8481**: *Taps, cocks, valves and similar appliances for pipes, boiler shells, tanks, vats or the like, including pressure-reducing valves and thermostatically controlled valves; parts thereof.*

| HS-6 Subheading | Import HS-10 Codes | Export HS-10 Codes | Official Subheading Scope | Preliminary Mapping Assessment |
|---|---:|---:|---|---|
| **`848110`** | 4 | 4 | Pressure-reducing valves | **`Strong proxy`** for **Control valves** (verify each 10-digit line before upgrading). |
| **`848120`** | 8 | 8 | Valves for oleohydraulic or pneumatic transmissions | **`Weak proxy`** / fluid-power specialized — distinct from standard industrial process valves. |
| **`848130`** | 5 | 5 | Check (non-return) valves | **`Verified`** candidate for **Check valves** (verify 10-digit material/size splits). |
| **`848140`** | 1 | 1 | Safety or relief valves | **`Verified`** candidate for **Safety valves**. |
| **`848180`** | 35 | 32 | Other appliances (*gate, ball, butterfly, globe, taps, cocks, radiator valves, etc.*) | **DO NOT map at HS-6!** Requires **individual 10-digit USITC HTS/Schedule B text** inspection. |
| **`848190`** | 8 | 3 | Parts thereof (bodies, seats, stems, plugs) | **`Unmapped`** to a single valve family (aftermarket/spare-parts indicator). |

*(Total: **61** import HS-10 codes, **53** export HS-10 codes, **49** overlapping. Do not force `848180` or `848190` into Gate/Ball/Butterfly without line-by-line USITC text verification.)*

---

## 3. Target Valve Families Coverage Plan

- **Check valves** → `848130*` (strong direct subheading match; verify 10-digit lines).
- **Safety valves** → `848140*` (direct subheading match).
- **Control valves** → `848110*` (pressure-reducing, partial proxy) + specific `848180*` lines once retrieved.
- **Gate valves, Ball valves, Butterfly valves** → reside inside **`848180*`** (`35` import / `32` export codes). Status: **`Unmapped` until official USITC HTS-10 / Schedule B descriptions are downloaded and archived.**

---

## 4. Target Customer Industries Mapping Strategy

Public U.S. Census trade data **does not record the end-customer industry** of an imported/exported valve. Therefore:
- Industry linkage uses **NAICS classification proxies** (requiring official HS↔NAICS concordance, currently `pending_retrieval`):
  - **Oil & Gas** (`NAICS 211*`, `213111`/`213112`) — **`Weak proxy`** until paired with rig count/energy prices.
  - **Refineries** (`NAICS 324110`) — **`Weak proxy`**.
  - **Petrochemical Plants** (`NAICS 325110`, `32519*`) — **`Weak proxy`**.
  - **Power Plants** (`NAICS 2211*`) — **`Weak proxy`**.
  - **Water Treatment Facilities** (`NAICS 221310`, `221320`) — **`Weak proxy`**.
  - **Industrial Manufacturing** (`NAICS 31`–`33`, incl. `33291` valve mfg.) — **`Strong proxy`** for broad macro context only.

---

## 5. Required Mapping Schema (`product_family_mapping.json` / `industry_mapping.json`)

Every record must contain:
`source_system`, `source_code`, `source_description`, `target_category`, `mapping_rationale`, `evidence_source`, `evidence_url`, `confidence_level`, `effective_date`, `classification_vintage`, `limitations`.

**Unmapped Policy:** Any code lacking authoritative evidence stays explicitly marked `Unmapped` and is excluded from family-specific aggregations so totals are never silently distorted.
