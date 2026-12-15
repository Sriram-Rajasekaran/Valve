"""Reference-data registry loader, HS validation, and exact many-to-many concordance helpers."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

_HS10_RE = re.compile(r"^\d{10}$")
_HS6_RE = re.compile(r"^\d{6}$")


def load_reference_registry(repo_dir: str | Path) -> dict:
    path = Path(repo_dir) / "data" / "reference" / "reference_registry.json"
    if not path.exists():
        return {"registry_version": "missing", "sources": []}
    return json.loads(path.read_text(encoding="utf-8"))


def load_port_overrides(repo_dir: str | Path) -> Dict[str, str]:
    """Return ONLY verified overrides explicitly marked apply=true."""
    path = Path(repo_dir) / "data" / "reference" / "verified_port_overrides.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("apply_in_pipeline") is False:
        return {}
    out: Dict[str, str] = {}
    for code, info in data.get("overrides", {}).items():
        if info.get("status") == "verified" and info.get("apply") is True and info.get("port_name"):
            out[str(code)] = str(info["port_name"])
    return out


def load_country_grouping_reference(repo_dir: str | Path) -> Dict[str, dict]:
    """Load official Census country-grouping & regional aggregate reference."""
    path = Path(repo_dir) / "data" / "reference" / "country_grouping_reference.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): dict(v) for k, v in data.get("codes", {}).items()}


def summarize_reference_coverage(repo_dir: str | Path) -> dict:
    reg = load_reference_registry(repo_dir)
    sources = reg.get("sources", [])
    by_status: Dict[str, int] = defaultdict(int)
    pending: List[str] = []
    for s in sources:
        st = s.get("status", "unknown")
        by_status[st] += 1
        if st == "pending_retrieval":
            pending.append(s["reference_id"])
    return {
        "registry_version": reg.get("registry_version"),
        "total_references": len(sources),
        "status_counts": dict(sorted(by_status.items())),
        "pending_references": pending,
        "sources": sources,
    }


def validate_hs10_code(code: str) -> bool:
    return bool(_HS10_RE.match(str(code).strip()))


def validate_hs6_code(code: str) -> bool:
    return bool(_HS6_RE.match(str(code).strip()))


def hs10_to_hs6(hs10_code: str) -> str:
    s = str(hs10_code).strip()
    if not validate_hs10_code(s):
        raise ValueError(f"Invalid HS-10 code: {hs10_code!r}")
    return s[:6]


def build_exact_concordance_map(pairs: List[Tuple[str, str]]) -> Dict[str, List[str]]:
    """Build exact many-to-many concordance mapping without forcing 1:1 or fuzzy matching."""
    mapping: Dict[str, set[str]] = defaultdict(set)
    for src, dst in pairs:
        s = str(src).strip()
        d = str(dst).strip()
        if s and d:
            mapping[s].add(d)
    return {k: sorted(v) for k, v in sorted(mapping.items())}


def apply_exact_concordance(codes: List[str], concordance: Dict[str, List[str]]) -> dict:
    """Apply an exact many-to-many concordance and report unmatched codes explicitly."""
    matched: Dict[str, List[str]] = {}
    unmatched: List[str] = []
    for code in sorted(set(str(c).strip() for c in codes)):
        if code in concordance:
            matched[code] = concordance[code]
        else:
            unmatched.append(code)
    return {
        "matched": matched,
        "unmatched": unmatched,
        "many_to_many_count": sum(1 for v in matched.values() if len(v) > 1),
    }
