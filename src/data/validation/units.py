"""Mixed-unit validation utility (prevents summing NO and KG together)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, asdict
from typing import Dict, Iterable, List


@dataclass(frozen=True)
class UnitValidationResult:
    unit_column: str
    unit_counts: Dict[str, int]
    is_mixed: bool

    def to_dict(self) -> dict:
        return asdict(self)


def validate_units(header: List[str], rows: Iterable[List[str]], unit_col: str = "UNIT_QY1") -> UnitValidationResult | None:
    """Inspect UNIT_QY1 distribution; flags mixed units to prevent invalid aggregation."""
    if unit_col not in header:
        return None
    idx = header.index(unit_col)
    counts: Counter = Counter()
    for row in rows:
        if idx < len(row):
            counts[str(row[idx]).strip() or "<EMPTY>"] += 1
    non_empty_units = [u for u in counts if u != "<EMPTY>"]
    return UnitValidationResult(
        unit_column=unit_col,
        unit_counts=dict(counts),
        is_mixed=len(non_empty_units) > 1,
    )
