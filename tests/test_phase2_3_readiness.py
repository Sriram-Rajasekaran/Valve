"""Phase 2.3 regression tests: doc contradiction detection & Parquet embedded provenance."""

from __future__ import annotations

import re
from pathlib import Path

import pyarrow.parquet as pq

REQUIRED_META_KEYS = frozenset({
    "dataset_family",
    "schema_version",
    "transform_version",
    "vintage_status",
    "source_snapshot_date",
    "source_snapshot_date_source",
    "git_head_commit_date",
    "processing_snapshot_date",
    "processing_snapshot_date_source",
    "source_manifest_path",
    "source_file_count",
    "source_files_manifest_sha256",
})

PARQUET_SUBDIRS = [
    "trade/imports_hs10",
    "trade/exports_hs10",
    "trade/country_imports_hs10",
    "trade/port_imports_hs6",
    "trade/state_imports_hs6",
    "manufacturing",
    "economic_census",
    "wholesale",
]


def _find_contradictory_country_claims(text: str) -> list[str]:
    patterns = [
        r"\b3\s+(aggregate|bloc|summary|grouping)\b",
        r"\b21,622\b",
        r"\b21622\b",
        r"resolved via verified override",
    ]
    hits: list[str] = []
    for i, line in enumerate(text.splitlines(), 1):
        for pat in patterns:
            if re.search(pat, line, re.I):
                hits.append(f"L{i}: {line.strip()}")
    return hits


def test_doc_contradiction_detector_catches_stale_3_aggregate_claim() -> None:
    stale_sample = "236 distinct CTY_CODE values including 3 aggregate/bloc codes."
    hits = _find_contradictory_country_claims(stale_sample)
    assert len(hits) == 1


def test_active_docs_have_no_contradictory_country_or_port_claims() -> None:
    repo = Path(__file__).resolve().parents[1]
    docs = [
        "DATA_README.md",
        "docs/DATA_ENGINEERING_PLAN.md",
        "docs/REFERENCE_DATA_SOURCES.md",
        "docs/PARQUET_DATA_DICTIONARY.md",
        "docs/RECONCILIATION_RULES.md",
        "docs/PHASE2_OPERATIONS.md",
    ]
    for rel in docs:
        text = (repo / rel).read_text(encoding="utf-8")
        hits = _find_contradictory_country_claims(text)
        assert hits == [], f"Contradictions found in {rel}: {hits}"


def test_all_eight_parquet_files_have_embedded_provenance() -> None:
    repo = Path(__file__).resolve().parents[1]
    for sub in PARQUET_SUBDIRS:
        fp = repo / "data" / "processed" / sub / "data.parquet"
        assert fp.exists(), f"Missing Parquet output: {fp}"
        schema = pq.read_schema(fp)
        assert "source_file" in schema.names, f"Missing source_file column in {sub}"
        meta = {k.decode(): v.decode() for k, v in (schema.metadata or {}).items() if k != b"ARROW:schema"}
        missing = REQUIRED_META_KEYS - set(meta.keys())
        assert not missing, f"Missing provenance keys in {sub}: {missing}"
        assert len(meta["source_files_manifest_sha256"]) == 64
        assert int(meta["source_file_count"]) > 0
