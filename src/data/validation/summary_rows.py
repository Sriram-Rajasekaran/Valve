"""Embedded summary and economic-bloc row detection."""

from __future__ import annotations

from collections import Counter
from typing import Dict, Iterable, List

SUMMARY_CTY_CODES = frozenset({"-", "0001", "0003"})  # World total, OPEC, European Union
SUMMARY_STATE_CODES = frozenset({"-"})


def detect_summary_rows(header: List[str], rows: Iterable[List[str]]) -> Dict[str, Dict[str, int]]:
    """Count embedded summary/bloc rows by column and code."""
    col_indices = {}
    for idx, col in enumerate(header):
        if col in ("CTY_CODE", "STATE") and col not in col_indices:
            col_indices[col] = idx

    findings: Dict[str, Counter] = {c: Counter() for c in col_indices}
    for row in rows:
        for col, idx in col_indices.items():
            if idx >= len(row):
                continue
            val = str(row[idx]).strip()
            if col == "CTY_CODE" and val in SUMMARY_CTY_CODES:
                findings[col][val] += 1
            elif col == "STATE" and val in SUMMARY_STATE_CODES:
                findings[col][val] += 1

    return {col: dict(cnt) for col, cnt in findings.items() if cnt}
