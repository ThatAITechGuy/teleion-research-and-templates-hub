#!/usr/bin/env python3
"""Comprehensive verification suite for Teleion Creative QA."""

from __future__ import annotations

import importlib.util
import json
import py_compile
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECTS_ROOT = REPO_ROOT.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.antipattern_gate import (  # noqa: E402
    scan_captions_file,
    scan_code_file,
    scan_story_file,
)
from engine.hook_and_intro_architect import (  # noqa: E402
    DEFAULT_PRESETS_PATH,
    PRESETS,
    build_intro_timeline,
    contrast_ratio,
    evaluate_cubic_bezier,
    evaluate_spring,
    verify_preset_craft,
)


class TestAntipatternGateCodeDetection(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_detects_robotic_tts_engines(self) -> None:
        bad_py = self.tmp / "bad_tts.py"
        bad_py.write_text(
            "\n".join([
                "import subprocess",
                "import pyttsx3",
                "from gtts import gTTS",
                'subprocess.run(["say", "-v", "Daniel", "-o", "out.aiff", "Hello"])',
                'subprocess.run(["espeak-ng", "Hello world"])',
            ]) + "\n",
            encoding="utf-8",
        )
        rep = scan_code_file(bad_py, base_dir=self.tmp)
        tts_hits = [f for f in rep.findings if f.code == "AUDIO_ROBOTIC_TTS"]
        self.assertGreaterEqual(len(tts_hits), 4)
        self.assertTrue(all(f.severity == "BLOCK" for f in tts_hits))
        self.assertFalse(rep.ok)

    def test_detects_stretched_text_and_missing_faststart(self) -> None:
        bad_js = self.tmp / "bad_gfx.js"
        bad_js.write_text(
            "\n".join([
                "ctx.scale(1, 1.45);",
                "const r = new THREE.WebGLRenderer({ antialias: true });",
                'const cmd = ["ffmpeg", "-c:v", "libx264", "out.mp4"];',
            ]) + "\n",
            encoding="utf-8",
        )
        rep = scan_code_file(bad_js, base_dir=self.tmp)
        codes = {f.code for f in rep.findings}
        self.assertIn("GRAPHICS_STRETCHED_TEXT", codes)
        self.assertIn("PIPELINE_MISSING_FASTSTART", codes)
        self.assertIn("SHADER_MISSING_ACES_TONEMAPPING", codes)

    def test_detects_no_lowpoly_or_old_fractal(self) -> None:
        bad_scene = self.tmp / "bad_lowpoly.js"
        bad_scene.write_text(
            "\n".join([
                "const m1 = new THREE.MeshStandardMaterial({ flatShading: true });",
                "const m2 = new THREE.MeshBasicMaterial({ wireframe: true });",
                "const g1 = new THREE.SphereGeometry(1, 8, 6);",
                "const g2 = new THREE.ConeGeometry(1.5, 4, 7);",
                "const g3 = new THREE.CylinderGeometry(0.4, 0.4, 2.0, 10);",
                "const gGood = new THREE.CylinderGeometry(0.36, 0.36, 0.32, 24);",
                "const shaderName = 'mandelbrot_perlin_rainbow';",
            ]) + "\n",
            encoding="utf-8",
        )
        rep = scan_code_file(bad_scene, base_dir=self.tmp)
        lp_hits = [f for f in rep.findings if f.code == "NO_LOWPOLY_OR_OLD_FRACTAL"]
        self.assertEqual(len(lp_hits), 6)
        self.assertTrue(all(f.severity == "BLOCK" for f in lp_hits))
        # Confirm 24-segment CylinderGeometry was NOT falsely flagged
        self.assertNotIn(6, {f.line for f in lp_hits})

    def test_upgraded_render_showcase_passes_cleanly(self) -> None:
        showcase = PROJECTS_ROOT / "phonk-studio" / "cinema" / "continuous" / "race" / "render_showcase.py"
        if not showcase.is_file():
            self.skipTest("Sibling phonk-studio workspace not present")
        # Syntax check via py_compile
        py_compile.compile(str(showcase), doraise=True)
        src = showcase.read_text(encoding="utf-8")
        self.assertIn('--audio-mode', src)
        self.assertIn('default="diegetic"', src)
        self.assertIn('--narration-wav', src)
        # Gate scan must pass with 0 BLOCK and 0 WARN
        rep = scan_code_file(showcase, base_dir=PROJECTS_ROOT)
        self.assertEqual(rep.block_count, 0, f"Unexpected BLOCKs: {rep.findings}")
        self.assertEqual(rep.warn_count, 0, f"Unexpected WARNs: {rep.findings}")


class TestAntipatternGateStoryDetection(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_detects_bad_story_intros_slow_holds_wpm_and_lines(self) -> None:
        bad_story = {
            "harness": "article-to-story",
            "title": "Demo",
            "source_ref": "https://example.org/report",
            "hooks": [
                {"angle": "A", "line": "In this video we will explore water levels."},
                {"angle": "B", "line": "In this video we will explore water levels."},
                {"angle": "C", "line": "Welcome to our channel today we will look at data."},
            ],
            "verified_facts": [],
            "audio_plan": {
                "voice_style": "macOS say TTS narration (188 WPM)",
            },
            "beats": [
                {
                    "number": 1, "in_s": 0.0, "out_s": 6.5, "duration": 6.5,
                    "headline": "Welcome to the report",
                    "narration": "Today we will inspect a very long opening sentence with zero hook tension.",
                    "on_screen_text": [],
                    "source_attribution": "",
                    "tension": 0.45,
                },
                {
                    "number": 2, "in_s": 6.5, "out_s": 14.5, "duration": 8.0,
                    "headline": "More info",
                    "narration": "Still holding on a static diagram for eight full seconds.",
                    "on_screen_text": [],
                    "source_attribution": "https://example.org/report",
                    "tension": 0.35,
                },
            ],
        }
        story_file = self.tmp / "story.json"
        story_file.write_text(json.dumps(bad_story), encoding="utf-8")
        srt_file = self.tmp / "captions.en.srt"
        srt_file.write_text(
            "1\n00:00:00,000 --> 00:00:03,000\nLine one of caption\nLine two of caption\nLine three violates limit\n",
            encoding="utf-8",
        )

        rep = scan_story_file(story_file, base_dir=self.tmp)
        codes = {f.code for f in rep.findings}
        self.assertIn("STORY_THROAT_CLEARING_INTRO", codes)
        self.assertIn("STORY_SLOW_HOOK_OPENING", codes)
        self.assertIn("STORY_STATIC_HOLD_TOO_LONG", codes)
        self.assertIn("STORY_CAPTION_WPM_HIGH", codes)
        self.assertIn("STORY_TTS_AUDIO_DEPENDENCY", codes)
        self.assertIn("STORY_DUPLICATE_HOOKS", codes)
        self.assertIn("STORY_UNBACKED_CLAIMS", codes)
        self.assertIn("STORY_MISSING_SILENT_AUTOPLAY_TEXT", codes)
        self.assertIn("CAPTION_TOO_MANY_LINES", codes)

    def test_clean_cinema_story_passes_zero_violations(self) -> None:
        good_story = {
            "harness": "article-to-story",
            "title": "Lake Mead Drops to 27%",
            "source_ref": "https://earthobservatory.nasa.gov/images/150111",
            "hooks": [
                {"angle": "Quantitative Shock", "line": "Lake Mead fell to 27% capacity — lowest since 1937."},
                {"angle": "Split-Screen Contrast", "line": "2000 vs 2022 Landsat views expose 170 feet of mineralized canyon."},
                {"angle": "Scale Plunge", "line": "From orbital Landsat frames down to Hoover Dam intake towers."},
            ],
            "verified_facts": [
                {"date": "2022-07-18", "metric": "27%", "statement": "Lake Mead stood at 27% capacity."},
            ],
            "audio_plan": {
                "narration_wpm": 148,
                "backing_mood": "Diegetic wind + subtle documentary pulse (zero TTS)",
                "target_lufs": -14.0,
            },
            "beats": [
                {
                    "number": 1, "in_s": 0.0, "out_s": 3.0, "duration": 3.0,
                    "headline": "27% CAPACITY",
                    "narration": "Lake Mead stands at twenty-seven percent.",
                    "on_screen_text": ["27% CAPACITY", "LOWEST SINCE 1937"],
                    "audio_cue": "Sub-drop impact + gentle wind bed",
                    "source_attribution": "NASA Earth Observatory (2022-07-22)",
                    "tension": 0.70,
                },
                {
                    "number": 2, "in_s": 3.0, "out_s": 8.0, "duration": 5.0,
                    "headline": "2000 VS 2022 SHORELINE",
                    "narration": "Landsat seven and eight track twenty-two years of drought.",
                    "on_screen_text": ["22-YEAR RECESSION"],
                    "audio_cue": "Warm cello pulse enters",
                    "source_attribution": "USGS / NASA Landsat 7 & 8",
                    "tension": 0.58,
                },
                {
                    "number": 3, "in_s": 8.0, "out_s": 13.5, "duration": 5.5,
                    "headline": "74% WESTERN DROUGHT",
                    "narration": "Seventy-four percent of nine Western states now face active drought.",
                    "on_screen_text": ["74% IN DROUGHT"],
                    "audio_cue": "Percussive data ticks",
                    "source_attribution": "U.S. Drought Monitor (July 2022)",
                    "tension": 0.88,
                },
                {
                    "number": 4, "in_s": 13.5, "out_s": 18.5, "duration": 5.0,
                    "headline": "SOURCE ARCHIVE",
                    "narration": "Every measurement links directly to public Landsat records.",
                    "on_screen_text": ["NASA EARTH OBSERVATORY"],
                    "audio_cue": "Clean chord resolve to silence",
                    "source_attribution": "NASA Earth Observatory (2022-07-22)",
                    "tension": 0.45,
                },
            ],
        }
        sf = self.tmp / "story.json"
        sf.write_text(json.dumps(good_story), encoding="utf-8")
        rep = scan_story_file(sf, base_dir=self.tmp)
        self.assertEqual(rep.block_count, 0, f"Unexpected BLOCKs: {rep.findings}")
        self.assertEqual(rep.warn_count, 0, f"Unexpected WARNs: {rep.findings}")


class TestHookArchitectAndLabParity(unittest.TestCase):
    def test_all_six_presets_verified_and_exported(self) -> None:
        self.assertEqual(len(PRESETS), 6)
        catalog = json.loads(DEFAULT_PRESETS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(catalog["preset_count"], 6)
        self.assertEqual({p["id"] for p in catalog["presets"]}, set(PRESETS.keys()))

        for pid, preset in PRESETS.items():
            ver = verify_preset_craft(preset)
            self.assertTrue(ver["passed"], f"Preset {pid} failed craft verification: {ver}")
            self.assertGreaterEqual(ver["headline_contrast_ratio"], 7.0)
            self.assertGreaterEqual(ver["subhead_contrast_ratio"], 4.5)
            self.assertTrue(ver["checks"]["no_lowpoly_or_old_fractal"])

            tl = build_intro_timeline(pid, fps=24)
            self.assertEqual(tl["total_frames"], 120)
            self.assertEqual(len(tl["keyframes"]), 121)
            # Frame 0 never opens black (exposure >= 0.35)
            self.assertGreaterEqual(tl["keyframes"][0]["exposure_reveal"], 0.35)
            # Spring & bezier reach target smoothly
            self.assertGreater(tl["keyframes"][-1]["headline_spring"], 0.98)
            self.assertGreaterEqual(len(tl["zero_tts_audio_cues"]), 4)

    def test_easing_and_contrast_math(self) -> None:
        self.assertAlmostEqual(evaluate_cubic_bezier(0.0, 0.16, 1.0, 0.3, 1.0), 0.0, places=4)
        self.assertAlmostEqual(evaluate_cubic_bezier(1.0, 0.16, 1.0, 0.3, 1.0), 1.0, places=4)
        self.assertGreater(evaluate_cubic_bezier(0.25, 0.16, 1.0, 0.3, 1.0), 0.60)
        self.assertAlmostEqual(evaluate_spring(0.0), 0.0, places=4)
        self.assertGreater(evaluate_spring(1.2), 0.98)
        self.assertGreater(contrast_ratio("#f8fafc", "#080d16"), 17.0)

    def test_intro_hook_lab_html_parity_and_self_qa(self) -> None:
        lab_path = REPO_ROOT / "graphics" / "Intro-Hook-Lab.html"
        html = lab_path.read_text(encoding="utf-8")
        # All 6 preset IDs must exist in Intro-Hook-Lab.html
        for pid in PRESETS:
            self.assertIn(f"'{pid}'", html, f"Preset {pid} missing from Intro-Hook-Lab.html")
        # Must remain 100% offline (no external http(s) script/stylesheet CDN links)
        self.assertIsNone(re.search(r"<(?:script|link)[^>]+https?://", html, re.IGNORECASE))
        # Must expose Web Audio zero-TTS engine, safe-area guide, and NO_LOWPOLY_OR_OLD_FRACTAL inspector check
        self.assertIn("AudioContext", html)
        self.assertIn("TITLE SAFE 5.0%", html)
        self.assertIn("NO_LOWPOLY_OR_OLD_FRACTAL", html)
        # Scanning Intro-Hook-Lab.html itself with antipattern_gate must pass with 0 BLOCKs
        rep = scan_code_file(lab_path, base_dir=REPO_ROOT)
        self.assertEqual(rep.block_count, 0, f"Intro-Hook-Lab.html failed gate: {rep.findings}")


class TestSanitizerAndFootprint(unittest.TestCase):
    def test_repo_passes_strict_sanitizer_zero_findings(self) -> None:
        san_path = PROJECTS_ROOT / "github-teleion-publisher" / "sanitizer.py"
        if not san_path.is_file():
            self.skipTest("Sibling github-teleion-publisher/sanitizer.py not present")
        spec = importlib.util.spec_from_file_location("teleion_sanitizer", san_path)
        assert spec and spec.loader
        sanitizer = importlib.util.module_from_spec(spec)
        sys.modules["teleion_sanitizer"] = sanitizer
        spec.loader.exec_module(sanitizer)

        report = sanitizer.scan_tree(REPO_ROOT, strict_local_paths=True)
        self.assertTrue(report.ok, f"Sanitizer blocked: {[f.to_dict() for f in report.findings]}")
        self.assertEqual(len(report.findings), 0, f"Sanitizer findings: {[f.to_dict() for f in report.findings]}")
        # Keep total footprint strictly < 5 MB
        self.assertLess(report.total_bytes_passed, 5 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
