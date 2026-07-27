#!/usr/bin/env python3
"""Build the release zip from src/ and report its SHA-256.

Usage:
    python tools/build_release.py [--staging DIR]

Packages src/<mod_directory>/ and src/<launcher>.mod into
一键建设海军_One-Click_Navy_Builder_v<stable_version>_正式版.zip in the
repository root (gitignored), then prints the package SHA-256 to be recorded
in project.json, README.md and docs/BASELINE.md.

--staging DIR additionally mirrors the mod directory into DIR (for example
the steamcmd workshop content folder), replacing DIR's previous contents.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging", metavar="DIR", help="also mirror the mod directory here")
    args = parser.parse_args()

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    version = config["stable_version"]
    mod_directory = ROOT / config["mod_directory"]
    launcher_file = ROOT / config["launcher_file"]

    zip_path = ROOT / f"一键建设海军_One-Click_Navy_Builder_v{version}_正式版.zip"
    entries = sorted(
        (path, path.relative_to(mod_directory.parent).as_posix())
        for path in mod_directory.rglob("*")
        if path.is_file()
    )
    entries.append((launcher_file, launcher_file.name))

    # Deterministic zip: fixed entry metadata so rebuilding unchanged src/
    # always yields the same package SHA-256.
    fixed_info = zipfile.ZipInfo("placeholder", date_time=(2026, 1, 1, 0, 0, 0))
    fixed_info.external_attr = 0o600 << 16
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source, arcname in entries:
            info = zipfile.ZipInfo(arcname, date_time=fixed_info.date_time)
            info.external_attr = fixed_info.external_attr
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    print(f"WROTE {zip_path.name}: {len(entries)} files, {zip_path.stat().st_size} bytes")
    print(f"SHA-256: {sha256(zip_path)}")

    if args.staging:
        staging = Path(args.staging)
        if staging.exists():
            shutil.rmtree(staging)
        shutil.copytree(mod_directory, staging)
        print(f"STAGED {mod_directory.name} -> {staging}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
