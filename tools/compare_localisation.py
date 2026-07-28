#!/usr/bin/env python3
"""Byte-for-byte equivalence check between generated localisation and the baseline.

Reads tests/baseline.sha256 (the frozen manifest) and confirms that each
generated universal_navy_builder_l_<language>.yml under
tools/_generated_localisation/ reproduces the exact SHA-256 recorded for its
src/ counterpart.

Exit 0 only if every generated localisation file is byte-identical to the
baseline.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from oob_schema import SchemaError, load_oob_config

ROOT = Path(__file__).resolve().parents[1]
GEN_DIR = ROOT / "tools" / "_generated_localisation"
MANIFEST = ROOT / "tests" / "baseline.sha256"
MOD_PREFIX = "src/one_click_navy_builder_v63/localisation"
DATA_PATH = ROOT / "data" / "oob_families.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    try:
        config = load_oob_config(DATA_PATH)
    except SchemaError as error:
        print(f"EQUIVALENCE: FAILED\n  ERROR {error}")
        return 1
    languages = config["localisation"]["languages"]

    baseline_digests: dict[str, str] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        baseline_digests[rel] = digest

    errors = []
    failed = False
    for language in languages:
        filename = f"universal_navy_builder_l_{language}.yml"
        baseline_rel = f"{MOD_PREFIX}/{language}/{filename}"
        gen_file = GEN_DIR / language / filename

        baseline_digest = baseline_digests.get(baseline_rel)
        if baseline_digest is None:
            errors.append(f"no baseline digest for {baseline_rel}")
            continue
        if not gen_file.exists():
            errors.append(
                f"generated file missing: {gen_file} (run generate_localisation.py first)"
            )
            continue

        actual = sha256_bytes(gen_file.read_bytes())
        print(f"[{language}]")
        print(f"baseline : {baseline_digest}")
        print(f"generated: {actual}")
        if actual != baseline_digest:
            failed = True
            errors.append(f"generated localisation file differs from baseline: {baseline_rel}")
            errors.append(f"  diff {baseline_rel} {gen_file.relative_to(ROOT)}")

    if errors:
        print("EQUIVALENCE: FAILED")
        for e in errors:
            print("  ERROR " + e)
        return 1
    if failed:
        return 1
    print("EQUIVALENCE: PROVEN - generated localisation files are byte-identical to baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
