#!/usr/bin/env python3
"""Automated unit tests for the scaffolded paper-to-story story harness."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS_ROOT = Path(__file__).resolve().parent.parent
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from harnesses.paper_to_story import build_story_package, export_package, run_cli


class TestScaffoldedHarness(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_path = HARNESS_ROOT / "sample_input.md"
        self.raw_text = self.sample_path.read_text(encoding="utf-8")

    def test_build_and_verify_provenance(self) -> None:
        pkg = build_story_package(self.sample_path, source_url="https://example.org/paper")
        self.assertEqual(pkg["harness"], "paper-to-story")
        self.assertGreaterEqual(len(pkg["claims"]), 4)
        self.assertTrue(pkg["provenance"]["all_claims_verified"])
        self.assertEqual(len(pkg["hooks"]), 3)
        self.assertEqual(len({h["strategy"] for h in pkg["hooks"]}), 3)

        # Verify exact verbatim source char-span anchoring for every claim
        for claim in pkg["claims"]:
            anc = claim["anchor"]
            self.assertEqual(self.raw_text[anc["char_start"] : anc["char_end"]], anc["quote_excerpt"])
            self.assertTrue(claim["verified"])

        # Verify monotonic shot timeline
        prev_out = 0.0
        for shot in pkg["shots"]:
            self.assertAlmostEqual(shot["in_s"], prev_out, places=2)
            self.assertGreater(shot["out_s"], shot["in_s"])
            prev_out = shot["out_s"]

    def test_cli_export_and_skill_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = run_cli(["--input", str(self.sample_path), "--out", tmp])
            self.assertEqual(rc, 0)
            story_file = Path(tmp) / "story.json"
            prov_file = Path(tmp) / "provenance.json"
            self.assertTrue(story_file.exists())
            self.assertTrue(prov_file.exists())
            prov = json.loads(prov_file.read_text(encoding="utf-8"))
            self.assertTrue(prov["all_passed"])

        skill_md = (HARNESS_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        self.assertIn("name: paper-to-story", skill_md)
        self.assertIn("description:", skill_md)


if __name__ == "__main__":
    unittest.main()
