#!/usr/bin/env python3
"""
Comprehensive Verification Suite for Pillar 1A:
  - visual_variations.py (24 presets, 11 combinatorial axes, Layer-Between-Layer
    stack, Latin-Hypercube diversity, crossbreeding, targeted mutation, JSON round-trip)
  - world_variations.py (12 biomes & alternate-physics worlds, physics integrator,
    world mutation, crossbreeding, sampling, JSON round-trip)
  - Public-repo security, PII, offline CDN-free & file-size (<1.8 MiB) guardrails
  - JavaScript module syntax validation across HTML & JS deliverables
  - Real Headless Chromium WebGL2 end-to-end verification (when Playwright available)
    for Look-Variations-Playground.html, World-Physics-Studio.html, and
    phonk-studio/race-broadcast/Open.html.
"""
from __future__ import annotations

import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import visual_variations as vv
import world_variations as wv

EXPECTED_VISUAL_NAMES = [
    "Cyber Neon",
    "Bioluminescent Deep",
    "Porcelain Subsurface",
    "Velvet Crimson",
    "Iridescent Chrome",
    "Thermal Forensic",
    "Cel-Shaded Anime Ink",
    "Risograph Halftone",
    "Cyanotype Blueprint",
    "Brutalist Concrete",
    "Liquid Mercury",
    "Hologram Scanline",
    "Golden Hour Film",
    "Nocturne Rim",
    "Vaporwave VHS",
    "Clay Sculpture",
    "Wireframe X-Ray",
    "Emerald Silk",
    "Obsidian Gold",
    "Arctic Frosted Glass",
    "Solar Flare",
    "Emerald Rain",
    "Studio Softbox",
    "Analog Kodak 2383",
]

EXPECTED_WORLD_NAMES = [
    "Fernwater Woodland Creek",
    "Bioluminescent Night Creek",
    "Alpine Snow Melt",
    "Volcanic Magma Spring",
    "Tropical Coral Lagoon",
    "Cyberpunk Neon Rain Highway",
    "Zero-G Liquid Crystal",
    "High-Viscosity Ferrofluid",
    "Elastic Rubber-Physics Valley",
    "Super-Rigid Crystalline Canyon",
    "Deep Ocean Hydrothermal Vent",
    "Orbital Exoplanet Ring",
]

MAX_FILE_BYTES = int(1.8 * 1024 * 1024)  # 1.8 MiB strict ceiling


def _find_node_binary() -> str | None:
    hit = shutil.which("node")
    if hit:
        return hit
    candidate = ROOT.parent / "teleion-generation" / "tools" / "node"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    return None


def _find_race_broadcast_dir() -> Path | None:
    env_override = os.environ.get("RACE_BROADCAST_DIR")
    if env_override:
        p = Path(env_override)
        return p if p.is_dir() else None
    sibling = ROOT.parent / "phonk-studio" / "race-broadcast"
    return sibling if (sibling / "Open.html").is_file() else None


def _make_static_server(directory: Path) -> tuple[ThreadingHTTPServer, int]:
    root_dir = directory.resolve()

    class QuietHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            rel = urlparse(self.path).path.lstrip("/") or "index.html"
            target = (root_dir / rel).resolve()
            if not target.is_file() or not target.is_relative_to(root_dir):
                self.send_error(404)
                return
            mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if target.suffix == ".js":
                mime = "application/javascript; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(target.stat().st_size))
            self.end_headers()
            with target.open("rb") as fh:
                while chunk := fh.read(262144):
                    self.wfile.write(chunk)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = srv.server_port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


class TestVisualVariations(unittest.TestCase):
    def test_24_presets_and_bundle_parity(self):
        self.assertEqual(len(vv.VISUAL_PRESETS), 24)
        self.assertEqual([p["name"] for p in vv.VISUAL_PRESETS], EXPECTED_VISUAL_NAMES)
        self.assertEqual(len(set(p["id"] for p in vv.VISUAL_PRESETS)), 24)
        self.assertEqual(len(vv.AXES), 11)

        hex_re = re.compile(r"^#[0-9a-fA-F]{6}$")
        for p in vv.VISUAL_PRESETS:
            self.assertGreaterEqual(len(p["palette"]), 4)
            for col in p["palette"]:
                self.assertRegex(col, hex_re)
            self.assertRegex(p["material"]["base_color"], hex_re)
            self.assertRegex(p["lighting_rig"]["key_color"], hex_re)
            self.assertGreaterEqual(p["material"]["roughness"], 0.0)
            self.assertLessEqual(p["material"]["roughness"], 1.0)
            self.assertGreaterEqual(p["material"]["metalness"], 0.0)
            self.assertLessEqual(p["material"]["metalness"], 1.0)

        bundle_path = ROOT / "recipes" / "visual_24_presets.json"
        self.assertTrue(bundle_path.is_file(), f"Missing {bundle_path}")
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
        self.assertEqual(bundle["preset_count"], 24)
        self.assertEqual(bundle["axis_count"], 11)
        self.assertEqual([p["id"] for p in bundle["presets"]], [p["id"] for p in vv.VISUAL_PRESETS])

    def test_combinatorial_11_axis_mixer(self):
        mix = vv.compose_recipe(
            {
                "hair": "Solar Flare",
                "face": "Porcelain Subsurface",
                "body": "Obsidian Gold",
                "clothing": "Emerald Silk",
                "accessories": "Iridescent Chrome",
                "background": "Cyanotype Blueprint",
                "lighting_rig": "Cyber Neon",
                "lens_optics": "Golden Hour Film",
                "post_grade": "Analog Kodak 2383",
                "edge_filter": "Cel-Shaded Anime Ink",
                "physics_elasticity": "Bioluminescent Deep",
            },
            name="Studio Showcase Mix",
            seed=77,
        )
        resolved = mix.resolve_parameters()
        self.assertEqual(resolved["surfaces"]["hair"]["preset_id"], "solar_flare")
        self.assertEqual(resolved["surfaces"]["face"]["preset_id"], "porcelain_subsurface")
        self.assertEqual(resolved["surfaces"]["clothing"]["preset_id"], "emerald_silk")
        self.assertEqual(resolved["edge_filter"]["mode"], "ink_outline")
        self.assertGreater(resolved["physics_elasticity"]["amplitude"], 0.05)

    def test_layer_between_layer_stack_operations(self):
        stack = vv.default_layer_stack()
        self.assertEqual(len(stack.layers), 6)

        # insert_between valid bracket
        bloom = vv.make_mid_layer("bloom", layer_id="mid_bloom_01", opacity=0.72)
        pos = stack.insert_between(bloom, "layer_clothing", "layer_hair")
        ids = [l.id for l in stack.layers]
        self.assertEqual(ids[pos], "mid_bloom_01")
        self.assertLess(ids.index("layer_clothing"), ids.index("mid_bloom_01"))
        self.assertLess(ids.index("mid_bloom_01"), ids.index("layer_hair"))

        # insert_between invalid / inverted bracket must raise ValueError
        with self.assertRaises(ValueError):
            stack.insert_between(vv.make_mid_layer("depth_fog", layer_id="bad_fog"), "layer_hair", "layer_body")

        # insert_sublayer nested inside clothing
        sub = vv.make_mid_layer("elastic_jiggle", layer_id="sub_cloth_jiggle", opacity=0.6)
        stack.insert_sublayer("layer_clothing", sub)
        flat = stack.flatten_render_order()
        flat_ids = [item["id"] for item in flat]
        self.assertIn("sub_cloth_jiggle", flat_ids)
        self.assertEqual(flat[flat_ids.index("sub_cloth_jiggle")]["parent_id"], "layer_clothing")
        self.assertEqual(flat[flat_ids.index("sub_cloth_jiggle")]["depth"], 1)

        # reorder top-level layer
        stack.reorder("mid_bloom_01", 1)
        self.assertEqual(stack.layers[1].id, "mid_bloom_01")

        # JSON round-trip preserves exact nested topology
        rt = vv.LayerStack.from_dict(json.loads(json.dumps(stack.to_dict())))
        self.assertEqual(rt.flatten_render_order(), stack.flatten_render_order())

        # remove nested sublayer & top-level layer
        removed_sub = stack.remove_layer("sub_cloth_jiggle")
        self.assertEqual(removed_sub.id, "sub_cloth_jiggle")
        removed_top = stack.remove_layer("mid_bloom_01")
        self.assertEqual(removed_top.id, "mid_bloom_01")
        self.assertEqual(len(stack.layers), 6)

    def test_latin_hypercube_determinism_and_diversity(self):
        batch_a = vv.sample_variations(n=16, seed=42)
        batch_b = vv.sample_variations(n=16, seed=42)
        self.assertEqual(len(batch_a), 16)
        self.assertEqual([r.content_hash() for r in batch_a], [r.content_hash() for r in batch_b])

        # Every axis must hit 16 distinct presets out of 24 (zero collisions along any axis!)
        for axis in vv.AXES:
            col = [r.axes[axis] for r in batch_a]
            self.assertEqual(len(set(col)), 16, f"Axis {axis} did not achieve full LHS spread")

        # Full 24-sample Latin Hypercube hits every preset exactly once on every axis
        full_24 = vv.sample_variations(n=24, seed=101)
        for axis in vv.AXES:
            self.assertEqual(len(set(r.axes[axis] for r in full_24)), 24)

        # Pairwise Hamming diversity check (mean distance > 9.0 out of 11 axes)
        dists = [
            vv.recipe_distance(batch_a[i], batch_a[j])
            for i in range(len(batch_a))
            for j in range(i + 1, len(batch_a))
        ]
        self.assertGreater(sum(dists) / len(dists), 9.0)
        self.assertGreaterEqual(min(dists), 7)

    def test_crossbreed_mutate_and_json_roundtrip(self):
        a = vv.recipe_from_preset("Cyber Neon", seed=1)
        b = vv.recipe_from_preset("Obsidian Gold", seed=2)

        c1 = vv.crossbreed(a, b, ratio=0.5, seed=7)
        c2 = vv.crossbreed(a, b, ratio=0.5, seed=7)
        self.assertEqual(c1.content_hash(), c2.content_hash())
        from_a = sum(1 for ax in vv.AXES if c1.axes[ax] == "cyber_neon")
        from_b = sum(1 for ax in vv.AXES if c1.axes[ax] == "obsidian_gold")
        self.assertEqual(from_a + from_b, 11)
        self.assertGreaterEqual(from_a, 4)
        self.assertGreaterEqual(from_b, 4)

        # Mutate strength=0 keeps exact axes; strength=0.3 mutates ~3-4 axes deterministically
        m0 = vv.mutate(a, strength=0.0, seed=9)
        self.assertEqual(vv.recipe_distance(a, m0), 0)
        m1 = vv.mutate(a, strength=0.3, seed=9)
        m2 = vv.mutate(a, strength=0.3, seed=9)
        self.assertEqual(m1.content_hash(), m2.content_hash())
        self.assertGreaterEqual(vv.recipe_distance(a, m1), 2)
        self.assertLessEqual(vv.recipe_distance(a, m1), 5)

        # Lossless JSON round-trip determinism
        rt = vv.LookRecipe.from_json(m1.to_json())
        self.assertEqual(rt.content_hash(), m1.content_hash())


class TestWorldVariations(unittest.TestCase):
    def test_12_worlds_and_bundle_parity(self):
        self.assertEqual(len(wv.WORLD_PRESETS), 12)
        self.assertEqual([w["name"] for w in wv.WORLD_PRESETS], EXPECTED_WORLD_NAMES)
        self.assertEqual(len(set(w["id"] for w in wv.WORLD_PRESETS)), 12)

        for w in wv.WORLD_PRESETS:
            p = w["physics"]
            self.assertGreaterEqual(p["gravity_g"], -2.0)
            self.assertLessEqual(p["gravity_g"], 3.0)
            self.assertGreaterEqual(p["elasticity"], 0.0)
            self.assertLessEqual(p["elasticity"], 1.4)
            self.assertGreaterEqual(p["fluid_viscosity"], 0.01)
            self.assertLessEqual(p["fluid_viscosity"], 10.0)
            self.assertIn(w["render_style"], wv.RENDER_STYLES)

        bundle_path = ROOT / "recipes" / "world_12_biomes.json"
        self.assertTrue(bundle_path.is_file(), f"Missing {bundle_path}")
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
        self.assertEqual(bundle["world_count"], 12)
        self.assertEqual([w["id"] for w in bundle["worlds"]], [w["id"] for w in wv.WORLD_PRESETS])

    def test_world_mutate_crossbreed_sample_and_roundtrip(self):
        w_a = wv.world_recipe_from_preset("Fernwater Woodland Creek")
        w_b = wv.world_recipe_from_preset("Volcanic Magma Spring")

        xb1 = wv.crossbreed_worlds(w_a, w_b, ratio=0.5, seed=19)
        xb2 = wv.crossbreed_worlds(w_a, w_b, ratio=0.5, seed=19)
        self.assertEqual(xb1.content_hash(), xb2.content_hash())
        self.assertGreater(xb1.physics["fluid_viscosity"], w_a.physics["fluid_viscosity"])
        self.assertLess(xb1.physics["fluid_viscosity"], w_b.physics["fluid_viscosity"])

        mut1 = wv.mutate_world(w_a, strength=0.4, seed=11)
        mut2 = wv.mutate_world(w_a, strength=0.4, seed=11)
        self.assertEqual(mut1.content_hash(), mut2.content_hash())

        rt = wv.WorldRecipe.from_json(mut1.to_json())
        self.assertEqual(rt.content_hash(), mut1.content_hash())

        sampled = wv.sample_worlds(n=12, seed=42)
        self.assertEqual(len(sampled), 12)
        self.assertEqual(len(set(w.render_style for w in sampled)), 5)

    def test_alternate_physics_laws_behavior(self):
        # 1) Earth gravity falls downward; negative gravity lifts upward; Zero-G holds altitude
        earth = wv.world_recipe_from_preset("Fernwater Woodland Creek")
        anti_g = wv.world_recipe_from_preset("Fernwater Woodland Creek")
        anti_g.physics["gravity_g"] = -1.5
        zero_g = wv.world_recipe_from_preset("Zero-G Liquid Crystal")
        zero_g.physics["wind_turbulence"] = 0.0

        init = [{"x": 0.0, "y": 5.0, "vx": 0.0, "vy": 0.0, "radius": 0.45}]
        e_step = wv.simulate_physics_step(earth, init, dt=0.05)
        a_step = wv.simulate_physics_step(anti_g, init, dt=0.05)
        z_step = wv.simulate_physics_step(zero_g, init, dt=0.05)
        self.assertLess(e_step[0]["y"], 5.0)
        self.assertGreater(a_step[0]["y"], 5.0)
        self.assertAlmostEqual(z_step[0]["y"], 5.0, places=4)

        # 2) Elastic Rubber Valley rebounds significantly higher than Super-Rigid Canyon
        rubber = wv.world_recipe_from_preset("Elastic Rubber-Physics Valley")
        rigid = wv.world_recipe_from_preset("Super-Rigid Crystalline Canyon")
        impact = [{"x": 0.0, "y": 0.44, "vx": 0.0, "vy": -8.0, "radius": 0.45}]
        r_out = wv.simulate_physics_step(rubber, impact, dt=0.016, floor_y=0.0)
        s_out = wv.simulate_physics_step(rigid, impact, dt=0.016, floor_y=0.0)
        self.assertGreater(r_out[0]["vy"], s_out[0]["vy"] * 5.0)

        # 3) High viscosity (Magma/Ferrofluid) damps submerged speed much faster than low viscosity
        magma = wv.world_recipe_from_preset("Volcanic Magma Spring")
        lagoon = wv.world_recipe_from_preset("Tropical Coral Lagoon")
        magma.environment["fluid_level"] = 6.0
        lagoon.environment["fluid_level"] = 6.0
        submerged = [{"x": 0.0, "y": 2.0, "vx": 10.0, "vy": 0.0, "radius": 0.45}]
        m_out = wv.simulate_physics_step(magma, submerged, dt=0.05)
        l_out = wv.simulate_physics_step(lagoon, submerged, dt=0.05)
        self.assertLess(m_out[0]["vx"], l_out[0]["vx"])


class TestGuardrailsAndSyntax(unittest.TestCase):
    OWNED_FILES = [
        "visual_variations.py",
        "world_variations.py",
        "Look-Variations-Playground.html",
        "World-Physics-Studio.html",
        "recipes/visual_24_presets.json",
        "recipes/world_12_biomes.json",
        "tests/test_visual_and_world.py",
        "vendor/three.core.min.js",
        "vendor/three.module.min.js",
        "vendor/three.module.js",
        "vendor/OrbitControls.js",
    ]

    def test_file_sizes_and_zero_pii_or_cdn_calls(self):
        forbidden_patterns = [
            re.compile(r"/Users/[a-zA-Z0-9._-]+"),
            re.compile(r"drive\.google\.com"),
            re.compile(r"unpkg\.com|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com|fonts\.googleapis\.com"),
            re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,}|sk-[A-Za-z0-9]{20,})\b"),
            re.compile(r"[a-zA-Z0-9._%+-]+@(gmail|yahoo|icloud|outlook|protonmail)\.[a-z]{2,}"),
        ]
        for rel in self.OWNED_FILES:
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Expected owned file missing: {p}")
            size = p.stat().st_size
            self.assertLess(size, MAX_FILE_BYTES, f"{rel} exceeds 1.8 MiB cap: {size} bytes")
            if rel.startswith("vendor/") or rel.endswith("test_visual_and_world.py"):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for pat in forbidden_patterns:
                hit = pat.search(txt)
                self.assertIsNone(hit, f"Guardrail violation in {rel}: matched {pat.pattern!r} -> {hit.group(0) if hit else ''}")

    def test_javascript_syntax_check(self):
        node = _find_node_binary()
        if not node:
            self.skipTest("Node binary not available for JS syntax verification")

        targets: list[tuple[str, Path, bool]] = [
            ("Look-Variations-Playground.html", ROOT / "Look-Variations-Playground.html", True),
            ("World-Physics-Studio.html", ROOT / "World-Physics-Studio.html", True),
        ]
        rb_dir = _find_race_broadcast_dir()
        if rb_dir:
            targets.append(("race-broadcast/Open.html", rb_dir / "Open.html", True))
            targets.append(("race-broadcast/race_engine.js", rb_dir / "race_engine.js", False))

        with tempfile.TemporaryDirectory() as tmp:
            for label, path, is_html in targets:
                if is_html:
                    html = path.read_text(encoding="utf-8")
                    scripts = re.findall(r'<script[^>]*type="module"[^>]*>(.*?)</script>', html, flags=re.S)
                    self.assertTrue(scripts, f"No module script found in {label}")
                    code = "\n".join(scripts)
                    tmp_mjs = Path(tmp) / (path.stem + ".mjs")
                    tmp_mjs.write_text(code, encoding="utf-8")
                    check_target = tmp_mjs
                else:
                    tmp_mjs = Path(tmp) / (path.stem + ".mjs")
                    tmp_mjs.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
                    check_target = tmp_mjs
                proc = subprocess.run([node, "--check", str(check_target)], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, f"JS syntax error in {label}:\n{proc.stderr}")


class TestChromiumWebGL2EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("Playwright not installed in active interpreter; run with Playwright venv for Chromium QA")

    def _launch_browser(self, pw):
        try:
            return pw.chromium.launch(
                channel="chrome",
                args=["--enable-gpu", "--use-gl=angle", "--disable-background-timer-throttling"],
            )
        except Exception:
            return pw.chromium.launch(args=["--disable-background-timer-throttling"])

    def test_look_variations_playground_chromium(self):
        from playwright.sync_api import sync_playwright

        srv, port = _make_static_server(ROOT)
        errors: list[str] = []
        try:
            with sync_playwright() as pw:
                browser = self._launch_browser(pw)
                page = browser.new_page(viewport={"width": 1360, "height": 840})
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)

                page.goto(f"http://127.0.0.1:{port}/Look-Variations-Playground.html", wait_until="domcontentloaded")
                page.wait_for_function("() => window.lookPlayground && window.lookPlayground.ready === true", timeout=25000)

                result = page.evaluate(
                    """() => {
                        const api = window.lookPlayground;
                        const init = api.getState();
                        api.setAxis('hair', 'solar_flare');
                        api.setAxis('clothing', 'emerald_silk');
                        api.setAxis('background', 'cyanotype_blueprint');
                        const afterMix = api.getState();
                        const mid = api.insertMidLayer('cel_outline', 'layer_clothing', 'layer_hair');
                        const afterMid = api.getState();
                        const child = api.crossbreed('cyber_neon', 'obsidian_gold', 0.5, 7);
                        const exported = api.exportRecipe();
                        api.applyPreset('thermal_forensic');
                        api.importRecipe(exported);
                        const restored = api.getState();
                        const count12 = api.mutate12(77);
                        const finalState = api.getState();

                        // Verify WebGL2 canvas has non-uniform rendered pixels
                        const c = document.getElementById('glCanvas');
                        const probe = document.createElement('canvas');
                        probe.width = 64; probe.height = 64;
                        const ctx = probe.getContext('2d');
                        ctx.drawImage(c, 0, 0, 64, 64);
                        const d = ctx.getImageData(0, 0, 64, 64).data;
                        let sum = 0, minV = 255, maxV = 0;
                        for (let i = 0; i < d.length; i += 4) {
                            const v = (d[i] + d[i+1] + d[i+2]) / 3;
                            sum += v; if (v < minV) minV = v; if (v > maxV) maxV = v;
                        }
                        return {
                            presetCount: api.presetCount,
                            axisCount: api.axisCount,
                            mixedHair: afterMix.recipe.axes.hair,
                            mixedCloth: afterMix.recipe.axes.clothing,
                            midId: mid.id,
                            layerCountAfterMid: afterMid.layerIds.length,
                            childId: child.recipe_id,
                            restoredMatch: restored.recipe.recipe_id === exported.recipe_id,
                            count12,
                            thumbsValid: finalState.galleryThumbsValid,
                            pixelSpan: maxV - minV,
                            meanLuma: sum / (64 * 64),
                        };
                    }"""
                )
                browser.close()
        finally:
            srv.shutdown()
            srv.server_close()

        self.assertEqual(errors, [], f"Look-Variations-Playground errors: {errors}")
        self.assertEqual(result["presetCount"], 24)
        self.assertEqual(result["axisCount"], 11)
        self.assertEqual(result["mixedHair"], "solar_flare")
        self.assertEqual(result["mixedCloth"], "emerald_silk")
        self.assertGreaterEqual(result["layerCountAfterMid"], 7)
        self.assertTrue(result["restoredMatch"])
        self.assertEqual(result["count12"], 12)
        self.assertTrue(result["thumbsValid"])
        self.assertGreater(result["pixelSpan"], 20.0)

    def test_world_physics_studio_chromium(self):
        from playwright.sync_api import sync_playwright

        srv, port = _make_static_server(ROOT)
        errors: list[str] = []
        try:
            with sync_playwright() as pw:
                browser = self._launch_browser(pw)
                page = browser.new_page(viewport={"width": 1360, "height": 840})
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)

                page.goto(f"http://127.0.0.1:{port}/World-Physics-Studio.html", wait_until="domcontentloaded")
                page.wait_for_function("() => window.worldStudio && window.worldStudio.ready === true", timeout=25000)

                result = page.evaluate(
                    """() => {
                        const api = window.worldStudio;
                        const biomes = [
                            'fernwater_woodland_creek',
                            'volcanic_magma_spring',
                            'cyberpunk_neon_rain_highway',
                            'zero_g_liquid_crystal',
                            'high_viscosity_ferrofluid',
                            'elastic_rubber_physics_valley',
                            'orbital_exoplanet_ring',
                        ];
                        for (const b of biomes) {
                            api.loadWorld(b);
                            api.stepFrame(0.02);
                        }
                        // Exercise negative gravity vs high gravity & all 5 render art styles
                        api.setParam('gravity_g', -1.5);
                        api.setParam('elasticity', 1.3);
                        api.setParam('fluid_viscosity', 6.5);
                        api.setParam('time_of_day', 19.5);
                        for (const st of ['photoreal_pbr', 'cel_ink', 'thermal', 'wireframe', 'retro_vhs']) {
                            api.setRenderStyle(st);
                        }
                        api.setRenderStyle('photoreal_pbr');
                        const mut = api.mutateWorld(33);
                        const xb = api.crossbreedWorlds('fernwater_woodland_creek', 'volcanic_magma_spring', 0.5, 19);
                        const exp = api.exportRecipe();
                        api.loadWorld('alpine_snow_melt');
                        api.importRecipe(exp);
                        const restored = api.getState();

                        const c = document.getElementById('gl');
                        const probe = document.createElement('canvas');
                        probe.width = 64; probe.height = 64;
                        const ctx = probe.getContext('2d');
                        ctx.drawImage(c, 0, 0, 64, 64);
                        const d = ctx.getImageData(0, 0, 64, 64).data;
                        let minV = 255, maxV = 0;
                        for (let i = 0; i < d.length; i += 4) {
                            const v = (d[i] + d[i+1] + d[i+2]) / 3;
                            if (v < minV) minV = v; if (v > maxV) maxV = v;
                        }
                        return {
                            worldCount: api.worldCount,
                            mutId: mut.recipe_id,
                            xbId: xb.recipe_id,
                            restoredMatch: restored.recipe.recipe_id === exp.recipe_id,
                            bodyCount: restored.bodyCount,
                            pixelSpan: maxV - minV,
                        };
                    }"""
                )
                browser.close()
        finally:
            srv.shutdown()
            srv.server_close()

        self.assertEqual(errors, [], f"World-Physics-Studio errors: {errors}")
        self.assertEqual(result["worldCount"], 12)
        self.assertTrue(result["restoredMatch"])
        self.assertEqual(result["bodyCount"], 32)
        self.assertGreater(result["pixelSpan"], 20.0)

    def test_race_broadcast_weather_and_hud_variations_chromium(self):
        rb_dir = _find_race_broadcast_dir()
        if not rb_dir:
            self.skipTest("Sibling phonk-studio/race-broadcast directory not found")

        from playwright.sync_api import sync_playwright

        srv, port = _make_static_server(rb_dir)
        errors: list[str] = []
        try:
            with sync_playwright() as pw:
                browser = self._launch_browser(pw)
                page = browser.new_page(viewport={"width": 1280, "height": 720})
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)

                page.goto(f"http://127.0.0.1:{port}/Open.html", wait_until="domcontentloaded")
                page.wait_for_function("() => window.raceBroadcast && window.raceBroadcast.ready === true", timeout=25000)

                result = page.evaluate(
                    """() => {
                        const rb = window.raceBroadcast;
                        rb.pauseLoop();
                        const vars = rb.getVariations();

                        // Exercise all 6 Weather & Surface Physics Presets
                        const weatherSpeeds = {};
                        for (const wp of vars.weatherPresets) {
                            rb.setWeather(wp.id);
                            for (let i = 0; i < 12; i++) rb.stepFrame(1 / 24);
                            const st = rb.getState();
                            weatherSpeeds[wp.id] = st.standings[0].mph;
                        }

                        // Exercise all 4 Broadcast HUD Themes across circuits
                        const hudChecks = [];
                        for (const th of vars.hudThemes) {
                            rb.setHudTheme(th.id);
                            rb.stepFrame(1 / 24);
                            hudChecks.push({
                                id: th.id,
                                bodyClass: document.body.className,
                                stateTheme: rb.getState().hudTheme,
                            });
                        }

                        // Verify backwards-compatible circuit + sky calls
                        rb.applySky(2);
                        rb.loadCircuit('spa');
                        rb.setWeather('monsoon_rain');
                        for (let i = 0; i < 8; i++) rb.stepFrame(1 / 24);
                        const finalState = rb.getState();
                        return {
                            weatherCount: vars.weatherPresets.length,
                            hudCount: vars.hudThemes.length,
                            weatherSpeeds,
                            hudChecks,
                            finalCircuit: finalState.circuit,
                            finalWeather: finalState.weather,
                        };
                    }"""
                )
                browser.close()
        finally:
            srv.shutdown()
            srv.server_close()

        self.assertEqual(errors, [], f"race-broadcast/Open.html errors: {errors}")
        self.assertEqual(result["weatherCount"], 6)
        self.assertEqual(result["hudCount"], 4)
        self.assertEqual(result["finalCircuit"], "spa")
        self.assertEqual(result["finalWeather"], "monsoon_rain")
        for hc in result["hudChecks"]:
            self.assertEqual(hc["bodyClass"], f"theme-{hc['id']}")
            self.assertEqual(hc["stateTheme"], hc["id"])
        # High-downforce arcade must be faster than low-grip ice/snow rally
        self.assertGreater(result["weatherSpeeds"]["arcade_downforce"], result["weatherSpeeds"]["ice_snow_rally"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
