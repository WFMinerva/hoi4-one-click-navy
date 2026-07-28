#!/usr/bin/env python3
"""Rebuild the two universal navy builder localisation files from structured data.

This generator writes to a TEMPORARY output directory only. Per
docs/ARCHITECTURE.md it must NOT overwrite src/ until its output is proven
byte-for-byte equivalent to the current stable baseline and a human review
plus any necessary in-game regression have been completed.

Usage:
    python tools/generate_localisation.py [output_dir]

If output_dir is omitted, it defaults to tools/_generated_localisation/.
The files are written with a UTF-8 BOM, LF newlines, and a single trailing LF,
matching the frozen baseline byte layout.

Key order per language file (fixed by the baseline): category, category_desc,
the first family's name/desc/tt triple, the shared trigger tooltip keys, then
the remaining families' triples in JSON order. All values are stored verbatim
in data/oob_families.json; '\\n' in a stored string is the literal two-character
HOI4 escape that must reach the .yml unchanged, so no escaping happens here.
"""

from __future__ import annotations

import sys
from pathlib import Path

from oob_schema import SchemaError, load_oob_config

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "oob_families.json"
DEFAULT_OUT = ROOT / "tools" / "_generated_localisation"
BOM = b"\xef\xbb\xbf"


def family_lines(family: dict, language: str) -> list[str]:
    """The name/desc/tt triple for one family, each on its own physical line."""
    key = family["decision_key"]
    loc = family["localisation"][language]
    return [
        f' {key}: "{loc["name"]}"',
        f' {key}_desc: "{loc["desc"]}"',
        f' {key}_tt: "{loc["tt"]}"',
    ]


def render_language(config: dict, language: str) -> str:
    loc = config["localisation"]
    category = loc["category"][language]
    key = loc["category_key"]
    lines = [
        f"l_{language}:",
        f' {key}: "{category["name"]}"',
        f' {key}_desc: "{category["desc"]}"',
    ]
    families = config["families"]
    lines += family_lines(families[0], language)
    for shared_key, entry in loc["shared_keys"].items():
        lines.append(f' {shared_key}: "{entry[language]}"')
    for family in families[1:]:
        lines += family_lines(family, language)
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    out_dir = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUT
    try:
        config = load_oob_config(DATA_PATH)
    except SchemaError as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1

    for language in config["localisation"]["languages"]:
        text = render_language(config, language)
        lang_dir = out_dir / language
        lang_dir.mkdir(parents=True, exist_ok=True)
        filename = f"universal_navy_builder_l_{language}.yml"
        # newline handling: write_bytes prevents any platform newline translation.
        (lang_dir / filename).write_bytes(BOM + text.encode("utf-8"))
        print(f"WROTE {filename}: {len(text.splitlines())} lines -> {lang_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
