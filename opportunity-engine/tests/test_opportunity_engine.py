#!/usr/bin/env python3
"""Comprehensive unit tests & strict sanitizer gate for teleion-opportunity-engine."""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine.opportunity_engine import (  # noqa: E402
    ARENAS,
    compute_composite_score,
    export_markdown_playbook,
    filter_opportunities,
    load_opportunities,
    match_situation,
    rank_opportunities,
    validate_opportunities,
)

DATA_PATH = PROJECT_ROOT / "data" / "opportunities_54.json"
PLAYBOOK_PATH = PROJECT_ROOT / "docs" / "OPPORTUNITY_PLAYBOOK.md"
MEMO_PATH = PROJECT_ROOT / "docs" / "TELEION_LABS_PRODUCT_AND_GROWTH_IDEAS.md"
HTML_PATH = PROJECT_ROOT / "Open.html"
CLI_PATH = PROJECT_ROOT / "engine" / "opportunity_engine.py"

VOID_HTML_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})


class _TagBalanceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.mismatches: list[str] = []
        self.script_chunks: list[str] = []
        self._in_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "script":
            self._in_script = True
        if t not in VOID_HTML_TAGS:
            self.stack.append(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script":
            self._in_script = False
        if t in VOID_HTML_TAGS:
            return
        if not self.stack or self.stack[-1] != t:
            self.mismatches.append(f"Unexpected </{t}> (stack top: {self.stack[-1] if self.stack else 'EMPTY'})")
        else:
            self.stack.pop()

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self.script_chunks.append(data)


class TestOpportunityDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.meta, cls.cards = load_opportunities(DATA_PATH)

    def test_exact_54_cards_and_8_arenas(self) -> None:
        self.assertEqual(len(self.cards), 54)
        self.assertEqual(self.meta.get("total_opportunities"), 54)
        errors = validate_opportunities(self.cards)
        self.assertEqual(errors, [], f"Validation errors found: {errors}")

        arena_counts = {a: sum(1 for c in self.cards if c["arena"] == a) for a in ARENAS}
        self.assertEqual(len(arena_counts), 8)
        for arena, cnt in arena_counts.items():
            self.assertTrue(6 <= cnt <= 8, f"Arena '{arena}' has {cnt} cards (expected 6..8)")

    def test_unique_ids_and_formula_consistency(self) -> None:
        ids = [c["id"] for c in self.cards]
        self.assertEqual(len(set(ids)), 54)
        for idx, card in enumerate(self.cards, start=1):
            self.assertEqual(card["id"], f"OPP-{idx:02d}")
            expected = compute_composite_score(card)
            self.assertAlmostEqual(float(card["composite_priority_score"]), expected, places=2)
            self.assertGreaterEqual(len(card["use_cases"]), 2)
            self.assertLessEqual(len(card["use_cases"]), 3)
            self.assertGreaterEqual(len(card["assets_reused"]), 1)
            self.assertGreaterEqual(len(card["avoidable_antipatterns"]), 2)
            self.assertTrue(card["first_hour_action"].strip())

    def test_immediate_deadlines_present(self) -> None:
        urgent = filter_opportunities(self.cards, deadline_urgent=True)
        dates = {c["deadline_date"] for c in urgent}
        for required_date in ("2026-12-31", "2027-01-01", "2027-01-08", "2027-01-15", "2027-01-22", "2027-01-31", "2027-02-01"):
            self.assertIn(required_date, dates, f"Missing urgent deadline {required_date}")


class TestSituationMatcherAndFilters(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.meta, cls.cards = load_opportunities(DATA_PATH)

    def test_scenario_1_youtube_ypp_feb2027(self) -> None:
        matches = match_situation(
            "beat Feb 1 2027 YouTube YPP threshold doubling with 1-hour ambient cinema on legacy channels",
            self.cards,
            top_k=3,
        )
        top_ids = [m["card"]["id"] for m in matches]
        self.assertIn("OPP-09", top_ids[:2], f"Expected OPP-09 in top 2, got {top_ids}")
        self.assertIn("OPP-54", top_ids[:3], f"Expected OPP-54 in top 3, got {top_ids}")

    def test_scenario_2_drivalia_dec31_poc(self) -> None:
        matches = match_situation(
            "Dec 31 CA Auto Bank Drivalia Digital Factory mobility vehicle damage computer vision PoC",
            self.cards,
            top_k=3,
        )
        self.assertEqual(matches[0]["card"]["id"], "OPP-48")

    def test_scenario_3_qdrant_zilliz_vector_traps(self) -> None:
        matches = match_situation(
            "Qdrant 4-week inactivity cluster deletion and Zilliz $100 trial split vector database free tier",
            self.cards,
            top_k=3,
        )
        self.assertEqual(matches[0]["card"]["id"], "OPP-43")

    def test_scenario_4_world_labs_marble_jan8(self) -> None:
        matches = match_situation(
            "World Labs Marble Jan 8 2027 shutdown migration kit and open WebGL2 3D alternative",
            self.cards,
            top_k=3,
        )
        self.assertEqual(matches[0]["card"]["id"], "OPP-49")

    def test_scenario_5_field_service_pricing_traps(self) -> None:
        matches = match_situation(
            "Skimmer 49 locations trial Paythepoolman payroll per employee Zenbooker 3rd territory jump",
            self.cards,
            top_k=3,
        )
        self.assertEqual(matches[0]["card"]["id"], "OPP-41")

    def test_scenario_6_mac_disk_rescue_and_local_org_brain(self) -> None:
        matches = match_situation(
            "8 GB Mac disk full rclone offload and air-gapped local JSONL MCP Org Brain for agencies",
            self.cards,
            top_k=3,
        )
        top_ids = [m["card"]["id"] for m in matches[:2]]
        self.assertIn("OPP-35", top_ids, f"Expected OPP-35 in top 2, got {top_ids}")
        self.assertIn("OPP-37", top_ids, f"Expected OPP-37 in top 2, got {top_ids}")

    def test_filters_and_ranking(self) -> None:
        fast = filter_opportunities(self.cards, max_hours=2.0)
        self.assertGreater(len(fast), 0)
        self.assertTrue(all(c["estimated_hours_to_mvp"] <= 2.0 for c in fast))

        arena_filtered = filter_opportunities(self.cards, arena="MAP-Elites")
        self.assertEqual(len(arena_filtered), 6)

        ranked = rank_opportunities(self.cards)
        scores = [c["composite_priority_score"] for c in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_cli_end_to_end(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(CLI_PATH), "--validate", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        res = json.loads(proc.stdout)
        self.assertTrue(res["ok"])
        self.assertEqual(res["count"], 54)

        proc_top = subprocess.run(
            [sys.executable, str(CLI_PATH), "--top", "15", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        top_data = json.loads(proc_top.stdout)
        self.assertEqual(top_data["count"], 15)


class TestExportsDashboardAndDocs(unittest.TestCase):
    def test_markdown_playbook_parity(self) -> None:
        meta, cards = load_opportunities(DATA_PATH)
        self.assertTrue(PLAYBOOK_PATH.exists(), "docs/OPPORTUNITY_PLAYBOOK.md missing")
        with tempfile.TemporaryDirectory() as td:
            generated = export_markdown_playbook(cards, Path(td) / "PLAYBOOK.md", meta=meta)
            gen_text = generated.read_text(encoding="utf-8")
            committed_text = PLAYBOOK_PATH.read_text(encoding="utf-8")
            self.assertEqual(committed_text, gen_text, "Committed PLAYBOOK.md drifted from JSON export")
            for c in cards:
                self.assertIn(f"`{c['id']}`", committed_text)
            for arena in ARENAS:
                self.assertIn(arena, committed_text)

    def test_teleion_labs_ideation_memo_completeness(self) -> None:
        self.assertTrue(MEMO_PATH.exists(), "docs/TELEION_LABS_PRODUCT_AND_GROWTH_IDEAS.md missing")
        text = MEMO_PATH.read_text(encoding="utf-8")
        for n in range(1, 13):
            self.assertIn(f"### Mechanism {n}:", text)
        self.assertIn("$49/company/mo", text)
        self.assertIn("intel.teleionlabs.com", text)
        self.assertIn("30-Day Execution Roadmap", text)

    def test_open_html_balance_embedded_parity_and_js_syntax(self) -> None:
        self.assertTrue(HTML_PATH.exists(), "Open.html missing")
        html = HTML_PATH.read_text(encoding="utf-8")

        # Zero external CDN links
        self.assertNotRegex(html, r'<script[^>]+src=["\']https?://')
        self.assertNotRegex(html, r'<link[^>]+href=["\']https?://')

        # HTML tag balance
        parser = _TagBalanceParser()
        parser.feed(html)
        self.assertEqual(parser.mismatches, [], f"HTML tag mismatches: {parser.mismatches}")
        self.assertEqual(parser.stack, [], f"Unclosed HTML tags: {parser.stack}")

        # Embedded payload parity with data/opportunities_54.json
        m = re.search(r"const OPPORTUNITIES_PAYLOAD = (\{.*?\});", html, re.S)
        self.assertIsNotNone(m, "Embedded OPPORTUNITIES_PAYLOAD not found in Open.html")
        embedded = json.loads(m.group(1).replace("<\\/", "</"))
        disk_payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(embedded["opportunities"]), 54)
        self.assertEqual(
            [c["id"] for c in embedded["opportunities"]],
            [c["id"] for c in disk_payload["opportunities"]],
        )

        # Required UI elements
        for required_id in ('id="situationInput"', 'id="quadrantSvg"', 'id="arenaFilter"', 'id="cardsGrid"'):
            self.assertIn(required_id, html)

        # JS syntax verification using node --check or macOS JavaScriptCore (jsc)
        script_src = "\n".join(parser.script_chunks)
        node_bin = shutil.which("node")
        jsc_bin = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc")
        if node_bin:
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=True) as tf:
                tf.write(script_src)
                tf.flush()
                res = subprocess.run([node_bin, "--check", tf.name], capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, f"Open.html JS syntax error:\n{res.stderr}")
        elif jsc_bin.exists():
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=True) as tf:
                tf.write(f"new Function({json.dumps(script_src)}); print('JS_SYNTAX_OK');\n")
                tf.flush()
                res = subprocess.run([str(jsc_bin), tf.name], capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, f"Open.html JS syntax error via jsc:\n{res.stderr}{res.stdout}")
                self.assertIn("JS_SYNTAX_OK", res.stdout)
        else:
            self.fail("Neither node nor jsc available to verify Open.html JavaScript syntax")


class TestStrictSanitizerGate(unittest.TestCase):
    def test_strict_sanitizer_zero_findings(self) -> None:
        sanitizer_path = PROJECT_ROOT.parent / "github-teleion-publisher" / "sanitizer.py"
        self.assertTrue(sanitizer_path.exists(), "Sibling github-teleion-publisher/sanitizer.py not found")
        spec = importlib.util.spec_from_file_location("teleion_sanitizer", str(sanitizer_path))
        self.assertIsNotNone(spec)
        assert spec is not None and spec.loader is not None
        sanitizer = importlib.util.module_from_spec(spec)
        sys.modules["teleion_sanitizer"] = sanitizer
        spec.loader.exec_module(sanitizer)

        report = sanitizer.scan_tree(PROJECT_ROOT, strict_local_paths=True)
        self.assertTrue(
            report.ok,
            f"Sanitizer blocked {report.files_blocked} files: {[f.to_dict() for f in report.findings]}",
        )
        self.assertEqual(report.files_blocked, 0)
        self.assertEqual(len(report.findings), 0, f"Unexpected findings: {[f.to_dict() for f in report.findings]}")


if __name__ == "__main__":
    unittest.main()
