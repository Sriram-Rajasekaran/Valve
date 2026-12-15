"""Exact duplicate-file detection based on content SHA-256."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from src.data.ingestion.inventory import FileRecord


def find_duplicate_groups(records: List[FileRecord]) -> Dict[str, List[str]]:
    """Return mapping of sha256 -> sorted list of relative paths for duplicates only."""
    by_hash: Dict[str, List[str]] = defaultdict(list)
    for rec in records:
        if rec.sha256:
            by_hash[rec.sha256].append(rec.rel_path)
    return {h: sorted(paths) for h, paths in by_hash.items() if len(paths) > 1}


def summarize_duplicates(records: List[FileRecord]) -> dict:
    groups = find_duplicate_groups(records)
    redundant_file_count = sum(len(paths) - 1 for paths in groups.values())
    return {
        "duplicate_group_count": len(groups),
        "redundant_file_count": redundant_file_count,
        "groups": groups,
    }
