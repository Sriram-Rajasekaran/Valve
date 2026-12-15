"""Phase 2.4 independent provenance-manifest verification & date-semantics tests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

PARQUET_PATHS = {
    "imports_hs10": "Data/processed/trade/imports_hs10/data.parquet",
    "exports_hs10": "Data/processed/trade/exports_hs10/data.parquet",
    "country_imports_hs10": "Data/processed/trade/country_imports_hs10/data.parquet",
    "port_imports_hs6": "Data/processed/trade/port_imports_hs6/data.parquet",
    "state_imports_hs6": "Data/processed/trade/state_imports_hs6/data.parquet",
    "manufacturing": "Data/processed/manufacturing/data.parquet",
    "economic_census": "Data/processed/economic_census/data.parquet",
    "wholesale": "Data/processed/wholesale/data.parquet",
}


def _recompute_sha256(entries: list[dict]) -> str:
    h = hashlib.sha256()
    for entry in sorted(entries, key=lambda e: e["rel_path"]):
        h.update(f"{entry['rel_path']}:{entry['sha256']}\n".encode("utf-8"))
    return h.hexdigest()


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_persisted_manifest_matches_all_eight_parquet_files_and_raw_disk() -> None:
    repo = Path(__file__).resolve().parents[1]
    manifest_path = repo / "Data" / "processed" / "source_manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # Verify honest date semantics
    assert manifest["source_snapshot_date"] == "unknown"
    assert manifest["source_snapshot_date_source"] == "census_extraction_date_not_recorded"
    assert manifest["git_head_commit_date"] == "2026-12-10"
    assert manifest["processing_snapshot_date_source"] == "pipeline_run_date_utc"

    for family, rel_parquet in PARQUET_PATHS.items():
        fam_doc = manifest["families"][family]
        entries = fam_doc["files"]
        assert len(entries) == fam_doc["source_file_count"] > 0

        # Recompute manifest hash from persisted entries
        recomputed = _recompute_sha256(entries)
        assert recomputed == fam_doc["manifest_sha256"], f"Manifest hash mismatch for {family}"

        # Verify every source file exists on disk and matches recorded SHA-256
        for entry in entries:
            raw_fp = repo / entry["rel_path"]
            assert raw_fp.exists(), f"Missing source file: {entry['rel_path']}"
            assert _file_sha256(raw_fp) == entry["sha256"], f"Raw SHA mismatch: {entry['rel_path']}"

        # Compare against Parquet embedded schema metadata
        schema = pq.read_schema(repo / rel_parquet)
        meta = {k.decode(): v.decode() for k, v in (schema.metadata or {}).items() if k != b"ARROW:schema"}
        assert meta["source_files_manifest_sha256"] == recomputed
        assert int(meta["source_file_count"]) == len(entries)
        assert meta["source_snapshot_date"] == "unknown"
        assert meta["git_head_commit_date"] == "2026-12-10"
        assert meta["source_manifest_path"] == "Data/processed/source_manifest.json"
