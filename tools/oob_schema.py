#!/usr/bin/env python3
"""Load and validate the versioned universal OOB-family data schema."""

from __future__ import annotations

import json
import re
from pathlib import Path


SCHEMA_VERSION = 3
DELIVERY_STRATEGY = "fixed_oob_then_home_preset_else_reference_transfer"
COUNTRY_TAG = re.compile(r"^[A-Z0-9]{3}$")


class SchemaError(ValueError):
    """Raised when data/oob_families.json does not match the supported schema."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SchemaError(message)


def require_key(mapping: dict, key: str, context: str) -> object:
    require(key in mapping, f"{context}: missing {key}")
    return mapping[key]


def require_positive_int(value: object, context: str) -> None:
    require(
        isinstance(value, int) and not isinstance(value, bool) and value > 0,
        f"{context}: expected a positive integer",
    )


def validate_preset(preset: object, context: str, *, nullable: bool = False) -> None:
    if nullable and preset is None:
        return
    require(isinstance(preset, dict), f"{context}: expected an object")
    require(
        isinstance(require_key(preset, "name", context), str),
        f"{context}.name: expected text",
    )
    require(
        isinstance(require_key(preset, "hull", context), str),
        f"{context}.hull: expected text",
    )


def validate_delivery(delivery: object, context: str) -> None:
    require(isinstance(delivery, dict), f"{context}: expected an object")
    strategy = require_key(delivery, "strategy", context)
    require(
        strategy == DELIVERY_STRATEGY,
        f"{context}.strategy: unsupported strategy {strategy!r}",
    )

    executor_tag = require_key(delivery, "fixed_oob_executor_tag", context)
    require(
        isinstance(executor_tag, str)
        and COUNTRY_TAG.fullmatch(executor_tag) is not None,
        f"{context}.fixed_oob_executor_tag: expected a three-character country tag",
    )
    fallback_tag = require_key(delivery, "fallback_owner_tag", context)
    require(
        isinstance(fallback_tag, str)
        and COUNTRY_TAG.fullmatch(fallback_tag) is not None,
        f"{context}.fallback_owner_tag: expected a three-character country tag",
    )
    require_positive_int(
        require_key(delivery, "batches", context),
        f"{context}.batches",
    )
    require_positive_int(
        require_key(delivery, "ships_per_batch", context),
        f"{context}.ships_per_batch",
    )

    own_country = require_key(delivery, "own_country", context)
    require(
        isinstance(own_country, dict),
        f"{context}.own_country: expected an object",
    )
    own_tag = require_key(own_country, "tag", f"{context}.own_country")
    require(
        isinstance(own_tag, str) and COUNTRY_TAG.fullmatch(own_tag) is not None,
        f"{context}.own_country.tag: expected a three-character country tag",
    )
    validate_preset(
        require_key(own_country, "preset_1936", f"{context}.own_country"),
        f"{context}.own_country.preset_1936",
    )
    validate_preset(
        require_key(own_country, "preset_1939", f"{context}.own_country"),
        f"{context}.own_country.preset_1939",
        nullable=True,
    )


def require_text_fields(mapping: dict, fields: tuple[str, ...], context: str) -> None:
    for field in fields:
        value = require_key(mapping, field, context)
        require(isinstance(value, str) and value, f"{context}.{field}: expected text")


def validate_localisation(config: dict, families: list[dict]) -> None:
    loc = require_key(config, "localisation", "root")
    require(isinstance(loc, dict), "root.localisation: expected an object")
    languages = require_key(loc, "languages", "root.localisation")
    require(
        isinstance(languages, list)
        and languages
        and all(isinstance(language, str) and language for language in languages),
        "root.localisation.languages: expected a non-empty array of language names",
    )
    require(
        len(languages) == len(set(languages)),
        "root.localisation.languages: duplicate language",
    )
    require(
        isinstance(require_key(loc, "category_key", "root.localisation"), str),
        "root.localisation.category_key: expected text",
    )

    category = require_key(loc, "category", "root.localisation")
    require(isinstance(category, dict), "root.localisation.category: expected an object")
    shared_keys = require_key(loc, "shared_keys", "root.localisation")
    require(
        isinstance(shared_keys, dict),
        "root.localisation.shared_keys: expected an object",
    )
    for language in languages:
        language_category = require_key(
            category, language, "root.localisation.category"
        )
        require(
            isinstance(language_category, dict),
            f"root.localisation.category.{language}: expected an object",
        )
        require_text_fields(
            language_category,
            ("name", "desc"),
            f"root.localisation.category.{language}",
        )
    for key, entry in shared_keys.items():
        require(
            isinstance(entry, dict),
            f"root.localisation.shared_keys.{key}: expected an object",
        )
        for language in languages:
            require(
                isinstance(
                    require_key(entry, language, f"root.localisation.shared_keys.{key}"),
                    str,
                ),
                f"root.localisation.shared_keys.{key}.{language}: expected text",
            )
    for index, family in enumerate(families):
        family_loc = require_key(family, "localisation", f"families[{index}]")
        require(
            isinstance(family_loc, dict),
            f"families[{index}].localisation: expected an object",
        )
        for language in languages:
            entry = require_key(
                family_loc, language, f"families[{index}].localisation"
            )
            require(
                isinstance(entry, dict),
                f"families[{index}].localisation.{language}: expected an object",
            )
            require_text_fields(
                entry,
                ("name", "desc", "tt"),
                f"families[{index}].localisation.{language}",
            )


def validate_config(config: object) -> dict:
    require(isinstance(config, dict), "root: expected an object")
    version = require_key(config, "schema_version", "root")
    require(
        version == SCHEMA_VERSION,
        f"root.schema_version: expected {SCHEMA_VERSION}, found {version!r}",
    )
    legacy_root_fields = {"owner_tag", "batches", "ships_per_batch"} & set(config)
    require(
        not legacy_root_fields,
        "root: schema v3 forbids legacy global delivery fields "
        + ", ".join(sorted(legacy_root_fields)),
    )
    require(
        isinstance(require_key(config, "description", "root"), str),
        "root.description: expected text",
    )
    families = require_key(config, "families", "root")
    require(
        isinstance(families, list) and families,
        "root.families: expected a non-empty array",
    )

    unique_fields = ("name", "oob_slug", "decision_key", "flag_slug")
    seen = {field: set() for field in unique_fields}
    for index, family in enumerate(families):
        context = f"families[{index}]"
        require(isinstance(family, dict), f"{context}: expected an object")
        legacy_family_fields = {"fallback_owner_tag", "own_country"} & set(family)
        require(
            not legacy_family_fields,
            f"{context}: schema v3 requires legacy delivery fields under delivery: "
            + ", ".join(sorted(legacy_family_fields)),
        )
        for field in unique_fields:
            value = require_key(family, field, context)
            require(
                isinstance(value, str) and value,
                f"{context}.{field}: expected text",
            )
            require(
                value not in seen[field],
                f"{context}.{field}: duplicate value {value!r}",
            )
            seen[field].add(value)
        require_text_fields(
            family,
            (
                "port_name",
                "fleet_name",
                "task_force_name",
                "ship_name_prefix",
                "version_name",
                "definition",
                "hull",
                "variant_created_flag",
            ),
            context,
        )
        require_positive_int(
            require_key(family, "province", context),
            f"{context}.province",
        )
        require_positive_int(
            require_key(family, "manpower", context),
            f"{context}.manpower",
        )
        require(
            isinstance(require_key(family, "tech_indent_shallow", context), bool),
            f"{context}.tech_indent_shallow: expected true or false",
        )
        techs = require_key(family, "techs", context)
        require(
            isinstance(techs, list)
            and techs
            and all(isinstance(tech, str) and tech for tech in techs),
            f"{context}.techs: expected a non-empty array of technology names",
        )
        modules = require_key(family, "variant_modules", context)
        require(
            isinstance(modules, dict)
            and modules
            and all(
                isinstance(slot, str)
                and slot
                and isinstance(module, str)
                and module
                for slot, module in modules.items()
            ),
            f"{context}.variant_modules: expected a non-empty slot-to-module object",
        )
        validate_delivery(
            require_key(family, "delivery", context),
            f"{context}.delivery",
        )

    validate_localisation(config, families)
    return config


def load_oob_config(path: Path) -> dict:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SchemaError(f"cannot read {path}: {error}") from error
    return validate_config(config)
