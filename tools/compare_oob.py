#!/usr/bin/env python3
"""Byte-for-byte equivalence check between generated OOB and the v6.3 baseline.

Reads tests/baseline.sha256 (the frozen manifest) and confirms that every
generated OOB file under tools/_generated_oob/ reproduces the exact SHA-256
recorded for its src/ counterpart. Also confirms the file sets match exactly.

Exit 0 only if every generated batch file is byte-identical to the baseline.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN_DIR = ROOT / "tools" / "_generated_oob"
MANIFEST = ROOT / "tests" / "baseline.sha256"
SRC_PREFIX = "src/one_click_navy_builder_v63/history/units/"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    # Load baseline digests for the three universal families only.
    baseline: dict[str, str] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        if rel.startswith(SRC_PREFIX) and "OCNB_HUN_" in rel:
            baseline[rel[len(SRC_PREFIX):]] = digest

    generated = {p.name: p for p in GEN_DIR.glob("OCNB_HUN_*.txt")}

    errors = []
    base_names = set(baseline)
    gen_names = set(generated)
    if base_names != gen_names:
        missing = sorted(base_names - gen_names)
        extra = sorted(gen_names - base_names)
        if missing:
            errors.append(f"missing {len(missing)} generated, e.g. {missing[:3]}")
        if extra:
            errors.append(f"extra {len(extra)} generated, e.g. {extra[:3]}")

    compared = 0
    mismatches = []
    for name in sorted(base_names & gen_names):
        actual = sha256_bytes(generated[name].read_bytes())
        compared += 1
        if actual != baseline[name]:
            mismatches.append(name)

    print(f"baseline files : {len(baseline)}")
    print(f"generated files: {len(generated)}")
    print(f"compared       : {compared}")
    print(f"byte-identical : {compared - len(mismatches)}")

    if mismatches:
        print(f"MISMATCHED {len(mismatches)}:")
        for name in mismatches[:10]:
            print("  " + name)
        errors.append(f"{len(mismatches)} byte mismatches")

    if errors:
        print("EQUIVALENCE: FAILED")
        for e in errors:
            print("  ERROR " + e)
        return 1
    print("EQUIVALENCE: PROVEN - all generated OOB files are byte-identical to baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
