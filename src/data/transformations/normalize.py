"""Reusable normalization helpers for Census trade, manufacturing, and wholesale datasets."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Tuple

_YM_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_YEAR_RE = re.compile(r"^(\d{4})$")
_FILENAME_YEAR_RE = re.compile(r"(20\d{2})")

CENSUS_SUPPRESSED_TOKENS = frozenset({"D", "S", "X", "N", "NA", "Z", "(D)", "(S)", "(X)", "(NA)", "(Z)"})
SUMMARY_CTY_CODES = {
    "-": ("world_total", "world_total"),
    "0001": ("opec_bloc", "country_group"),
    "0003": ("european_union_bloc", "country_group"),
    "0014": ("pacific_rim_group", "country_group"),
    "0017": ("cafta_dr_group", "country_group"),
    "0020": ("usmca_nafta_group", "country_group"),
    "0021": ("latin_american_republics_group", "country_group"),
    "0022": ("oecd_group", "country_group"),
    "0023": ("nato_group", "country_group"),
    "0024": ("lafta_group", "country_group"),
    "0025": ("euro_area_group", "country_group"),
    "0026": ("apec_group", "country_group"),
    "0027": ("asean_group", "country_group"),
    "0028": ("cacm_group", "country_group"),
    "1XXX": ("region_north_america", "regional_aggregate"),
    "2XXX": ("region_central_america", "regional_aggregate"),
    "3XXX": ("region_south_america", "regional_aggregate"),
    "4XXX": ("region_europe", "regional_aggregate"),
    "5XXX": ("region_asia", "regional_aggregate"),
    "6XXX": ("region_australia_oceania", "regional_aggregate"),
    "7XXX": ("region_africa", "regional_aggregate"),
}
SUMMARY_STATE_CODES = {"-": "state_total"}
_FOUR_DIGIT_RE = re.compile(r"^\d{4}$")


def parse_year_month(value: str | None) -> Tuple[str, date]:
    """Validate YYYY-MM and return (year_month, period_start_date)."""
    s = "" if value is None else str(value).strip()
    m = _YM_RE.match(s)
    if not m:
        raise ValueError(f"Invalid YYYY-MM date: {value!r}")
    year, month = int(m.group(1)), int(m.group(2))
    return s, date(year, month, 1)


def parse_numeric(value: str | None) -> Tuple[float | None, str]:
    """Parse numeric string without silently converting invalid or suppressed values to 0.

    Returns (numeric_value_or_none, status_flag) where status_flag is one of:
    'ok', 'null', 'blank', 'suppressed', 'invalid'.
    """
    if value is None:
        return None, "null"
    s = str(value).strip()
    if s == "":
        return None, "blank"
    if s in CENSUS_SUPPRESSED_TOKENS:
        return None, "suppressed"
    cleaned = s.replace(",", "")
    try:
        dec = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric value: {value!r}") from exc
    return float(dec), "ok"


def parse_numeric_safe(value: str | None) -> Tuple[float | None, str]:
    """Same as parse_numeric, but returns (None, 'invalid') instead of raising."""
    try:
        return parse_numeric(value)
    except ValueError:
        return None, "invalid"


def classify_cty_summary(cty_code: str | None) -> Tuple[bool, str]:
    code = "" if cty_code is None else str(cty_code).strip()
    if code in SUMMARY_CTY_CODES:
        return True, SUMMARY_CTY_CODES[code][0]
    return False, "country_detail"


def classify_cty_entity(
    cty_code: str | None,
    cty_name: str | None = "",
    grouping_ref: dict | None = None,
) -> Tuple[bool, str, str, str]:
    """Return (is_summary_row, summary_type, entity_type, reference_status)."""
    code = "" if cty_code is None else str(cty_code).strip()
    name = "" if cty_name is None else str(cty_name).strip()

    if grouping_ref and code in grouping_ref:
        info = grouping_ref[code]
        return (
            bool(info.get("is_summary_row", True)),
            str(info["summary_type"]),
            str(info["entity_type"]),
            "verified_grouping_reference",
        )
    if code in SUMMARY_CTY_CODES:
        sum_type, ent_type = SUMMARY_CTY_CODES[code]
        return True, sum_type, ent_type, "verified_grouping_reference"
    # Official 4-digit individual country code with non-empty source name (excluding 0XXX grouping family)
    if _FOUR_DIGIT_RE.match(code) and not code.startswith("0") and name:
        return False, "country_detail", "individual_country", "source_named_country"
    return False, "unknown_unresolved", "unknown_unresolved", "unresolved"


def classify_port_entity(
    port_code: str | None,
    port_name: str | None = "",
    verified_overrides: dict | None = None,
) -> Tuple[bool, str, str, str]:
    """Return (is_summary_row, summary_type, entity_type, reference_status)."""
    code = "" if port_code is None else str(port_code).strip()
    name = "" if port_name is None else str(port_name).strip()

    if code == "-":
        return True, "port_total", "port_aggregate", "verified_aggregate_code"
    if _FOUR_DIGIT_RE.match(code) and code.endswith("00"):
        return True, "district_aggregate", "district_code", "unresolved_district_check"
    if _FOUR_DIGIT_RE.match(code) and name:
        return False, "port_detail", "individual_port", "source_named_port"
    if verified_overrides and code in verified_overrides:
        return False, "port_detail", "individual_port", "verified_schedule_d_override"
    return False, "unknown_unresolved", "unknown_unresolved", "unresolved_blank_source_name"


def classify_state_summary(state_code: str | None) -> Tuple[bool, str]:
    code = "" if state_code is None else str(state_code).strip()
    if code in SUMMARY_STATE_CODES:
        return True, SUMMARY_STATE_CODES[code]
    return False, "state_detail"


def infer_year_from_filename(filename: str) -> Tuple[int | None, str]:
    """Infer 4-digit year from filename with explicit provenance tag."""
    m = _FILENAME_YEAR_RE.search(filename)
    if m:
        return int(m.group(1)), "inferred_from_filename"
    return None, "missing"


def validate_year(value: str | None) -> int:
    s = "" if value is None else str(value).strip()
    if not _YEAR_RE.match(s):
        raise ValueError(f"Invalid 4-digit year: {value!r}")
    return int(s)
