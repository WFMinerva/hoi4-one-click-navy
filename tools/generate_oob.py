#!/usr/bin/env python3
"""Rebuild the universal fixed-port OOB batch files from structured data.

This generator writes to a TEMPORARY output directory only. Per
docs/ARCHITECTURE.md it must NOT overwrite src/ until its output is proven
byte-for-byte equivalent to the current stable baseline and a human review
plus any necessary in-game regression have been completed.

Usage:
    python tools/generate_oob.py [output_dir]

If output_dir is omitted, it defaults to tools/_generated_oob/.
Every file is written with LF newlines, no BOM, and a single trailing LF,
matching the frozen baseline byte layout.
"""

from __future__ import annotations

import sys
from pathlib import Path

from oob_schema import SchemaError, load_oob_config

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "oob_families.json"
DEFAULT_OUT = ROOT / "tools" / "_generated_oob"

# Byte-exact templates. Tabs are literal tab characters; newlines are LF.
# {slug} batch identifiers are zero-padded to 3 digits.

TEMPLATE_BATCH_001 = (
    "# v6.3b1 fixed-port delivery batch {b:03d} for Hungary.\n"
    "units = {{\n"
    "\tfleet = {{\n"
    "\t\tname = \"{fleet_name} {b:03d}\"\n"
    "\t\tnaval_base = {province}\n"
    "\t\ttask_force = {{\n"
    "\t\t\tname = \"{task_force_name} {b:03d}\"\n"
    "\t\t\tlocation = {province}\n"
    "{ships}"
    "\t\t}}\n"
    "\t}}\n"
    "}}\n"
)

TEMPLATE_BATCH_LATER = (
    "# v6.3b1 fixed-port delivery batch {b:03d} for Hungary.\n"
    "units = {{\n"
    "\tfleet = {{\n"
    "\t\tname = \"{fleet_name} {b:03d}\"\n"
    "\t\tnaval_base = {province}\n"
    "\t\ttask_force = {{\n"
    "\t\t\tname = \"{task_force_name} {b:03d}\"\n"
    "\t\t\tlocation = {province}\n"
    "{ships}"
    "\t\t}}\n"
    "\t}}\n"
    "}}\n"
)

SHIP_LINE = (
    "\t\t\tship = {{ name = \"{ship_name}\" definition = {definition} "
    "equipment = {{ {hull} = {{ amount = 1 owner = {owner} "
    "creator = {owner} version_name = \"{version_name}\" }} }} }}\n"
)


def ship_name(prefix: str, batch: int, index: int) -> str:
    """Batch 001 omits the batch tag; batches 002+ embed it as B{NNN}-."""
    if batch == 1:
        return f"{prefix} {index:02d}"
    return f"{prefix} B{batch:03d}-{index:02d}"


def render_family(family: dict) -> dict[str, bytes]:
    delivery = family["delivery"]
    owner = delivery["fixed_oob_executor_tag"]
    batches = delivery["batches"]
    ships_per_batch = delivery["ships_per_batch"]
    rendered: dict[str, bytes] = {}
    for batch in range(1, batches + 1):
        ships = "".join(
            SHIP_LINE.format(
                ship_name=ship_name(family["ship_name_prefix"], batch, index),
                definition=family["definition"],
                hull=family["hull"],
                owner=owner,
                version_name=family["version_name"],
            )
            for index in range(1, ships_per_batch + 1)
        )
        template = TEMPLATE_BATCH_001 if batch == 1 else TEMPLATE_BATCH_LATER
        text = template.format(
            b=batch,
            fleet_name=family["fleet_name"],
            task_force_name=family["task_force_name"],
            province=family["province"],
            ships=ships,
        )
        filename = f"{family['oob_slug']}_b{batch:03d}.txt"
        rendered[filename] = text.encode("utf-8")
    return rendered


def main(argv: list[str]) -> int:
    out_dir = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUT
    try:
        config = load_oob_config(DATA_PATH)
    except SchemaError as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    for family in config["families"]:
        rendered = render_family(family)
        for filename, data in rendered.items():
            # newline="" prevents any platform newline translation; data is LF.
            (out_dir / filename).write_bytes(data)
        total += len(rendered)
        print(f"WROTE {family['name']}: {len(rendered)} files")
    print(f"TOTAL {total} files -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
