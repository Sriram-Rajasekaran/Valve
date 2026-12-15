"""Point-in-time leakage and publication-delay controls."""

from __future__ import annotations

from datetime import date, timedelta


def is_event_known_at_origin(announcement_date: str | None, origin_date: str) -> bool:
    """Only events announced on or before origin_date are known at that forecast origin."""
    if not announcement_date:
        return False
    return date.fromisoformat(announcement_date) <= date.fromisoformat(origin_date)


def is_period_available_at_origin(
    period_end_date: str,
    origin_date: str,
    publication_delay_days: int = 42,
) -> bool:
    """Return True only when period_end + publication_delay <= origin_date."""
    available_on = date.fromisoformat(period_end_date) + timedelta(days=publication_delay_days)
    return available_on <= date.fromisoformat(origin_date)


def vintage_disclosure() -> dict:
    return {
        "vintage_status": "single_snapshot_revised_no_alfred",
        "real_time_leakage_free_backtest_supported": False,
        "disclosure": "Historical figures reflect a single revised Census snapshot; ALFRED/vintage archives are unavailable.",
    }
