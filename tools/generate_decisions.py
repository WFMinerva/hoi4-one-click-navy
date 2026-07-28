#!/usr/bin/env python3
"""Rebuild the universal navy builder decisions file from structured data.

This generator writes to a TEMPORARY output directory only. Per
docs/ARCHITECTURE.md it must NOT overwrite src/ until its output is proven
byte-for-byte equivalent to the current stable baseline and a human review
plus any necessary in-game regression have been completed.

Usage:
    python tools/generate_decisions.py [output_dir]

If output_dir is omitted, it defaults to tools/_generated_decisions/.
The file is written with LF newlines, no BOM, and a single trailing LF,
matching the frozen baseline byte layout.
"""

from __future__ import annotations

import sys
from pathlib import Path

from oob_schema import SchemaError, load_oob_config

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "oob_families.json"
DEFAULT_OUT = ROOT / "tools" / "_generated_decisions"
FILENAME = "universal_navy_builder_decisions.txt"

# Byte-exact templates. Tabs are literal tab characters; newlines are LF.
# {slug} is the family flag_slug, e.g. OCNB_british_destroyer, from which the
# _techs_granted / _delivery_count / _delivery_initialized names derive.

TEMPLATE_HEADER = (
    "\t{decision_key} = {{\n"
    "\t\ticon = GFX_decision_generic_naval\n"
    "\t\tcost = 0\n"
    "\t\tfire_only_once = no\n"
    "\n"
    "\t\tallowed = {{\n"
    "\t\t\thas_dlc = \"Man the Guns\"\n"
    "\t\t}}\n"
    "\n"
    "\t\tvisible = {{\n"
    "\t\t\tis_ai = no\n"
    "\t\t\thas_dlc = \"Man the Guns\"\n"
    "\t\t}}\n"
    "\n"
    "\t\tavailable = {{\n"
    "\t\t\tis_ai = no\n"
    "\t\t\thas_dlc = \"Man the Guns\"\n"
    "\t\t\tcustom_trigger_tooltip = {{\n"
    "\t\t\t\ttooltip = OCNB_has_controlled_port_tt\n"
    "\t\t\t\tany_controlled_state = {{\n"
    "\t\t\t\t\tnaval_base > 0\n"
    "\t\t\t\t}}\n"
    "\t\t\t}}\n"
    "\t\t}}\n"
    "\n"
    "\t\tcomplete_effect = {{\n"
    "\t\t\tcustom_effect_tooltip = {decision_key}_tt\n"
    "\t\t\thidden_effect = {{\n"
)

# British-only verbatim material (save-migration legacy handling). The other
# two families have no equivalent blocks.
BRITISH_TECH_COMMENT = (
    "\t\t\t\t# Each executing country receives the technologies needed to use"
    " and reproduce the design.\n"
)

BRITISH_LEGACY_BLOCK = (
    "\t\t\t\t# Save-compatibility migration: v6.3a3 already created the variant"
    " but had no delivery-state flag.\n"
    "\t\t\t\t# Record that state before the variant block runs, so the old"
    " fixed-name OOB is not loaded again.\n"
    "\t\t\t\tif = {{\n"
    "\t\t\t\t\tlimit = {{\n"
    "\t\t\t\t\t\thas_country_flag = {variant_created_flag}\n"
    "\t\t\t\t\t\tNOT = {{ has_country_flag = {slug}_delivery_initialized }}\n"
    "\t\t\t\t\t}}\n"
    "\t\t\t\t\tset_country_flag = {slug}_legacy_delivery_detected\n"
    "\t\t\t\t}}\n"
    "\n"
)

BRITISH_VARIANT_COMMENT = (
    "\t\t\t\t# Each executing country creates and owns its own Battle"
    " Class-style design.\n"
    "\t\t\t\t# No technology or variant is granted to Britain or any other"
    " reference country.\n"
)

BRITISH_DELIVERY_COMMENT = (
    "\t\t\t\t# Every Hungary delivery uses a fixed-port OOB with a unique"
    " batch name set.\n"
)

TECH_BLOCK = (
    "{i}if = {{\n"
    "{i}\tlimit = {{ NOT = {{ has_tech = {tech} }} }}\n"
    "{i}\tset_technology = {{ {tech} = 1 }}\n"
    "{i}}}\n"
)

MIGRATION_COMMENT = (
    "\t\t\t\t\t# Save migration: v6.3b/v6.3a4 had already delivered the first"
    " fixed-name batch.\n"
)

DELIVERY_BRANCH = (
    "\t\t\t\t\t{kw} = {{\n"
    "\t\t\t\t\t\tlimit = {{ check_variable = {{ {slug}_delivery_count = {n} }} }}\n"
    "\t\t\t\t\t\tload_oob = \"{oob_slug}_b{b:03d}\"\n"
    "\t\t\t\t\t}}\n"
)

CREATE_SHIP_BLOCK = (
    "{i}create_ship = {{\n"
    "{i}\ttype = {hull}\n"
    "{i}\tequipment_variant = \"{version_name}\"\n"
    "{i}\tcreator = ROOT\n"
    "{i}\tname = \"{ship_name}\"\n"
    "{i}}}\n"
)

# Home-preset ships omit the explicit name so the variant's name_group applies.
PRESET_CREATE_SHIP_BLOCK = (
    "{i}create_ship = {{\n"
    "{i}\ttype = {hull}\n"
    "{i}\tequipment_variant = \"{version_name}\"\n"
    "{i}\tcreator = ROOT\n"
    "{i}}}\n"
)

TRANSFER_SHIP_BLOCK = (
    "{i}transfer_ship = {{\n"
    "{i}\tprefer_name = \"{ship_name}\"\n"
    "{i}\ttype = {definition}\n"
    "{i}\ttarget = ROOT\n"
    "{i}\texclude_refitting = no\n"
    "{i}}}\n"
)

# Not .format()-ed, so braces are literal.
TEMPLATE_FOOTER = (
    "\t\t\t}\n"
    "\t\t}\n"
    "\n"
    "\t\tai_will_do = {\n"
    "\t\t\tfactor = 0\n"
    "\t\t}\n"
    "\t}\n"
)


def render_techs(family: dict) -> str:
    """Tech-grant wrapper. The British inner blocks sit one tab shallower."""
    slug = family["flag_slug"]
    text = ""
    if family["tech_indent_shallow"]:
        text += BRITISH_TECH_COMMENT
    text += (
        "\t\t\t\tif = {\n"
        f"\t\t\t\t\tlimit = {{ NOT = {{ has_country_flag = {slug}_techs_granted }} }}\n"
    )
    indent = "\t\t\t\t" if family["tech_indent_shallow"] else "\t\t\t\t\t"
    for tech in family["techs"]:
        text += TECH_BLOCK.format(i=indent, tech=tech)
    text += f"\t\t\t\t\tset_country_flag = {slug}_techs_granted\n"
    text += "\t\t\t\t}\n\n"
    return text


def render_variant(family: dict) -> str:
    """Variant-creation block; Britain adds its migration and design comments."""
    slug = family["flag_slug"]
    text = ""
    if family["tech_indent_shallow"]:
        text += BRITISH_LEGACY_BLOCK.format(
            variant_created_flag=family["variant_created_flag"], slug=slug
        )
        text += BRITISH_VARIANT_COMMENT
    text += (
        "\t\t\t\tif = {\n"
        f"\t\t\t\t\tlimit = {{ NOT = {{ has_country_flag = {family['variant_created_flag']} }} }}\n"
        "\t\t\t\t\tcreate_equipment_variant = {\n"
        f"\t\t\t\t\t\tname = \"{family['version_name']}\"\n"
        f"\t\t\t\t\t\ttype = {family['hull']}\n"
        "\t\t\t\t\t\tparent_version = 0\n"
        "\t\t\t\t\t\tallow_without_tech = yes\n"
        "\t\t\t\t\t\tmodules = {\n"
    )
    for slot, module in family["variant_modules"].items():
        text += f"\t\t\t\t\t\t\t{slot} = {module}\n"
    text += (
        "\t\t\t\t\t\t}\n"
        "\t\t\t\t\t}\n"
        f"\t\t\t\t\tset_country_flag = {family['variant_created_flag']}\n"
        "\t\t\t\t}\n"
        "\n"
    )
    return text


def render_delivery(family: dict) -> str:
    """Fixed-port delivery chain plus home-preset and reference-transfer fallbacks."""
    slug = family["flag_slug"]
    delivery = family["delivery"]
    owner = delivery["fixed_oob_executor_tag"]
    batches = delivery["batches"]
    ships_per_batch = delivery["ships_per_batch"]
    text = ""
    if family["tech_indent_shallow"]:
        text += BRITISH_DELIVERY_COMMENT
    text += (
        f"\t\t\t\tadd_manpower = {family['manpower']}\n"
        "\t\t\t\tif = {\n"
        f"\t\t\t\t\tlimit = {{ tag = {owner} }}\n"
        + MIGRATION_COMMENT
        + "\t\t\t\t\tif = {\n"
        f"\t\t\t\t\t\tlimit = {{ NOT = {{ has_variable = {slug}_delivery_count }} }}\n"
        "\t\t\t\t\t\tif = {\n"
    )
    if family["tech_indent_shallow"]:
        text += (
            f"\t\t\t\t\t\t\tlimit = {{ OR = {{ has_country_flag = {slug}_delivery_initialized"
            f" has_country_flag = {slug}_legacy_delivery_detected }} }}\n"
        )
    else:
        text += f"\t\t\t\t\t\t\tlimit = {{ has_country_flag = {slug}_delivery_initialized }}\n"
    text += (
        f"\t\t\t\t\t\t\tset_variable = {{ {slug}_delivery_count = 1 }}\n"
        "\t\t\t\t\t\t}\n"
        "\t\t\t\t\t\telse = {\n"
        f"\t\t\t\t\t\t\tset_variable = {{ {slug}_delivery_count = 0 }}\n"
        "\t\t\t\t\t\t}\n"
        "\t\t\t\t\t}\n"
    )
    for n in range(batches):
        text += DELIVERY_BRANCH.format(
            kw="if" if n == 0 else "else_if",
            slug=slug,
            n=n,
            oob_slug=family["oob_slug"],
            b=n + 1,
        )
    text += (
        f"\t\t\t\t\tadd_to_variable = {{ {slug}_delivery_count = 1 }}\n"
        f"\t\t\t\t\tset_country_flag = {slug}_delivery_initialized\n"
    )
    if family["tech_indent_shallow"]:
        text += f"\t\t\t\t\tclr_country_flag = {slug}_legacy_delivery_detected\n"
    text += (
        "\t\t\t\t}\n"
        "\t\t\t\telse = {\n"
    )
    text += render_home_delivery(family)
    text += (
        "\t\t\t\t\telse = {\n"
        f"\t\t\t\t\t\t{delivery['fallback_owner_tag']} = {{\n"
    )
    names = [
        f"{family['ship_name_prefix']} {i:02d}"
        for i in range(1, ships_per_batch + 1)
    ]
    for ship_name in names:
        text += CREATE_SHIP_BLOCK.format(
            i="\t" * 7,
            hull=family["hull"],
            version_name=family["version_name"],
            ship_name=ship_name,
        )
    for ship_name in names:
        text += TRANSFER_SHIP_BLOCK.format(
            i="\t" * 7, definition=family["definition"], ship_name=ship_name
        )
    text += (
        "\t\t\t\t\t\t}\n"
        f"\t\t\t\t\t\tset_country_flag = {slug}_delivery_initialized\n"
        "\t\t\t\t\t}\n"
        "\t\t\t\t}\n"
    )
    if family["tech_indent_shallow"]:
        text += "\n"
    return text


def render_home_delivery(family: dict) -> str:
    """Home naval powers receive ships of their own vanilla presets.

    Ships are created directly in ROOT scope with no explicit name, so the
    preset variant's name_group applies. Britain splits by date because its
    1936 and 1939 destroyer presets differ.
    """
    delivery = family["delivery"]
    own = delivery["own_country"]
    ships_per_batch = delivery["ships_per_batch"]
    slug = family["flag_slug"]
    text = (
        "\t\t\t\t\tif = {\n"
        f"\t\t\t\t\t\tlimit = {{ tag = {own['tag']} }}\n"
    )
    if own["preset_1939"] is not None:
        text += (
            "\t\t\t\t\t\tif = {\n"
            "\t\t\t\t\t\t\tlimit = { date < 1939.1.1 }\n"
        )
        for _ in range(ships_per_batch):
            text += PRESET_CREATE_SHIP_BLOCK.format(
                i="\t" * 7,
                hull=own["preset_1936"]["hull"],
                version_name=own["preset_1936"]["name"],
            )
        text += (
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\telse = {\n"
        )
        for _ in range(ships_per_batch):
            text += PRESET_CREATE_SHIP_BLOCK.format(
                i="\t" * 7,
                hull=own["preset_1939"]["hull"],
                version_name=own["preset_1939"]["name"],
            )
        text += "\t\t\t\t\t\t}\n"
    else:
        for _ in range(ships_per_batch):
            text += PRESET_CREATE_SHIP_BLOCK.format(
                i="\t" * 6,
                hull=own["preset_1936"]["hull"],
                version_name=own["preset_1936"]["name"],
            )
    text += (
        f"\t\t\t\t\t\tset_country_flag = {slug}_delivery_initialized\n"
        "\t\t\t\t\t}\n"
    )
    return text


def render_decision(family: dict) -> str:
    text = TEMPLATE_HEADER.format(decision_key=family["decision_key"])
    text += render_techs(family)
    text += render_variant(family)
    text += render_delivery(family)
    text += TEMPLATE_FOOTER
    return text


def main(argv: list[str]) -> int:
    out_dir = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUT
    try:
        config = load_oob_config(DATA_PATH)
    except SchemaError as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1

    text = "universal_navy_builder_category = {\n"
    text += "\n".join(
        render_decision(family) for family in config["families"]
    )
    text += "}\n"

    out_dir.mkdir(parents=True, exist_ok=True)
    # newline handling: write_bytes prevents any platform newline translation.
    (out_dir / FILENAME).write_bytes(text.encode("utf-8"))
    print(f"WROTE {FILENAME}: {len(text.splitlines())} lines -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
