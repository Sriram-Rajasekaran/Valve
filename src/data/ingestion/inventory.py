"""Recursive dataset inventory utility (read-only)."""

from __future__ import annotations

import hashlib
import os
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class FileRecord:
    rel_path: str
    filename: str
    extension: str
    size_bytes: int
    sha256: str
    is_empty_placeholder: bool


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_empty_placeholder(path: Path, size_bytes: int, ext: str) -> bool:
    if ext != "" or size_bytes > 4:
        return False
    if not path.exists():
        return size_bytes <= 2
    return path.read_bytes().strip() == b""


def inventory_git_tracked(repo_dir: str | Path) -> List[FileRecord]:
    """List exact case-sensitive files tracked in Git HEAD without altering the repo."""
    repo_path = Path(repo_dir)
    out = subprocess.check_output(
        ["git", "-C", str(repo_path), "ls-tree", "-r", "-l", "HEAD"],
        text=True,
    )
    records: List[FileRecord] = []
    for line in out.splitlines():
        if not line.strip():
            continue
        meta, rel_path = line.split("\t", 1)
        _, _, _, size_str = meta.split()
        size_bytes = int(size_str) if size_str != "-" else 0
        full_path = repo_path / rel_path
        filename = rel_path.rsplit("/", 1)[-1]
        ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
        sha256 = _sha256_file(full_path) if full_path.exists() else ""
        is_placeholder = _is_empty_placeholder(full_path, size_bytes, ext)
        records.append(
            FileRecord(
                rel_path=rel_path,
                filename=filename,
                extension=ext,
                size_bytes=size_bytes,
                sha256=sha256,
                is_empty_placeholder=is_placeholder,
            )
        )
    return records


def inventory_directory(root_dir: str | Path, exclude_dirs: tuple[str, ...] = (".git", "__pycache__", ".pytest_cache")) -> List[FileRecord]:
    """Recursively inventory files under root_dir (read-only)."""
    root = Path(root_dir)
    records: List[FileRecord] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in exclude_dirs)
        for fn in sorted(filenames):
            fp = Path(dirpath) / fn
            rel_path = fp.relative_to(root).as_posix()
            size_bytes = fp.stat().st_size
            ext = fn.rsplit(".", 1)[1].lower() if "." in fn else ""
            is_placeholder = _is_empty_placeholder(fp, size_bytes, ext)
            records.append(
                FileRecord(
                    rel_path=rel_path,
                    filename=fn,
                    extension=ext,
                    size_bytes=size_bytes,
                    sha256=_sha256_file(fp),
                    is_empty_placeholder=is_placeholder,
                )
            )
    return records


def records_to_dicts(records: List[FileRecord]) -> List[dict]:
    return [asdict(r) for r in records]
