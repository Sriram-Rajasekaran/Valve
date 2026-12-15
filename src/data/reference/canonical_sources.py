"""Canonical source classification and mapping (no raw files modified)."""

from __future__ import annotations

FAILED_API_FILES = frozenset({
    "Data/aies,asm/asm_ind_shipments_test.json",
    "Data/aies,asm/ecn2017_lines.json",
    "Data/aies,asm/ecn2022_lines.json",
})

PLACEHOLDER_FILES = frozenset({
    "Data/imports/json",
    "Data/exports/json2",
    "Data/aies,asm/json3",
    "trade_geo/json4",
    "S&PC/json5",
})


def classify_canonical_role(rel_path: str) -> str:
    """Return canonical dataset role for a repository-relative path."""
    if rel_path in PLACEHOLDER_FILES:
        return "placeholder"
    if rel_path in FAILED_API_FILES:
        return "invalid_api_response"
    if rel_path == "README.md":
        return "documentation"
    if rel_path == "Data/aies,asm/_catalog.json":
        return "reference_metadata"
    if rel_path.startswith("Data/imports/"):
        return "canonical_trade_imports_hs10"
    if rel_path.startswith("data/"):
        return "duplicate_of_Data_imports"
    if rel_path.startswith("Data/exports/"):
        return "canonical_trade_exports_hs10"
    if rel_path.startswith("S&PC/country_"):
        return "canonical_trade_country_hs10"
    if rel_path.startswith("S&PC/port_"):
        return "canonical_trade_port_hs6"
    if rel_path.startswith("S&PC/state_"):
        return "canonical_trade_state_hs6"
    if "/" not in rel_path and rel_path.startswith("port_"):
        return "duplicate_of_SPC_port"
    if "/" not in rel_path and rel_path.startswith("state_"):
        return "duplicate_of_SPC_state"
    if rel_path.startswith("Data/aies,asm/") and rel_path.endswith(".json"):
        return "canonical_census_market_proxy"
    return "unclassified"


def is_canonical_data_file(rel_path: str) -> bool:
    return classify_canonical_role(rel_path).startswith("canonical_")
