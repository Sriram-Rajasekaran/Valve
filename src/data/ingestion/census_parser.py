"""Safe U.S. Census array-of-arrays JSON parser with duplicate-header conflict detection."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


class CensusParseError(ValueError):
    """Raised when a Census JSON file fails structure, length, or duplicate-header checks."""


@dataclass(frozen=True)
class ParsedCensusTable:
    rel_path: str
    headers: List[str]
    rows: List[List[str | None]]
    removed_duplicate_columns: List[str]


def parse_census_aoa_file(path: str | Path, rel_path: str | None = None) -> ParsedCensusTable:
    fp = Path(path)
    label = rel_path or fp.as_posix()
    try:
        obj = json.loads(fp.read_text(encoding="utf-8"))
    except Exception as exc:
        raise CensusParseError(f"{label}: invalid JSON ({exc})") from exc

    if not isinstance(obj, list) or not obj:
        raise CensusParseError(f"{label}: expected non-empty JSON array-of-arrays")

    raw_header = obj[0]
    if not isinstance(raw_header, list) or not all(isinstance(c, str) for c in raw_header):
        raise CensusParseError(f"{label}: first row must be a list of string headers")

    header_len = len(raw_header)
    data_rows = obj[1:]

    for idx, row in enumerate(data_rows, start=1):
        if not isinstance(row, list) or len(row) != header_len:
            actual = len(row) if isinstance(row, list) else type(row).__name__
            raise CensusParseError(f"{label}: row {idx} length mismatch (expected {header_len}, got {actual})")

    # Group repeated header indices
    positions: Dict[str, List[int]] = defaultdict(list)
    for idx, col in enumerate(raw_header):
        positions[col].append(idx)

    keep_indices: List[int] = []
    dedup_headers: List[str] = []
    removed_dups: List[str] = []
    seen = set()

    for idx, col in enumerate(raw_header):
        if col in seen:
            removed_dups.append(col)
            continue
        seen.add(col)
        idxs = positions[col]
        if len(idxs) > 1:
            base_idx = idxs[0]
            for other_idx in idxs[1:]:
                for r_idx, row in enumerate(data_rows, start=1):
                    v1 = None if row[base_idx] is None else str(row[base_idx])
                    v2 = None if row[other_idx] is None else str(row[other_idx])
                    if v1 != v2:
                        raise CensusParseError(
                            f"{label}: conflicting duplicate header '{col}' at row {r_idx}: {v1!r} != {v2!r}"
                        )
        keep_indices.append(idx)
        dedup_headers.append(col)

    cleaned_rows: List[List[str | None]] = [
        [None if row[i] is None else str(row[i]) for i in keep_indices]
        for row in data_rows
    ]

    return ParsedCensusTable(
        rel_path=label,
        headers=dedup_headers,
        rows=cleaned_rows,
        removed_duplicate_columns=removed_dups,
    )
