#!/usr/bin/env python3
"""Static validation for the One-Click Navy Builder repository."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from oob_schema import SchemaError, load_oob_config


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "project.json"
OOB_DATA_PATH = ROOT / "data" / "oob_families.json"
SHIP_BLOCK = re.compile(rb"(?m)^\s*ship\s*=\s*\{")
LOCALISATION_LINE = re.compile(
    r'^\s+([A-Za-z0-9_.-]+):\d*\s+".*"\s*(?:#.*)?$'
)
LANGUAGE_HEADER = re.compile(r"^l_[A-Za-z_]+:\s*$")


class Validation:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.notes: list[str] = []

    def require(self, condition: bool, message: str) -> None:
        if not condition:
            self.errors.append(message)

    def note(self, message: str) -> None:
        self.notes.append(message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(path: Path, validation: Validation) -> dict[str, str]:
    entries: dict[str, str] = {}
    if not path.is_file():
        validation.errors.append(f"Missing baseline manifest: {path.relative_to(ROOT)}")
        return entries
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            validation.errors.append(
                f"Malformed manifest line {path.relative_to(ROOT)}:{number}"
            )
            continue
        digest, relative = match.groups()
        if relative in entries:
            validation.errors.append(f"Duplicate manifest path: {relative}")
        entries[relative] = digest
    return entries


def validate_manifest(config: dict, validation: Validation) -> None:
    manifest = read_manifest(ROOT / config["baseline_manifest"], validation)
    expected_sources: set[str] = set()
    for configured in (config["mod_directory"], config["launcher_file"]):
        source = ROOT / configured
        if source.is_dir():
            expected_sources.update(
                path.relative_to(ROOT).as_posix()
                for path in source.rglob("*")
                if path.is_file()
            )
        elif source.is_file():
            expected_sources.add(source.relative_to(ROOT).as_posix())
        else:
            validation.errors.append(f"Missing configured source: {configured}")

    validation.require(
        set(manifest) == expected_sources,
        "Baseline manifest paths do not exactly match src/",
    )
    for relative in sorted(set(manifest) & expected_sources):
        actual = sha256(ROOT / relative)
        validation.require(
            actual == manifest[relative],
            f"Stable baseline changed: {relative}",
        )
    validation.note(f"Baseline manifest: {len(manifest)} files")


def validate_metadata(config: dict, validation: Validation) -> None:
    launcher = ROOT / config["launcher_file"]
    descriptor = ROOT / config["mod_directory"] / "descriptor.mod"
    if not launcher.is_file() or not descriptor.is_file():
        return
    outer = launcher.read_bytes()
    inner = descriptor.read_bytes()
    validation.require(outer == inner, "Launcher and descriptor.mod differ")
    text = outer.decode("utf-8")
    expected = (
        f'version="{config["stable_version"]}"',
        f'supported_version="{config["supported_game_version"]}"',
        f'path="mod/{Path(config["mod_directory"]).name}"',
    )
    for token in expected:
        validation.require(token in text, f"Missing metadata token: {token}")
    validation.note("Metadata parity: launcher == descriptor.mod")


def strip_comments_and_strings(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        lines.append(re.sub(r'"(?:\\.|[^"\\])*"', "", line))
    return "\n".join(lines)


def validate_braces(mod_directory: Path, validation: Validation) -> None:
    checked = 0
    for path in mod_directory.rglob("*.txt"):
        text = path.read_text(encoding="utf-8-sig")
        clean = strip_comments_and_strings(text)
        validation.require(
            clean.count("{") == clean.count("}"),
            f"Unbalanced braces: {path.relative_to(ROOT)}",
        )
        checked += 1
    validation.note(f"PDX brace balance: {checked} files")


def brace_pairs(text: str, validation: Validation) -> dict[int, int]:
    pairs: dict[int, int] = {}
    stack: list[int] = []
    for index, character in enumerate(text):
        if character == "{":
            stack.append(index)
        elif character == "}":
            if not stack:
                validation.errors.append("Universal decisions contain unmatched '}'")
                return pairs
            pairs[stack.pop()] = index
    if stack:
        validation.errors.append("Universal decisions contain unmatched '{'")
    return pairs


def find_tag_if_blocks(text: str, tag: str, validation: Validation) -> list[str]:
    pairs = brace_pairs(text, validation)
    blocks: list[str] = []
    tag_pattern = re.compile(
        rf"limit\s*=\s*\{{\s*tag\s*=\s*{re.escape(tag)}\s*\}}"
    )
    for match in tag_pattern.finditer(text):
        candidates = [
            start
            for start, end in pairs.items()
            if start < match.start() < end
            and re.search(r"if\s*=\s*$", text[max(0, start - 16) : start])
        ]
        if candidates:
            start = max(candidates)
            blocks.append(text[start + 1 : pairs[start]])
    return blocks


def load_batch_families(validation: Validation) -> list[dict]:
    """Derive batch-family check parameters from the generator data source.

    data/oob_families.json is the single source of truth for the universal
    families; project.json no longer duplicates these fields.
    """
    try:
        data = load_oob_config(OOB_DATA_PATH)
    except SchemaError as error:
        validation.errors.append(str(error))
        return []
    families = []
    for family in data["families"]:
        delivery = family["delivery"]
        families.append(
            {
                "name": family["name"],
                "glob": f"{family['oob_slug']}_b*.txt",
                "oob_prefix": f"{family['oob_slug']}_",
                "oob_slug": family["oob_slug"],
                "fixed_oob_executor_tag": delivery["fixed_oob_executor_tag"],
                "batches": delivery["batches"],
                "ships_per_batch": delivery["ships_per_batch"],
            }
        )
    return families


def validate_batches(families: list[dict], mod_directory: Path, validation: Validation) -> None:
    units = mod_directory / "history" / "units"
    decisions = (
        mod_directory
        / "common"
        / "decisions"
        / "universal_navy_builder_decisions.txt"
    )
    text = decisions.read_text(encoding="utf-8-sig")
    fixed_oob_blocks = 0

    for family in families:
        files = sorted(units.glob(family["glob"]))
        validation.require(
            len(files) == family["batches"],
            f'{family["name"]}: expected {family["batches"]} OOB files, '
            f"found {len(files)}",
        )
        expected_names = {
            f'{family["oob_prefix"]}b{index:03d}.txt'
            for index in range(1, family["batches"] + 1)
        }
        validation.require(
            {path.name for path in files} == expected_names,
            f'{family["name"]}: batch filenames are not a complete sequence',
        )
        for path in files:
            count = len(SHIP_BLOCK.findall(path.read_bytes()))
            validation.require(
                count == family["ships_per_batch"],
                f"{path.relative_to(ROOT)}: expected "
                f'{family["ships_per_batch"]} ships, found {count}',
            )
        validation.note(
            f'{family["name"]}: {len(files)} batches x '
            f'{family["ships_per_batch"]} ships'
        )

        tag = family["fixed_oob_executor_tag"]
        tag_blocks = find_tag_if_blocks(text, tag, validation)
        marker = re.compile(
            rf'(?m)^\s*load_oob\s*=\s*"{re.escape(family["oob_slug"])}_b'
        )
        matching_blocks = [block for block in tag_blocks if marker.search(block)]
        validation.require(
            len(matching_blocks) == 1,
            f'{family["name"]}: expected one tag = {tag} fixed-OOB delivery block',
        )
        if len(matching_blocks) != 1:
            continue
        fixed_oob_blocks += 1
        block = matching_blocks[0]
        validation.require(
            not re.search(r"(?m)^\s*create_ship\s*=", block),
            f'{family["name"]}: fixed-OOB delivery block regressed to create_ship',
        )
        load_count = len(marker.findall(block))
        validation.require(
            load_count == family["batches"],
            f'{family["name"]}: expected {family["batches"]} load_oob branches, '
            f"found {load_count}",
        )
    validation.note(f"Fixed-OOB delivery branches: {fixed_oob_blocks}")


def validate_localisation(mod_directory: Path, validation: Validation) -> None:
    localisation = mod_directory / "localisation"
    files = sorted(localisation.rglob("*.yml"))
    keys_by_language: dict[str, dict[str, Path]] = defaultdict(dict)
    for path in files:
        data = path.read_bytes()
        validation.require(
            data.startswith(b"\xef\xbb\xbf"),
            f"Localisation lacks UTF-8 BOM: {path.relative_to(ROOT)}",
        )
        text = data.decode("utf-8-sig")
        language = path.parent.name
        for number, line in enumerate(text.splitlines(), 1):
            if (
                not line.strip()
                or line.lstrip().startswith("#")
                or LANGUAGE_HEADER.fullmatch(line)
            ):
                continue
            match = LOCALISATION_LINE.fullmatch(line)
            validation.require(
                match is not None,
                f"Invalid localisation physical line: "
                f"{path.relative_to(ROOT)}:{number}",
            )
            if match is None:
                continue
            key = match.group(1)
            previous = keys_by_language[language].get(key)
            validation.require(
                previous is None,
                f"Duplicate localisation key for {language}: {key} "
                f"({previous} and {path.relative_to(ROOT)})",
            )
            keys_by_language[language][key] = path
    validation.note(f"Localisation format and BOM: {len(files)} files")


def main() -> int:
    validation = Validation()
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"ERROR Cannot read project.json: {error}", file=sys.stderr)
        return 1

    mod_directory = ROOT / config["mod_directory"]
    validate_manifest(config, validation)
    validate_metadata(config, validation)
    if mod_directory.is_dir():
        validate_braces(mod_directory, validation)
        validate_batches(load_batch_families(validation), mod_directory, validation)
        validate_localisation(mod_directory, validation)

    for note in validation.notes:
        print(f"PASS {note}")
    if validation.errors:
        for error in validation.errors:
            print(f"ERROR {error}", file=sys.stderr)
        print(f"Validation failed with {len(validation.errors)} error(s).")
        return 1
    print("Validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
