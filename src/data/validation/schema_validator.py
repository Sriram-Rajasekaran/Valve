"""JSON schema and header validation utility (read-only)."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class SchemaValidationResult:
    rel_path: str
    is_valid_json: bool
    format_type: str
    row_count: int
    columns: List[str]
    duplicate_columns: List[str]
    error: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def validate_json_file(path: str | Path, rel_path: str | None = None) -> SchemaValidationResult:
    fp = Path(path)
    label = rel_path or fp.as_posix()
    try:
        obj = json.loads(fp.read_text(encoding="utf-8"))
    except Exception as exc:
        return SchemaValidationResult(
            rel_path=label,
            is_valid_json=False,
            format_type="invalid",
            row_count=0,
            columns=[],
            duplicate_columns=[],
            error=str(exc),
        )

    if isinstance(obj, list) and obj and isinstance(obj[0], list) and all(isinstance(c, str) for c in obj[0]):
        header = list(obj[0])
        counts = Counter(header)
        dup_cols = sorted(col for col, cnt in counts.items() if cnt > 1)
        return SchemaValidationResult(
            rel_path=label,
            is_valid_json=True,
            format_type="census_array_of_arrays",
            row_count=len(obj) - 1,
            columns=header,
            duplicate_columns=dup_cols,
        )

    if isinstance(obj, dict):
        keys = list(obj.keys())
        ds_len = len(obj["dataset"]) if isinstance(obj.get("dataset"), list) else 1
        return SchemaValidationResult(
            rel_path=label,
            is_valid_json=True,
            format_type="json_object",
            row_count=ds_len,
            columns=keys,
            duplicate_columns=[],
        )

    return SchemaValidationResult(
        rel_path=label,
        is_valid_json=True,
        format_type=type(obj).__name__,
        row_count=len(obj) if isinstance(obj, list) else 1,
        columns=[],
        duplicate_columns=[],
    )
