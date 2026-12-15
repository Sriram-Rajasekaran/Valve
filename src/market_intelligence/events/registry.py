"""Sourced historical trade-policy event registry (zero invented dates, rates, or impacts)."""

from __future__ import annotations

REQUIRED_EVENT_FIELDS = (
    "event_id", "event_name", "category", "announcement_date", "effective_date",
    "end_date", "geographic_scope", "affected_hs_codes", "primary_evidence_publisher",
    "primary_evidence_url", "retrieval_date", "verified_facts",
    "potential_transmission_mechanism", "confidence_level", "validation_status",
    "limitations_and_overlaps",
)


def build_historical_event_registry() -> dict:
    events = [
        {
            "event_id": "EVT-2018-SEC232-STEEL",
            "event_name": "Proclamation 9705 — Section 232 Steel Tariff",
            "category": "trade_tariff",
            "announcement_date": "2018-03-08",
            "effective_date": "2018-03-23",
            "end_date": None,
            "geographic_scope": "US_imports_global_with_exemptions",
            "affected_hs_codes": [],
            "primary_evidence_publisher": "Federal Register / Office of the President",
            "primary_evidence_url": "https://www.federalregister.gov/documents/2018/03/15/2018-05478/adjusting-imports-of-steel-into-the-united-states",
            "retrieval_date": "2026-12-15",
            "verified_facts": "Proclamation 9705 (83 FR 11625, published 2018-03-15) imposed a 25% ad valorem tariff on covered steel mill articles effective 2018-03-23 under Section 232 of the Trade Expansion Act of 1962.",
            "potential_transmission_mechanism": "Hypothesis: higher domestic steel input costs could affect valve body/forging prices and upstream manufacturing margins. Does NOT establish direct tariff coverage of finished HS 8481 valves.",
            "confidence_level": "Verified",
            "validation_status": "fact_verified",
            "limitations_and_overlaps": "Overlaps with Proclamation 9704 (aluminum) and subsequent country-specific exemptions/quotas. Finished HS 8481 valves are not directly listed here.",
        },
        {
            "event_id": "EVT-2018-SEC232-ALUMINUM",
            "event_name": "Proclamation 9704 — Section 232 Aluminum Tariff",
            "category": "trade_tariff",
            "announcement_date": "2018-03-08",
            "effective_date": "2018-03-23",
            "end_date": None,
            "geographic_scope": "US_imports_global_with_exemptions",
            "affected_hs_codes": [],
            "primary_evidence_publisher": "Federal Register / Office of the President",
            "primary_evidence_url": "https://www.federalregister.gov/documents/2018/03/15/2018-05477/adjusting-imports-of-aluminum-into-the-united-states",
            "retrieval_date": "2026-12-15",
            "verified_facts": "Proclamation 9704 (83 FR 11619, published 2018-03-15) imposed a 10% ad valorem tariff on covered aluminum articles effective 2018-03-23 under Section 232.",
            "potential_transmission_mechanism": "Hypothesis: potential secondary input-cost effect for aluminum actuator housings/components. No direct HS 8481 finished-valve tariff asserted.",
            "confidence_level": "Verified",
            "validation_status": "fact_verified",
            "limitations_and_overlaps": "Co-occurs exactly with EVT-2018-SEC232-STEEL; subsequent exemptions/modifications apply.",
        },
        {
            "event_id": "EVT-2018-SEC301-L1",
            "event_name": "Section 301 China Tariffs — List 1 ($34B)",
            "category": "trade_tariff",
            "announcement_date": "2018-06-15",
            "effective_date": "2018-07-06",
            "end_date": None,
            "geographic_scope": "CN_to_US",
            "affected_hs_codes": [],
            "primary_evidence_publisher": "Office of the United States Trade Representative (USTR)",
            "primary_evidence_url": "https://ustr.gov/about-us/policy-offices/press-office/press-releases/2018/june/ustr-issues-tariffs-chinese-products",
            "retrieval_date": "2026-12-15",
            "verified_facts": "USTR finalized List 1 on 2018-06-15 covering 818 tariff subheadings (~$34B in Chinese imports) for an additional 25% ad valorem duty effective 2018-07-06.",
            "potential_transmission_mechanism": "Hypothesis: tariff-driven sourcing shifts, effective duty-rate increases, and potential pull-forward ordering prior to effective date.",
            "confidence_level": "Verified",
            "validation_status": "fact_verified",
            "limitations_and_overlaps": "Exact HS-10 inclusion of specific 8481* lines is left empty pending direct Federal Register annex download; do not assume all 8481 lines were covered.",
        },
        {
            "event_id": "EVT-2018-SEC301-L3",
            "event_name": "Section 301 China Tariffs — List 3",
            "category": "trade_tariff",
            "announcement_date": None,
            "effective_date": None,
            "end_date": None,
            "geographic_scope": "CN_to_US",
            "affected_hs_codes": [],
            "primary_evidence_publisher": "USTR / Federal Register",
            "primary_evidence_url": None,
            "retrieval_date": "pending_retrieval",
            "verified_facts": "Pending direct primary-source verification during Phase 3B.",
            "potential_transmission_mechanism": "Hypothesis only; not populated until official notice is archived.",
            "confidence_level": "Research_candidate",
            "validation_status": "pending_verification",
            "limitations_and_overlaps": "Primary Federal Register notice and annex not yet retrieved in this environment.",
        },
    ]
    for ev in events:
        missing = [k for k in REQUIRED_EVENT_FIELDS if k not in ev]
        assert not missing, f"Event {ev.get('event_id')} missing fields: {missing}"
    return {
        "registry_version": "1.0.0",
        "event_count": len(events),
        "events": events,
    }
