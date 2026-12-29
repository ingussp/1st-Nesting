"""Validate the shipped message catalogs without importing FreeCAD."""
import ast
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LANG = ROOT / "lng"
PERCENT = re.compile(r"%(?:\([^)]+\))?[#0 +\-]*\d*(?:\.\d+)?[hlL]?[diouxXeEfFgGcrsa%]")


def load(name):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f"Duplicate key in {name}.json")
        return result
    return json.loads((LANG / (name + ".json")).read_text(encoding="utf-8"),
                      object_pairs_hook=unique)


class CatalogTests(unittest.TestCase):
    def test_all_languages(self):
        codes = [item["code"] for item in load("index")]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(set(codes), {p.stem for p in LANG.glob("*.json")} - {"index", "perimeters"})
        english = load("en")
        aliases = load("perimeters")
        for code in codes:
            with self.subTest(language=code):
                catalog = load(code)
                self.assertEqual(set(catalog), set(english))
                for key, text in catalog.items():
                    self.assertIsInstance(text, str, key)
                    self.assertTrue(text.strip(), key)
                    self.assertEqual(PERCENT.findall(text), PERCENT.findall(english[key]), key)
                    self.assertEqual(text.count("\n"), english[key].count("\n"), key)
                for key, caption in aliases[code].items():
                    self.assertEqual(catalog[key], caption, key)
                for key in ("nesting_cli_started", "nesting_cli_version_failed",
                            "nesting_cli_python_package_missing"):
                    if code != "en":
                        self.assertNotEqual(catalog[key], english[key], key)
                self.assertIn("v1.05", catalog["nesting_cli_started"] % "1.05")
        self.assertEqual(english["nesting_cli_started"] % "1.05", "Start nesting - engine v1.05\n")

    def test_literal_translation_keys(self):
        english = load("en")
        for source in ROOT.glob("*.py"):
            tree = ast.parse(source.read_text(encoding="utf-8-sig"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr"
                        and node.args and isinstance(node.args[0], ast.Constant)):
                    self.assertIn(node.args[0].value, english, f"{source.name}:{node.lineno}")
