#!/usr/bin/env python3
"""Byte-for-byte equivalence check between generated decisions and the baseline.

Reads tests/baseline.sha256 (the frozen manifest) and confirms that the
generated universal_navy_builder_decisions.txt under
tools/_generated_decisions/ reproduces the exact SHA-256 recorded for its
src/ counterpart.

Exit 0 only if the generated decisions file is byte-identical to the baseline.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from oob_schema import SchemaError, load_oob_config

ROOT = Path(__file__).resolve().parents[1]
GEN_FILE = ROOT / "tools" / "_generated_decisions" / "universal_navy_builder_decisions.txt"
MANIFEST = ROOT / "tests" / "baseline.sha256"
DATA_PATH = ROOT / "data" / "oob_families.json"
BASELINE_REL = (
    "src/one_click_navy_builder_v63/common/decisions/"
    "universal_navy_builder_decisions.txt"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    try:
        load_oob_config(DATA_PATH)
    except SchemaError as error:
        print(f"EQUIVALENCE: FAILED\n  ERROR {error}")
        return 1

    baseline_digest = None
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        if rel == BASELINE_REL:
            baseline_digest = digest
            break

    errors = []
    if baseline_digest is None:
        errors.append(f"no baseline digest for {BASELINE_REL}")
    if not GEN_FILE.exists():
        errors.append(f"generated file missing: {GEN_FILE} (run generate_decisions.py first)")

    if errors:
        print("EQUIVALENCE: FAILED")
        for e in errors:
            print("  ERROR " + e)
        return 1

    actual = sha256_bytes(GEN_FILE.read_bytes())
    print(f"baseline : {baseline_digest}")
    print(f"generated: {actual}")

    if actual != baseline_digest:
        print("EQUIVALENCE: FAILED")
        print("  ERROR generated decisions file differs from baseline")
        print(f"  diff {BASELINE_REL} {GEN_FILE.relative_to(ROOT)}")
        return 1
    print("EQUIVALENCE: PROVEN - generated decisions file is byte-identical to baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
