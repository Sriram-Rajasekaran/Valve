"""Atomic, deterministic PyArrow Parquet writer with validation before promotion."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Dict, List

import pyarrow as pa
import pyarrow.parquet as pq


def write_parquet_atomic(
    table: pa.Table,
    target_dir: str | Path,
    filename: str = "data.parquet",
    sort_keys: List[str] | None = None,
    metadata: Dict[str, str] | None = None,
) -> Path:
    """Write a PyArrow table deterministically to a temp location, validate, and promote."""
    if sort_keys:
        valid_keys = [k for k in sort_keys if k in table.column_names]
        if valid_keys:
            sort_spec = [(k, "ascending") for k in valid_keys]
            table = table.sort_by(sort_spec)

    if metadata:
        existing = table.schema.metadata or {}
        merged = dict(existing)
        for k, v in metadata.items():
            merged[k.encode("utf-8")] = str(v).encode("utf-8")
        table = table.replace_schema_metadata(merged)

    dest_dir = Path(target_dir)
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix=".tmp_parquet_", dir=str(dest_dir.parent)))
    tmp_file = tmp_root / filename
    final_file = dest_dir / filename

    try:
        pq.write_table(table, tmp_file, compression="snappy", use_dictionary=True)
        # Validate written file before promoting
        check = pq.read_table(tmp_file)
        if check.num_rows != table.num_rows or check.num_columns != table.num_columns:
            raise RuntimeError(
                f"Parquet validation failed for {filename}: "
                f"wrote ({table.num_rows}, {table.num_columns}), read ({check.num_rows}, {check.num_columns})"
            )
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp_file), str(final_file))
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    return final_file
