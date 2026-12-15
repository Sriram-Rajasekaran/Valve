"""Monthly time-series continuity validator."""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Iterable, List

_YM_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


@dataclass(frozen=True)
class ContinuityResult:
    min_month: str
    max_month: str
    observed_count: int
    expected_count: int
    missing_months: List[str]
    invalid_values: List[str]

    @property
    def is_continuous(self) -> bool:
        return not self.missing_months and not self.invalid_values

    def to_dict(self) -> dict:
        d = asdict(self)
        d["is_continuous"] = self.is_continuous
        return d


def _month_range(start_ym: str, end_ym: str) -> List[str]:
    y, m = map(int, start_ym.split("-"))
    ey, em = map(int, end_ym.split("-"))
    out: List[str] = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def check_monthly_continuity(values: Iterable[str]) -> ContinuityResult:
    """Validate YYYY-MM continuity without mutating inputs."""
    valid = set()
    invalid: List[str] = []
    for raw in values:
        s = "" if raw is None else str(raw).strip()
        if _YM_RE.match(s):
            valid.add(s)
        else:
            invalid.append(s)

    if not valid:
        return ContinuityResult("", "", 0, 0, [], invalid)

    start_ym = min(valid)
    end_ym = max(valid)
    expected = _month_range(start_ym, end_ym)
    missing = [ym for ym in expected if ym not in valid]
    return ContinuityResult(
        min_month=start_ym,
        max_month=end_ym,
        observed_count=len(valid),
        expected_count=len(expected),
        missing_months=missing,
        invalid_values=sorted(set(invalid)),
    )
