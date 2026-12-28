#!/usr/bin/env python3
"""Unit tests for catalog integrity, deduplication, README/media/JSONL/recipes sync, and zero path leaks."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import verify_catalog as vc


class TestAwesomeHubV2(unittest.TestCase):
    def test_catalog_schema_and_dedup(self) -> None:
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        errors = vc.validate_schema(catalog)
        self.assertEqual(errors, [], f"Schema errors: {errors}")

    def test_readme_contains_every_catalog_entry(self) -> None:
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        errors = vc.check_readme_sync(catalog)
        self.assertEqual(errors, [], f"README sync errors: {errors}")

    def test_agent_and_recipe_files_exist(self) -> None:
        for rel in [
            "README.md", "catalog.json", "QUALITY_RUBRIC.md", "CONTRIBUTING.md",
            "LICENSE", "docs/index.html", "llms.txt", "AGENTS.md", "INSIGHTS.md",
            "data/cases.jsonl", "data/resources.jsonl",
        ]:
            self.assertTrue((ROOT / rel).exists(), f"Missing required file: {rel}")

    def test_cases_jsonl_and_media_assets_valid(self) -> None:
        cases = [json.loads(ln) for ln in (ROOT / "data/cases.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertGreaterEqual(len(cases), 4)
        for c in cases:
            self.assertTrue((ROOT / c["media_gif"]).exists(), f"Missing media asset: {c['media_gif']}")
            self.assertTrue((ROOT / c["media_sheet"]).exists(), f"Missing media sheet: {c['media_sheet']}")
            self.assertTrue((ROOT / c["recipe_path"]).exists(), f"Missing recipe: {c['recipe_path']}")

    def test_no_local_home_path_leaks(self) -> None:
        for rel in ["README.md", "catalog.json", "QUALITY_RUBRIC.md", "docs/index.html", "llms.txt", "AGENTS.md", "INSIGHTS.md", "data/cases.jsonl", "data/resources.jsonl"]:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("/Users/", text, f"Local macOS home path leaked in {rel}")
            self.assertNotIn("C:\\Users\\", text, f"Local Windows home path leaked in {rel}")


if __name__ == "__main__":
    unittest.main()
