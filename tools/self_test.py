#!/usr/bin/env python3
"""Canary tests for validators and equivalence comparators.

Every check must accept a clean synthetic fixture and reject an injected
fault. Fixtures live only in temporary directories and never touch src/ or
the stable baseline manifest.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import oob_schema  # noqa: E402


def load_tool(filename: str, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, TOOLS / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {filename}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate = load_tool("validate.py", "navy_validate_canary")
compare_oob = load_tool("compare_oob.py", "navy_compare_oob_canary")
compare_decisions = load_tool(
    "compare_decisions.py", "navy_compare_decisions_canary"
)
compare_localisation = load_tool(
    "compare_localisation.py", "navy_compare_localisation_canary"
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_quietly(module) -> int:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(
        io.StringIO()
    ):
        return module.main()


class SchemaCanaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.clean = json.loads(
            (ROOT / "data" / "oob_families.json").read_text(encoding="utf-8")
        )

    def test_clean_schema_passes(self) -> None:
        checked = oob_schema.validate_config(copy.deepcopy(self.clean))
        self.assertEqual(len(checked["families"]), len(self.clean["families"]))

    def assert_schema_fault(self, mutate) -> None:
        broken = copy.deepcopy(self.clean)
        mutate(broken)
        with self.assertRaises(oob_schema.SchemaError):
            oob_schema.validate_config(broken)

    def test_old_schema_is_rejected(self) -> None:
        self.assert_schema_fault(lambda data: data.__setitem__("schema_version", 2))

    def test_duplicate_slug_is_rejected(self) -> None:
        self.assert_schema_fault(
            lambda data: data["families"][1].__setitem__(
                "oob_slug", data["families"][0]["oob_slug"]
            )
        )

    def test_missing_delivery_is_rejected(self) -> None:
        self.assert_schema_fault(lambda data: data["families"][0].pop("delivery"))

    def test_invalid_executor_tag_is_rejected(self) -> None:
        self.assert_schema_fault(
            lambda data: data["families"][0]["delivery"].__setitem__(
                "fixed_oob_executor_tag", "TOO_LONG"
            )
        )


class StaticValidatorCanaries(unittest.TestCase):
    def test_manifest_accepts_clean_tree_and_rejects_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mod = root / "src" / "mod"
            mod.mkdir(parents=True)
            launcher = root / "src" / "launcher.mod"
            payload = mod / "payload.txt"
            launcher.write_bytes(b"launcher")
            payload.write_bytes(b"payload")
            manifest = root / "tests" / "baseline.sha256"
            manifest.parent.mkdir()
            manifest.write_text(
                f"{digest(launcher.read_bytes())}  src/launcher.mod\n"
                f"{digest(payload.read_bytes())}  src/mod/payload.txt\n",
                encoding="utf-8",
            )
            config = {
                "baseline_manifest": "tests/baseline.sha256",
                "mod_directory": "src/mod",
                "launcher_file": "src/launcher.mod",
            }
            original_root = validate.ROOT
            validate.ROOT = root
            try:
                clean = validate.Validation()
                validate.validate_manifest(config, clean)
                self.assertEqual(clean.errors, [])

                payload.write_bytes(b"changed")
                broken = validate.Validation()
                validate.validate_manifest(config, broken)
                self.assertTrue(
                    any("Stable baseline changed" in error for error in broken.errors)
                )
            finally:
                validate.ROOT = original_root

    def test_localisation_accepts_bom_and_rejects_missing_bom(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            loc = root / "localisation" / "english"
            loc.mkdir(parents=True)
            path = loc / "test_l_english.yml"
            path.write_bytes(b"\xef\xbb\xbfl_english:\n key:0 \"Value\"\n")
            original_root = validate.ROOT
            validate.ROOT = root
            try:
                clean = validate.Validation()
                validate.validate_localisation(root, clean)
                self.assertEqual(clean.errors, [])

                path.write_bytes(b"l_english:\n key:0 \"Value\"\n")
                broken = validate.Validation()
                validate.validate_localisation(root, broken)
                self.assertTrue(
                    any("lacks UTF-8 BOM" in error for error in broken.errors)
                )
            finally:
                validate.ROOT = original_root

    def test_brace_checker_rejects_unbalanced_script(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "broken.txt").write_text("effect = {\n", encoding="utf-8")
            result = validate.Validation()
            original_root = validate.ROOT
            validate.ROOT = root
            try:
                validate.validate_braces(root, result)
            finally:
                validate.ROOT = original_root
            self.assertTrue(any("Unbalanced braces" in error for error in result.errors))


class ComparatorCanaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config_bytes = (ROOT / "data" / "oob_families.json").read_bytes()
        cls.config = json.loads(cls.config_bytes)

    def test_oob_comparator_rejects_byte_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "oob_families.json"
            manifest = root / "baseline.sha256"
            generated = root / "generated"
            generated.mkdir()
            data.write_bytes(self.config_bytes)
            name = f"{self.config['families'][0]['oob_slug']}_b001.txt"
            content = b"units = {}\n"
            (generated / name).write_bytes(content)
            manifest.write_text(
                f"{digest(content)}  {compare_oob.SRC_PREFIX}{name}\n",
                encoding="utf-8",
            )
            originals = (
                compare_oob.DATA_PATH,
                compare_oob.MANIFEST,
                compare_oob.GEN_DIR,
            )
            compare_oob.DATA_PATH, compare_oob.MANIFEST, compare_oob.GEN_DIR = (
                data,
                manifest,
                generated,
            )
            try:
                self.assertEqual(run_quietly(compare_oob), 0)
                (generated / name).write_bytes(b"changed")
                self.assertNotEqual(run_quietly(compare_oob), 0)
            finally:
                (
                    compare_oob.DATA_PATH,
                    compare_oob.MANIFEST,
                    compare_oob.GEN_DIR,
                ) = originals

    def test_decisions_comparator_rejects_byte_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "oob_families.json"
            manifest = root / "baseline.sha256"
            generated = root / "decisions.txt"
            data.write_bytes(self.config_bytes)
            content = b"decisions = {}\n"
            generated.write_bytes(content)
            manifest.write_text(
                f"{digest(content)}  {compare_decisions.BASELINE_REL}\n",
                encoding="utf-8",
            )
            originals = (
                compare_decisions.DATA_PATH,
                compare_decisions.MANIFEST,
                compare_decisions.GEN_FILE,
                compare_decisions.ROOT,
            )
            (
                compare_decisions.DATA_PATH,
                compare_decisions.MANIFEST,
                compare_decisions.GEN_FILE,
                compare_decisions.ROOT,
            ) = (data, manifest, generated, root)
            try:
                self.assertEqual(run_quietly(compare_decisions), 0)
                generated.write_bytes(b"changed")
                self.assertNotEqual(run_quietly(compare_decisions), 0)
            finally:
                (
                    compare_decisions.DATA_PATH,
                    compare_decisions.MANIFEST,
                    compare_decisions.GEN_FILE,
                    compare_decisions.ROOT,
                ) = originals

    def test_localisation_comparator_rejects_byte_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "oob_families.json"
            manifest = root / "baseline.sha256"
            generated = root / "generated"
            data.write_bytes(self.config_bytes)
            rows = []
            files = []
            for language in self.config["localisation"]["languages"]:
                path = (
                    generated
                    / language
                    / f"universal_navy_builder_l_{language}.yml"
                )
                path.parent.mkdir(parents=True, exist_ok=True)
                content = f"l_{language}:\n".encode()
                path.write_bytes(content)
                files.append(path)
                baseline_rel = (
                    f"{compare_localisation.MOD_PREFIX}/{language}/{path.name}"
                )
                rows.append(f"{digest(content)}  {baseline_rel}")
            manifest.write_text("\n".join(rows) + "\n", encoding="utf-8")
            originals = (
                compare_localisation.DATA_PATH,
                compare_localisation.MANIFEST,
                compare_localisation.GEN_DIR,
                compare_localisation.ROOT,
            )
            (
                compare_localisation.DATA_PATH,
                compare_localisation.MANIFEST,
                compare_localisation.GEN_DIR,
                compare_localisation.ROOT,
            ) = (data, manifest, generated, root)
            try:
                self.assertEqual(run_quietly(compare_localisation), 0)
                files[0].write_bytes(b"changed")
                self.assertNotEqual(run_quietly(compare_localisation), 0)
            finally:
                (
                    compare_localisation.DATA_PATH,
                    compare_localisation.MANIFEST,
                    compare_localisation.GEN_DIR,
                    compare_localisation.ROOT,
                ) = originals


if __name__ == "__main__":
    unittest.main(verbosity=2)
