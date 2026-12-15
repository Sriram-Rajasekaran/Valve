"""Evidence-based HS 8481 -> industrial valve product-family mapping."""

from __future__ import annotations

ALLOWED_CONFIDENCE = frozenset({"Verified", "Strong proxy", "Weak proxy", "Unmapped"})


def build_product_family_mapping() -> dict:
    """Build HS-6 heading-level mapping leaving 848180* and 848190* honestly Unmapped."""
    records = [
        {
            "source_system": "HS6",
            "source_code": "848110",
            "official_source_description": "Pressure-reducing valves",
            "target_family": "Control",
            "confidence_level": "Strong proxy",
            "mapping_rationale": "Pressure-reducing valves overlap with control-valve applications, but do not cover all automated/modulating control valves.",
            "evidence_publisher": "USITC / U.S. Census Bureau",
            "evidence_url": "https://hts.usitc.gov/",
            "retrieval_date": "2026-12-15",
            "classification_vintage": "HS 8481 heading (line-level HTS-10 text pending)",
            "limitations": "4 import / 4 export HS-10 codes inside 848110; verify individual 10-digit lines before upgrading.",
        },
        {
            "source_system": "HS6",
            "source_code": "848120",
            "official_source_description": "Valves for oleohydraulic or pneumatic transmissions",
            "target_family": "Unmapped",
            "confidence_level": "Weak proxy",
            "mapping_rationale": "Fluid-power transmission valves are specialized hydraulic/pneumatic components distinct from process gate/ball/butterfly/control/safety/check valves.",
            "evidence_publisher": "USITC / U.S. Census Bureau",
            "evidence_url": "https://hts.usitc.gov/",
            "retrieval_date": "2026-12-15",
            "classification_vintage": "HS 8481 heading (line-level HTS-10 text pending)",
            "limitations": "8 import / 8 export HS-10 codes; keep separate from process valve family totals.",
        },
        {
            "source_system": "HS6",
            "source_code": "848130",
            "official_source_description": "Check (non-return) valves",
            "target_family": "Check",
            "confidence_level": "Strong proxy",
            "mapping_rationale": "Direct HS-6 subheading match for check (non-return) valves; pending 10-digit line verification before marking Verified.",
            "evidence_publisher": "USITC / U.S. Census Bureau",
            "evidence_url": "https://hts.usitc.gov/",
            "retrieval_date": "2026-12-15",
            "classification_vintage": "HS 8481 heading (line-level HTS-10 text pending)",
            "limitations": "5 import / 5 export HS-10 codes; line-level material/size splits pending retrieval.",
        },
        {
            "source_system": "HS6",
            "source_code": "848140",
            "official_source_description": "Safety or relief valves",
            "target_family": "Safety",
            "confidence_level": "Strong proxy",
            "mapping_rationale": "Direct HS-6 subheading match for safety or relief valves; pending 10-digit line verification before marking Verified.",
            "evidence_publisher": "USITC / U.S. Census Bureau",
            "evidence_url": "https://hts.usitc.gov/",
            "retrieval_date": "2026-12-15",
            "classification_vintage": "HS 8481 heading (line-level HTS-10 text pending)",
            "limitations": "1 import / 1 export HS-10 code; confirm exact HTS-10 wording.",
        },
        {
            "source_system": "HS6",
            "source_code": "848180",
            "official_source_description": "Other appliances (taps, cocks, valves, incl. gate, ball, butterfly, globe, radiator valves)",
            "target_family": "Unmapped",
            "confidence_level": "Unmapped",
            "mapping_rationale": "Basket mixes Gate, Ball, Butterfly, globe, taps, cocks, and residential/radiator valves. Must NOT be assigned to a single family at HS-6 level.",
            "evidence_publisher": "USITC / U.S. Census Bureau",
            "evidence_url": "https://hts.usitc.gov/",
            "retrieval_date": "pending_retrieval",
            "classification_vintage": "HS 8481 heading (35 import / 32 export HS-10 lines unretrieved)",
            "limitations": "Gate, Ball, and Butterfly remain Unmapped until authoritative 10-digit USITC descriptions are archived.",
        },
        {
            "source_system": "HS6",
            "source_code": "848190",
            "official_source_description": "Parts thereof (bodies, seats, stems, plugs)",
            "target_family": "Unmapped",
            "confidence_level": "Unmapped",
            "mapping_rationale": "Aftermarket and OEM valve parts across multiple valve families; cannot be allocated to a single family.",
            "evidence_publisher": "USITC / U.S. Census Bureau",
            "evidence_url": "https://hts.usitc.gov/",
            "retrieval_date": "2026-12-15",
            "classification_vintage": "HS 8481 heading (8 import / 3 export HS-10 lines)",
            "limitations": "Track separately as a valve-parts indicator.",
        },
    ]
    for r in records:
        assert r["confidence_level"] in ALLOWED_CONFIDENCE
    return {
        "mapping_version": "1.0.0",
        "target_families": ["Gate", "Ball", "Butterfly", "Control", "Safety", "Check"],
        "confidence_taxonomy": sorted(ALLOWED_CONFIDENCE),
        "records": records,
    }
