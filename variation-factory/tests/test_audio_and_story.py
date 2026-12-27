#!/usr/bin/env python3
"""
Verification Test Suite for Pillar 1B (12-Genre Audio Variation Factory),
Pillar 2 (6-Profile Multi-Platform Story Variations & Harness Scaffolder),
Master Hub hygiene, and the universal-variation-factory Agent Skill.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import audio_variations as av
import create_story_harness as csh
import story_variations as sv

MAX_WAV_BYTES = int(1.5 * 1024 * 1024)
MAX_TOTAL_AUDIO_BYTES = int(8.0 * 1024 * 1024)
MAX_REPO_FILE_BYTES = int(1.8 * 1024 * 1024)

EXPECTED_AUDIO_PRESETS = [
    "drift_phonk_144",
    "memphis_vhs_126",
    "brazilian_funk_130",
    "dark_cowbell_152",
    "hyper_drift_138",
    "night_chillstep_140",
    "rain_lofi_82",
    "cyberpunk_synth_118",
    "halftime_sub_85",
    "deep_ambient_70",
    "garage_break_132",
    "industrial_acid_136",
]

EXPECTED_SUBLAYERS = [
    "subharmonic_grit",
    "tape_wow_flutter",
    "octave_ghost_cowbell",
    "vinyl_rain_bed",
    "stereo_shimmer",
    "sidechain_pump",
]

EXPECTED_STORY_PROFILES = {
    "youtube_doc_16x9": "16:9",
    "viral_short_9x16": "9:16",
    "technical_deep_dive": "16:9",
    "archival_broadcast": "4:3",
    "cinematic_teaser": "2.39:1",
    "social_carousel_thread": "4:5",
}


class TestAudioVariationFactory(unittest.TestCase):
    def test_12_presets_catalog_and_generated_matrix(self) -> None:
        presets = av.load_presets()
        self.assertEqual(list(presets.keys()), EXPECTED_AUDIO_PRESETS)

        matrix_path = ROOT / "generated_audio" / "variation_matrix.json"
        self.assertTrue(matrix_path.exists(), "generated_audio/variation_matrix.json must exist")
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))

        self.assertEqual(matrix["preset_count"], 12)
        self.assertEqual(matrix["unique_sha256_count"], 12)
        self.assertTrue(matrix["all_unique"])
        self.assertLess(matrix["total_wav_bytes"], MAX_TOTAL_AUDIO_BYTES)

        seen_hashes = set()
        for entry in matrix["variations"]:
            wav_path = ROOT / "generated_audio" / entry["wav_file"]
            self.assertTrue(wav_path.exists(), f"Missing WAV: {wav_path}")
            size = wav_path.stat().st_size
            self.assertGreater(size, 50_000)
            self.assertLess(size, MAX_WAV_BYTES)

            with wave.open(str(wav_path), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 2)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertGreaterEqual(wf.getframerate(), 22050)
                dur = wf.getnframes() / float(wf.getframerate())
                self.assertGreaterEqual(dur, 3.8)
                self.assertLessEqual(dur, 5.5)

            # Non-silent, non-clipping, club-safe mono sub, real spectral centroid
            self.assertGreater(entry["rms_dbfs"], -30.0)
            self.assertLessEqual(entry["peak_dbfs"], -0.1)
            self.assertGreater(entry["spectral_centroid_hz"], 250.0)
            self.assertGreaterEqual(entry["sub_mono_correlation"], 0.75)
            seen_hashes.add(entry["sha256"])

        self.assertEqual(len(seen_hashes), 12)

    def test_live_synthesis_all_12_presets_distinct(self) -> None:
        presets = av.load_presets()
        hashes = set()
        for idx, pid in enumerate(EXPECTED_AUDIO_PRESETS):
            rec = presets[pid]
            stereo = av.synthesize_recipe(rec, duration_s=0.6, sr=22050, seed=100 + idx)
            raw = av.encode_wav_bytes(stereo, sr=22050)
            metrics = av.analyze_audio(stereo, sr=22050, bpm=rec["bpm"], wav_bytes=raw)
            self.assertGreater(metrics["rms_dbfs"], -32.0, f"{pid} appears silent")
            self.assertLessEqual(metrics["peak_dbfs"], -0.05, f"{pid} clipped")
            hashes.add(metrics["sha256"])
        self.assertEqual(len(hashes), 12)

    def test_6_hot_injectable_sublayers_affect_audio(self) -> None:
        presets = av.load_presets()
        base = av.inject_sublayers(presets["drift_phonk_144"], replace=[])
        base_buf = av.synthesize_recipe(base, duration_s=0.8, sr=22050, seed=777)
        base_metrics = av.analyze_audio(base_buf, sr=22050, bpm=base["bpm"])

        sub_hashes = {base_metrics["sha256"]}
        for sub in EXPECTED_SUBLAYERS:
            mod = av.inject_sublayers(base, replace=[sub])
            buf = av.synthesize_recipe(mod, duration_s=0.8, sr=22050, seed=777)
            m = av.analyze_audio(buf, sr=22050, bpm=mod["bpm"])
            self.assertNotEqual(
                m["sha256"],
                base_metrics["sha256"],
                f"Sublayer '{sub}' had no measurable effect on output WAV",
            )
            self.assertLessEqual(m["peak_dbfs"], -0.05)
            sub_hashes.add(m["sha256"])
        self.assertEqual(len(sub_hashes), 7)  # base + 6 distinct sublayer variants

        with self.assertRaises(ValueError):
            av.inject_sublayers(base, add=["nonexistent_sublayer"])

    def test_mutate_and_crossbreed_determinism(self) -> None:
        presets = av.load_presets()
        a = presets["drift_phonk_144"]
        b = presets["rain_lofi_82"]

        m1 = av.mutate_recipe(a, seed=42, intensity=0.35)
        m2 = av.mutate_recipe(a, seed=42, intensity=0.35)
        m3 = av.mutate_recipe(a, seed=99, intensity=0.35)
        self.assertEqual(m1, m2)
        self.assertNotEqual(m1["bpm"], m3["bpm"])

        h1 = av.crossbreed_recipes(a, b, ratio=0.5, seed=12)
        h2 = av.crossbreed_recipes(a, b, ratio=0.5, seed=12)
        self.assertEqual(h1, h2)
        self.assertAlmostEqual(h1["bpm"], (a["bpm"] + b["bpm"]) / 2.0, places=1)
        self.assertEqual(h1["lineage"]["operation"], "crossbreed")

        buf1 = av.synthesize_recipe(h1, duration_s=0.6, sr=22050, seed=55)
        buf2 = av.synthesize_recipe(h2, duration_s=0.6, sr=22050, seed=55)
        self.assertEqual(
            av.analyze_audio(buf1, 22050, h1["bpm"])["sha256"],
            av.analyze_audio(buf2, 22050, h2["bpm"])["sha256"],
        )


class TestStoryVariationsAndScaffolder(unittest.TestCase):
    def test_lake_mead_6_profiles_verified(self) -> None:
        out_root = ROOT / "generated_stories" / "lake-mead-6x"
        manifest_path = out_root / "variations_manifest.json"
        comp_html = out_root / "variations_comparison.html"
        self.assertTrue(manifest_path.exists())
        self.assertTrue(comp_html.exists())

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["profile_count"], 6)
        by_id = {p["id"]: p for p in manifest["profiles"]}
        self.assertEqual(set(by_id.keys()), set(EXPECTED_STORY_PROFILES.keys()))

        for pid, expected_aspect in EXPECTED_STORY_PROFILES.items():
            p_dir = out_root / pid
            var_path = p_dir / "story_variation.json"
            self.assertTrue(var_path.exists())
            self.assertTrue((p_dir / "narration.md").exists())
            self.assertTrue((p_dir / "captions.en.srt").exists())
            self.assertTrue((p_dir / "captions.en.vtt").exists())

            var_pkg = json.loads(var_path.read_text(encoding="utf-8"))
            vp = var_pkg["variation_profile"]
            self.assertEqual(vp["aspect_ratio"], expected_aspect)
            self.assertTrue(vp["provenance_verified"])
            self.assertGreaterEqual(vp["verified_claims"], 8)

            # Safe-zone bounds sanity
            sz = vp["safe_zone"]
            for k in ("top_pct", "bottom_pct", "left_pct", "right_pct"):
                self.assertGreaterEqual(sz[k], 0.0)
                self.assertLessEqual(sz[k], 40.0)
            self.assertGreater(100.0 - sz["top_pct"] - sz["bottom_pct"], 40.0)
            self.assertGreater(100.0 - sz["left_pct"] - sz["right_pct"], 40.0)

            # Strict monotonic shot timeline
            prev_out = 0.0
            for shot in var_pkg["shots"]:
                self.assertAlmostEqual(shot["in_s"], prev_out, places=2)
                self.assertGreater(shot["out_s"], shot["in_s"])
                prev_out = shot["out_s"]

            # Profile-specific invariants
            if pid == "viral_short_9x16":
                self.assertLessEqual(vp["hook_duration_s"], 2.2)
                self.assertEqual(vp["target_wpm"], 175)
                self.assertLessEqual(vp["total_duration_s"], 48.0)
            elif pid == "cinematic_teaser":
                self.assertLessEqual(vp["total_duration_s"], 30.0)
                cue_descs = " ".join(c["description"].lower() for c in var_pkg["audio_map"])
                self.assertIn("swell", cue_descs)
            elif pid == "archival_broadcast":
                self.assertEqual(vp["target_wpm"], 130)
                for shot in var_pkg["shots"]:
                    self.assertIsNotNone(shot["lower_third"])
                    self.assertTrue(shot["lower_third"]["date_label"])
                    self.assertIn("ken_burns_zoom_box", shot["metadata"])
            elif pid == "social_carousel_thread":
                slides_path = p_dir / "carousel_slides.json"
                thread_path = p_dir / "thread.md"
                self.assertTrue(slides_path.exists())
                self.assertTrue(thread_path.exists())
                slides = json.loads(slides_path.read_text(encoding="utf-8"))
                self.assertEqual(len(slides), 10)
                for s in slides:
                    self.assertTrue(s["alt_text"].strip())
                thread_txt = thread_path.read_text(encoding="utf-8")
                self.assertIn("## X (Twitter) Thread", thread_txt)
                self.assertIn("## Bluesky Thread", thread_txt)
                self.assertIn("## LinkedIn Carousel Caption", thread_txt)

    def test_scaffolded_paper_demo_and_fresh_scaffold_pass(self) -> None:
        # 1. Run pre-scaffolded paper-to-story tests
        demo_dir = ROOT / "scaffolded_demo" / "paper-to-story"
        res = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(demo_dir / "tests")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, f"paper-to-story tests failed:\n{res.stdout}\n{res.stderr}")

        # 2. Scaffold a brand-new harness in a temp dir, run its tests, and feed into story_variations
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "podcast-to-story"
            info = csh.scaffold_story_harness(
                name="podcast-to-story",
                out_dir=target,
                domain="Podcast Transcript",
                input_formats="markdown,txt",
            )
            self.assertEqual(info["kebab_name"], "podcast-to-story")
            test_run = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", str(target / "tests")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(test_run.returncode, 0, f"Fresh scaffold tests failed:\n{test_run.stderr}")

            # End-to-end chain: scaffolded harness -> story.json -> 6 platform variations
            story_out = Path(tmp) / "story_out"
            cli_run = subprocess.run(
                [sys.executable, str(target / "cli.py"), "--input", str(target / "sample_input.md"), "--out", str(story_out)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cli_run.returncode, 0, cli_run.stderr)
            var_out = Path(tmp) / "var_6x"
            manifest = sv.generate_story_variations(story_out / "story.json", var_out)
            self.assertEqual(manifest["profile_count"], 6)
            self.assertTrue((var_out / "variations_comparison.html").exists())


class TestSkillAndRepoHygiene(unittest.TestCase):
    def test_universal_variation_factory_skill_frontmatter_and_router(self) -> None:
        skill_roots = [ROOT / "skills" / "universal-variation-factory"]
        home = Path.home()
        for global_dir in (
            home / ".gemini" / "config" / "skills" / "universal-variation-factory",
            home / ".gemini" / "antigravity" / "skills" / "universal-variation-factory",
        ):
            if global_dir.exists():
                skill_roots.append(global_dir)

        for sroot in skill_roots:
            skill_md = sroot / "SKILL.md"
            run_sh = sroot / "scripts" / "run.sh"
            self.assertTrue(skill_md.exists(), f"Missing {skill_md}")
            self.assertTrue(run_sh.exists(), f"Missing {run_sh}")
            self.assertTrue(os.access(run_sh, os.X_OK), f"Not executable: {run_sh}")

            text = skill_md.read_text(encoding="utf-8")
            m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            self.assertIsNotNone(m, f"Invalid YAML frontmatter in {skill_md}")
            fm = m.group(1)
            self.assertIn("name: universal-variation-factory", fm)
            self.assertIn("description:", fm)

            help_res = subprocess.run([str(run_sh), "help"], capture_output=True, text=True, check=False)
            self.assertEqual(help_res.returncode, 0, help_res.stderr)
            self.assertIn("audio", help_res.stdout)
            self.assertIn("story", help_res.stdout)
            self.assertIn("scaffold", help_res.stdout)

    def test_zero_pii_zero_cdn_and_file_size_guardrails(self) -> None:
        owned_files = [
            ROOT / "audio_variations.py",
            ROOT / "Audio-Variation-Deck.html",
            ROOT / "story_variations.py",
            ROOT / "create_story_harness.py",
            ROOT / "index.html",
            ROOT / "README.md",
            ROOT / "recipes" / "audio_12_genres.json",
            ROOT / "recipes" / "story_6_profiles.json",
            ROOT / "skills" / "universal-variation-factory" / "SKILL.md",
            ROOT / "skills" / "universal-variation-factory" / "scripts" / "run.sh",
            ROOT / "generated_stories" / "lake-mead-6x" / "variations_comparison.html",
            ROOT / "generated_stories" / "lake-mead-6x" / "variations_manifest.json",
        ]
        # Add all generated story & scaffolded text files
        for base in (ROOT / "generated_stories", ROOT / "scaffolded_demo"):
            for p in base.rglob("*"):
                if p.is_file() and "__pycache__" not in p.parts:
                    owned_files.append(p)

        forbidden_cdn = ("cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com", "fonts.googleapis.com")
        home_pattern = re.compile(r"/Users/[A-Za-z0-9._-]+/")

        for fpath in owned_files:
            self.assertTrue(fpath.exists(), f"Expected file missing: {fpath}")
            self.assertLess(fpath.stat().st_size, MAX_REPO_FILE_BYTES, f"File exceeds 1.8 MiB: {fpath}")
            if fpath.suffix.lower() in {".py", ".html", ".md", ".json", ".sh", ".srt", ".vtt"}:
                content = fpath.read_text(encoding="utf-8")
                self.assertIsNone(
                    home_pattern.search(content),
                    f"Hardcoded local user home path found in {fpath}",
                )
                if fpath.suffix.lower() == ".html":
                    for cdn in forbidden_cdn:
                        self.assertNotIn(cdn, content, f"External CDN '{cdn}' found in {fpath}")


if __name__ == "__main__":
    unittest.main()
