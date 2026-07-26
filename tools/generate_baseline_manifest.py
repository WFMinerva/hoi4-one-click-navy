#!/usr/bin/env python3
"""Generate the immutable SHA-256 manifest for the imported stable baseline.

Run this only when intentionally establishing a new user-approved stable
baseline. Normal development and CI must use tools/validate.py instead.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "project.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    source_roots = [
        ROOT / config["mod_directory"],
        ROOT / config["launcher_file"],
    ]
    files: list[Path] = []
    for source in source_roots:
        if source.is_dir():
            files.extend(path for path in source.rglob("*") if path.is_file())
        elif source.is_file():
            files.append(source)
        else:
            raise SystemExit(f"Missing baseline source: {source.relative_to(ROOT)}")

    entries = [
        f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}"
        for path in sorted(files, key=lambda item: item.relative_to(ROOT).as_posix())
    ]
    manifest = ROOT / config["baseline_manifest"]
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("\n".join(entries) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(entries)} entries to {manifest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
