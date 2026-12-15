"""Customer-industry NAICS proxy mapping (explicitly flags no end-customer visibility in trade data)."""

from __future__ import annotations

TRADE_LIMIT_NOTE = (
    "Public U.S. Census trade data does NOT identify the actual end customer or end-customer industry. "
    "Do not allocate imported valve values to customer industries without defensible evidence."
)


def build_industry_mapping() -> dict:
    records = [
        {
            "target_industry": "Oil & Gas",
            "proxy_naics_codes": ["211", "213111", "213112"],
            "confidence_level": "Weak proxy",
            "mapping_rationale": "Upstream extraction and support activities consume industrial valves; NAICS output does not equal valve demand.",
            "evidence_url": "https://www.census.gov/naics/",
            "limitations": TRADE_LIMIT_NOTE,
        },
        {
            "target_industry": "Refineries",
            "proxy_naics_codes": ["324110"],
            "confidence_level": "Weak proxy",
            "mapping_rationale": "Petroleum refineries are major users of process/safety/control valves; industry revenue tracks price more than valve capex.",
            "evidence_url": "https://www.census.gov/naics/",
            "limitations": TRADE_LIMIT_NOTE,
        },
        {
            "target_industry": "Petrochemical Plants",
            "proxy_naics_codes": ["325110", "32519"],
            "confidence_level": "Weak proxy",
            "mapping_rationale": "Petrochemical manufacturing uses corrosion-resistant process valves.",
            "evidence_url": "https://www.census.gov/naics/",
            "limitations": TRADE_LIMIT_NOTE,
        },
        {
            "target_industry": "Power Plants",
            "proxy_naics_codes": ["2211"],
            "confidence_level": "Weak proxy",
            "mapping_rationale": "Electric power generation uses high-pressure steam, safety, and control valves.",
            "evidence_url": "https://www.census.gov/naics/",
            "limitations": TRADE_LIMIT_NOTE,
        },
        {
            "target_industry": "Water Treatment Facilities",
            "proxy_naics_codes": ["221310", "221320"],
            "confidence_level": "Weak proxy",
            "mapping_rationale": "Water supply and sewage treatment facilities use gate, butterfly, and check valves.",
            "evidence_url": "https://www.census.gov/naics/",
            "limitations": TRADE_LIMIT_NOTE,
        },
        {
            "target_industry": "Industrial Manufacturing",
            "proxy_naics_codes": ["31-33", "33291"],
            "confidence_level": "Strong proxy",
            "mapping_rationale": "Broad manufacturing activity and domestic metal valve manufacturing (NAICS 33291) provide macro context only.",
            "evidence_url": "https://www.census.gov/naics/",
            "limitations": TRADE_LIMIT_NOTE,
        },
    ]
    return {
        "mapping_version": "1.0.0",
        "concordance_status": "hs_to_naics_pending_retrieval",
        "records": records,
    }
