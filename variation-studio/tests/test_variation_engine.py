#!/usr/bin/env python3
"""Comprehensive unit tests for Teleion Variation Studio.

Covers:
- All 24 visual looks schema & look_prism.js uniform compatibility
- All 12 audio-visual presets schema & phonk_layers/engine.py 5-stem compatibility
- Full 24 x 12 x 4 = 1,152 matrix composition
- Arbitrary Layer-Between-Layer (LBL) stack operations (insert_between, insert_before, remove_layer, reorder)
- 5-stem audio-reactive bindings & curve evaluation
- Quadtree-stable normalized UV polygon overrides & validation guardrails
- Deterministic seeded recipe mutation & input immutability
- Lossless JSON export/import roundtrip & SHA-256 fingerprinting
- CLI smoke tests
- Offline Open.html integrity & embedded JSON parity
- Strict secret / PII / local-path / binary-size sanitizer gate
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[1]
if str(STUDIO_ROOT) not in sys.path:
    sys.path.insert(0, str(STUDIO_ROOT))

from engine.variation_engine import (
    ELASTICITY_MODELS,
    PHONK_STEMS,
    SEMANTIC_CLASSES,
    STORY_HARNESSES,
    LayerNode,
    LayerStack,
    VariationRecipe,
    bind_audio_reactive,
    bind_uv_polygon_override,
    compose_recipe,
    export_recipe_json,
    import_recipe_json,
    load_audio_variations,
    load_visual_looks,
    mutate_recipe,
    recipe_combinatorics_summary,
)

REQUIRED_LOOK_UNIFORMS = frozenset({
    "hairHue", "hairSat", "hairGlow", "hairLift",
    "lipTint", "skinMicro", "skinWarm",
    "clothHue", "clothSat", "clothMetallic", "clothHolo",
    "accChrome", "lightPower", "lightX", "lightY", "rough",
    "smoothNorm", "celSteps", "noir", "clay", "wire", "sharp",
    "exposure", "bgDim", "relief", "depthStrength", "volume",
    "skin", "elastic", "bgFill", "edgeConf",
})

REQUIRED_AUDIO_PARAMS = frozenset({
    "bass_drive", "bass_hard_clip", "bass_lp", "bass_glide_ms",
    "cowbell_ratio", "cowbell_detune_cents", "cowbell_brightness",
    "cowbell_grit", "cowbell_chord_mix", "cowbell_delay_wet",
    "kick_steps", "snare_steps", "kick_decay", "kick_drive",
    "snare_tone_hz", "snare_decay", "snare_crunch",
    "vocal_base_hz", "vocal_formant_shift", "vocal_grit",
    "drone_lp", "drone_level", "vhs_level", "vhs_crackle",
    "flutter_ms", "reverb_wet", "sidechain_depth", "sidechain_release",
})


class TestPresetCatalogs(unittest.TestCase):
    def test_all_24_visual_looks_schema_and_diversity(self) -> None:
        looks = load_visual_looks()
        self.assertEqual(len(looks), 24)
        ids = [look["id"] for look in looks]
        indices = [look["index"] for look in looks]
        self.assertEqual(len(set(ids)), 24)
        self.assertEqual(indices, list(range(24)))

        categories = set()
        for look in looks:
            categories.add(look["category"])
            self.assertIn(look["elasticity_model"], ELASTICITY_MODELS)
            self.assertEqual(len(look["palette"]), 3)
            missing = REQUIRED_LOOK_UNIFORMS - set(look["uniforms"].keys())
            self.assertEqual(missing, set(), f"Look {look['id']} missing uniforms: {missing}")
            self.assertIn("shader_fx", look)
            self.assertIn("mode_tag", look["shader_fx"])

        # Ensure genuine breadth across all requested aesthetic families
        for expected_cat in (
            "cinema_grade",
            "neural_material",
            "neon_cyber",
            "archival_broadsheet",
            "cel_anime",
            "infrared_thermal",
            "monochrome_silver",
            "bioluminescent_forest",
            "wet_asphalt_motorsport",
            "underwater_caustic",
            "topographic_contour",
            "vr180_depth_accent",
        ):
            self.assertIn(expected_cat, categories)

    def test_all_12_audio_presets_schema_and_5_stems(self) -> None:
        variations = load_audio_variations()
        self.assertEqual(len(variations), 12)
        ids = [v["id"] for v in variations]
        indices = [v["index"] for v in variations]
        self.assertEqual(len(set(ids)), 12)
        self.assertEqual(indices, list(range(12)))

        bpms = set()
        for preset in variations:
            bpms.add(preset["bpm"])
            self.assertGreaterEqual(preset["bpm"], 80.0)
            self.assertLessEqual(preset["bpm"], 170.0)
            self.assertIn("key", preset)
            self.assertIn("scale", preset)
            missing_params = REQUIRED_AUDIO_PARAMS - set(preset["params"].keys())
            self.assertEqual(missing_params, set(), f"Audio {preset['id']} missing params: {missing_params}")
            self.assertEqual(tuple(preset["stem_gains"].keys()), PHONK_STEMS)
            self.assertEqual(tuple(preset["stem_dsp"].keys()), PHONK_STEMS)
            for stem in PHONK_STEMS:
                dsp = preset["stem_dsp"][stem]
                for key in ("gain", "filter_hz", "saturation", "ducking"):
                    self.assertIn(key, dsp)
            self.assertGreaterEqual(len(preset["visual_shader_hooks"]), 3)
            for hook in preset["visual_shader_hooks"]:
                self.assertIn(hook["stem"], PHONK_STEMS)

        self.assertEqual(len(bpms), 12, "All 12 audio presets should have distinct BPM tempos")

    def test_combinatorics_summary(self) -> None:
        summary = recipe_combinatorics_summary()
        self.assertEqual(summary["visual_looks"], 24)
        self.assertEqual(summary["audio_variations"], 12)
        self.assertEqual(summary["story_harnesses"], 4)
        self.assertEqual(summary["semantic_classes"], 6)
        self.assertEqual(summary["elasticity_models"], 3)
        self.assertEqual(summary["phonk_stems"], 5)
        self.assertEqual(summary["base_matrix_combinations"], 1152)


class TestLayerBetweenLayerAndComposition(unittest.TestCase):
    def test_full_24x12x4_matrix_composition(self) -> None:
        looks = load_visual_looks()
        audios = load_audio_variations()
        seen_ids = set()
        for look in looks:
            for audio in audios:
                for harness in STORY_HARNESSES:
                    recipe = compose_recipe(
                        visual_id=look["id"],
                        audio_id=audio["id"],
                        story_harness=harness,
                    )
                    self.assertEqual(len(recipe.layer_stack), 7)
                    self.assertNotIn(recipe.recipe_id, seen_ids)
                    seen_ids.add(recipe.recipe_id)
        self.assertEqual(len(seen_ids), 1152)

    def test_arbitrary_insert_between_remove_and_reorder(self) -> None:
        recipe = compose_recipe(
            visual_id="15_underwater_caustic_reef",
            audio_id="atmospheric_ambient_drift_108",
            story_harness="book-chapter-to-story",
        )
        stack = recipe.layer_stack
        self.assertEqual(
            stack.ids(),
            [
                "L0_bg_plate",
                "L1a_soft_tissue",
                "L1b_skin_sss",
                "L1c_hair_optics",
                "L1d_wardrobe_chrome",
                "L2_neural_uv_brush",
                "L3_stereo_vr180",
            ],
        )

        # Insert between L1b and L1c
        caustic_node = LayerNode(
            id="L1b5_subsurface_caustics",
            name="L1b.5 · Subsurface Caustics",
            kind="post_fx",
            semantic_masks=("face", "body", "clothing"),
            elasticity_model="spring",
            opacity=0.78,
            blend_mode="screen",
            params={"causticIntensity": 0.92},
        )
        stack.insert_between("L1b_skin_sss", caustic_node)
        self.assertEqual(stack.ids().index("L1b5_subsurface_caustics"), 3)

        # Insert at very front (after_id=None)
        backdrop_pre = LayerNode(
            id="L_minus1_sky_dome",
            name="L-1 · Volumetric Sky Dome",
            kind="plate",
            semantic_masks=("background",),
            elasticity_model="kinematic",
        )
        stack.insert_between(None, backdrop_pre)
        self.assertEqual(stack.ids()[0], "L_minus1_sky_dome")

        # Insert before L3
        film_grain = LayerNode(
            id="L25_35mm_halation",
            name="L2.5 · 35mm Halation",
            kind="post_fx",
            semantic_masks=SEMANTIC_CLASSES,
            elasticity_model="learned_lag",
        )
        stack.insert_before("L3_stereo_vr180", film_grain)
        self.assertEqual(stack.ids()[-2], "L25_35mm_halation")

        # Duplicate ID raises ValueError
        with self.assertRaises(ValueError):
            stack.insert_between("L0_bg_plate", caustic_node)

        # Unknown anchor raises KeyError
        with self.assertRaises(KeyError):
            stack.insert_between("nonexistent_layer", LayerNode(id="L_tmp", name="Tmp"))

        # Remove layer
        removed = stack.remove_layer("L_minus1_sky_dome")
        self.assertEqual(removed.id, "L_minus1_sky_dome")
        self.assertNotIn("L_minus1_sky_dome", stack.ids())

        # Reorder stack cleanly
        reversed_ids = list(reversed(stack.ids()))
        stack.reorder(reversed_ids)
        self.assertEqual(stack.ids(), reversed_ids)

        # Invalid reorder permutation raises ValueError
        with self.assertRaises(ValueError):
            stack.reorder(["L0_bg_plate", "L1a_soft_tissue"])

    def test_audio_reactive_bindings_and_evaluation(self) -> None:
        recipe = compose_recipe("01_platinum_neon_hair", "tokyo_drift_144", "article-to-story", attach_default_hooks=False)
        for idx, stem in enumerate(PHONK_STEMS):
            curve = ("linear", "exp", "smooth", "punch", "linear")[idx]
            bind_audio_reactive(
                recipe,
                stem=stem,
                param=f"param_{stem}",
                gain=0.5,
                layer_id="L1c_hair_optics",
                curve=curve,
            )

        self.assertEqual(len(recipe.layer_stack.all_audio_bindings()), 5)
        deltas = recipe.layer_stack.evaluate_audio_frame(
            {"808_sub": 1.0, "cowbell_lead": 0.5, "drums": 0.5, "vocal_chop": 0.25, "fx_glue": 0.0}
        )
        self.assertAlmostEqual(deltas["L1c_hair_optics.param_808_sub"], 0.5, places=4)
        self.assertAlmostEqual(deltas["L1c_hair_optics.param_vocal_chop"], 0.25, places=4)
        self.assertEqual(deltas["L1c_hair_optics.param_fx_glue"], 0.0)

        with self.assertRaises(ValueError):
            bind_audio_reactive(recipe, stem="invalid_stem", param="hairGlow", gain=0.5)

    def test_uv_polygon_override_validation(self) -> None:
        recipe = compose_recipe("09_holographic_iridescent", "cyber_neon_glitch_138", "github-project-to-story")
        ov = bind_uv_polygon_override(
            recipe,
            uv_tri=[[0.2, 0.2], [0.4, 0.2], [0.3, 0.45]],
            overrides={"rgb": [124, 247, 255], "glow": 0.85, "smooth": 0.1},
            semantic_guard="clothing",
        )
        self.assertEqual(ov.semantic_guard, "clothing")
        self.assertEqual(len(recipe.layer_stack.all_uv_overrides()), 1)

        # Out of bounds UV rejected
        with self.assertRaises(ValueError):
            bind_uv_polygon_override(
                recipe,
                uv_tri=[[1.2, 0.2], [0.4, 0.2], [0.3, 0.45]],
                overrides={"glow": 0.5},
            )

        # Zero-area degenerate triangle rejected
        with self.assertRaises(ValueError):
            bind_uv_polygon_override(
                recipe,
                uv_tri=[[0.2, 0.2], [0.3, 0.2], [0.5, 0.2]],
                overrides={"glow": 0.5},
            )


class TestMutationAndSerialization(unittest.TestCase):
    def test_deterministic_mutate_recipe_and_immutability(self) -> None:
        base = compose_recipe("14_wet_asphalt_motorsport", "autobahn_turbo_148", "newspaper-to-story")
        base_fp_before = base.fingerprint()
        base_bpm_before = base.audio_variation["bpm"]

        m1 = mutate_recipe(base, seed=20261227, intensity=0.35)
        m2 = mutate_recipe(base, seed=20261227, intensity=0.35)
        m3 = mutate_recipe(base, seed=999999, intensity=0.35)
        m0 = mutate_recipe(base, seed=20261227, intensity=0.0)

        # Input recipe was never mutated
        self.assertEqual(base.fingerprint(), base_fp_before)
        self.assertEqual(base.audio_variation["bpm"], base_bpm_before)

        # Exact determinism for identical seed + intensity
        self.assertEqual(m1.fingerprint(), m2.fingerprint())
        self.assertEqual(m1.to_json(), m2.to_json())

        # Different seed produces distinct recipe
        self.assertNotEqual(m1.fingerprint(), m3.fingerprint())
        self.assertNotEqual(m1.fingerprint(), base_fp_before)

        # Zero intensity preserves base parameters while recording lineage
        self.assertEqual(m0.visual_look["uniforms"], base.visual_look["uniforms"])
        self.assertEqual(m0.audio_variation["bpm"], base.audio_variation["bpm"])
        self.assertEqual(m0.mutation_lineage["generation"], 1)
        self.assertEqual(m0.mutation_lineage["parent_fingerprint"], base_fp_before)

        # Physical/engine clamps enforced even at intensity=1.0
        extreme = mutate_recipe(base, seed=777, intensity=1.0)
        self.assertGreaterEqual(extreme.audio_variation["bpm"], 76.0)
        self.assertLessEqual(extreme.audio_variation["bpm"], 174.0)
        self.assertGreaterEqual(extreme.visual_look["uniforms"]["bgDim"], 0.20)
        self.assertLessEqual(extreme.visual_look["uniforms"]["bgDim"], 1.0)

    def test_json_export_import_roundtrip(self) -> None:
        recipe = compose_recipe(
            visual_id="18_basalt_wet_heat_neural",
            audio_id="industrial_grime_140",
            story_harness="github-project-to-story",
            extra_layers=[
                (
                    "L1d_wardrobe_chrome",
                    LayerNode(
                        id="L1e_molten_vein_glow",
                        name="L1e · Molten Vein Glow",
                        kind="neural_material",
                        semantic_masks=("clothing", "other"),
                        elasticity_model="learned_lag",
                        opacity=0.88,
                        params={"thermalPalette": 0.72},
                    ),
                )
            ],
        )
        bind_audio_reactive(recipe, "808_sub", "thermalPalette", 0.42, layer_id="L1e_molten_vein_glow", curve="exp")
        bind_uv_polygon_override(
            recipe,
            uv_tri=[[0.35, 0.30], [0.55, 0.30], [0.45, 0.55]],
            overrides={"rgb": [255, 90, 31], "glow": 0.9},
            semantic_guard="clothing",
        )
        mutated = mutate_recipe(recipe, seed=1337, intensity=0.25)

        # In-memory JSON roundtrip
        raw_json = export_recipe_json(mutated)
        restored = import_recipe_json(raw_json)
        self.assertEqual(restored.fingerprint(), mutated.fingerprint())
        self.assertEqual(restored.layer_stack.ids(), mutated.layer_stack.ids())
        self.assertEqual(len(restored.layer_stack.all_uv_overrides()), 1)
        self.assertEqual(len(restored.layer_stack.all_audio_bindings()), len(mutated.layer_stack.all_audio_bindings()))

        # File roundtrip
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = Path(tmpdir) / "recipe.json"
            export_recipe_json(mutated, out_file)
            loaded = import_recipe_json(out_file)
            self.assertEqual(loaded.fingerprint(), mutated.fingerprint())

    def test_cli_execution_smoke(self) -> None:
        proc_list = subprocess.run(
            [sys.executable, "-B", "-m", "engine.variation_engine", "--list"],
            cwd=str(STUDIO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        listing = json.loads(proc_list.stdout)
        self.assertEqual(listing["combinatorics"]["base_matrix_combinations"], 1152)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "cli_recipe.json"
            subprocess.run(
                [
                    sys.executable, "-B", "-m", "engine.variation_engine",
                    "--visual", "17_vr180_stereo_depth_accent",
                    "--audio", "cinematic_orchestral_phonk_120",
                    "--harness", "article-to-story",
                    "--insert-after", "L1c_hair_optics",
                    "--layer-id", "L1c5_depth_rim",
                    "--layer-name", "L1c.5 Depth Rim",
                    "--layer-kind", "stereo_vr",
                    "--masks", "hair,face,clothing",
                    "--mutate-seed", "404",
                    "--intensity", "0.3",
                    "--out", str(out_path),
                ],
                cwd=str(STUDIO_ROOT),
                capture_output=True,
                text=True,
                check=True,
            )
            loaded = import_recipe_json(out_path)
            self.assertIn("L1c5_depth_rim", loaded.layer_stack.ids())
            self.assertEqual(loaded.mutation_lineage["seed"], 404)


class TestOpenHtmlAndSanitizerGate(unittest.TestCase):
    def test_open_html_offline_integrity_and_json_parity(self) -> None:
        html_path = STUDIO_ROOT / "Open.html"
        self.assertTrue(html_path.exists())
        html = html_path.read_text(encoding="utf-8")

        # Zero external CDN script or stylesheet dependencies
        self.assertNotRegex(html, r'<script[^>]+src=["\']https?://')
        self.assertNotRegex(html, r'<link[^>]+href=["\']https?://')

        # Embedded visual & audio JSON match disk presets 100%
        v_match = re.search(
            r'<script id="preset-visual-looks" type="application/json">\s*(.*?)\s*</script>',
            html,
            re.DOTALL,
        )
        a_match = re.search(
            r'<script id="preset-audio-variations" type="application/json">\s*(.*?)\s*</script>',
            html,
            re.DOTALL,
        )
        self.assertIsNotNone(v_match, "Missing embedded visual looks JSON in Open.html")
        self.assertIsNotNone(a_match, "Missing embedded audio variations JSON in Open.html")

        embedded_visual = json.loads(v_match.group(1))
        embedded_audio = json.loads(a_match.group(1))
        disk_visual = json.loads((STUDIO_ROOT / "presets" / "visual_looks_24.json").read_text(encoding="utf-8"))
        disk_audio = json.loads((STUDIO_ROOT / "presets" / "audio_variations_12.json").read_text(encoding="utf-8"))

        self.assertEqual(embedded_visual, disk_visual)
        self.assertEqual(embedded_audio, disk_audio)

    def test_sanitizer_strict_zero_violations_and_under_1mib(self) -> None:
        sanitizer_path = STUDIO_ROOT.parent / "github-teleion-publisher" / "sanitizer.py"
        if not sanitizer_path.exists():
            self.skipTest("Sibling github-teleion-publisher/sanitizer.py not present in standalone checkout")

        spec = importlib.util.spec_from_file_location("teleion_sanitizer", sanitizer_path)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        sanitizer = importlib.util.module_from_spec(spec)
        sys.modules["teleion_sanitizer"] = sanitizer
        spec.loader.exec_module(sanitizer)

        report = sanitizer.scan_tree(
            STUDIO_ROOT,
            max_file_bytes=2 * 1024 * 1024,
            strict_local_paths=True,
        )
        self.assertTrue(
            report.ok,
            f"Sanitizer blocked files: {[f.to_dict() for f in report.findings]}",
        )
        self.assertEqual(report.files_blocked, 0)
        self.assertLess(
            report.total_bytes_passed,
            1024 * 1024,
            f"Studio total size {report.total_bytes_passed:,} bytes exceeded 1 MiB budget",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
