# Teleion Variation Studio

**Universal Layer-Between-Layer (LBL) Composable Graphics, Audio-Reactive Phonk & Story-Harness Variation Engine**

[![Zero Dependencies](https://img.shields.io/badge/Python-3.10%2B%20Stdlib-00d4ff)](#quick-start)
[![Offline Studio](https://img.shields.io/badge/Explorer-Open.html%20Zero--Dep-ff4d94)](#interactive-variation-explorer)
[![Combinatorics](https://img.shields.io/badge/Matrix-24%20Looks%20%C3%97%2012%20Audio%20%C3%97%204%20Harnesses-38e8c6)](#recipe-combinatorics)
[![Privacy Gate](https://img.shields.io/badge/Sanitizer-Strict%20Zero--PII%20Verified-22c55e)](docs/RESULTS_AND_BENCHMARKS.md)

**Teleion Variation Studio** unifies the creative graphics, procedural audio, neural material, VR stereo, and source-verified storytelling pipelines across the Teleion engineering ecosystem into a single, radically flexible, non-destructive **Layer-Between-Layer (LBL)** composition engine.

Insert any semantic shader, physics solver, neural material head, UV-stable polygon brush, or audio-reactive modulation layer *between any two existing layers* — without breaking T-junction-free quadtree topology, calibrated camera lock, or 6-class semantic silhouette masks.

---

## Quick Links

- **Interactive Offline Explorer:** Open [`Open.html`](Open.html) directly in any browser (zero server, zero CDN, zero build step).
- **Verified Measured Benchmarks:** [`docs/RESULTS_AND_BENCHMARKS.md`](docs/RESULTS_AND_BENCHMARKS.md)
- **Harnesses & Reusable Skills Catalog:** [`docs/HARNESSES_AND_SKILLS_CATALOG.md`](docs/HARNESSES_AND_SKILLS_CATALOG.md)
- **Engine API & CLI:** [`engine/variation_engine.py`](engine/variation_engine.py)
- **Preset Libraries:** [`presets/visual_looks_24.json`](presets/visual_looks_24.json) · [`presets/audio_variations_12.json`](presets/audio_variations_12.json)
- **Unit & Hygiene Test Suite:** [`tests/test_variation_engine.py`](tests/test_variation_engine.py)

---

## System Architecture: Composable Layer-Between-Layer Graph

```mermaid
flowchart LR
    subgraph PRESETS["Parametric Preset Matrices"]
        V24["24 Visual Look Presets<br/>(look_prism.js + Shader FX)"]
        A12["12 Phonk Audio Variations<br/>(5-Stem DSP + Visual Hooks)"]
        H4["4 Content-to-Story Harnesses<br/>(Source-Verified StoryPackages)"]
    end

    subgraph LBL["Radically Flexible Layer-Between-Layer Stack"]
        L0["L0 · Background Plate & Occlusion-Fill"]
        L1A["L1a · Soft-Tissue Elasticity<br/>(kinematic / spring / learned_lag)"]
        L1B["L1b · Skin Micro-Detail & SSS<br/>(face + body masks)"]
        L1C["L1c · Hair Physics & Bloom<br/>(hair mask)"]
        L1D["L1d · Wardrobe Holo & Chrome<br/>(clothing + other masks)"]
        INS["L* · Arbitrary Interposed Sublayers<br/>(insert_between after any ID)"]
        L2["L2 · Neural Materials & UV Polygon Brush<br/>(Normalized [0,1]^2 Triangles)"]
        L3["L3 · Ortho-Stereo DIBR & VR180 Dome<br/>(Clamped +-18 deg Yaw / +-12 deg Pitch)"]
    end

    subgraph OUT["Deterministic Outputs"]
        JSON["SHA-256 Fingerprinted JSON Recipe"]
        MUT["Seeded Parametric Mutator"]
        HTML["Offline Interactive Open.html Studio"]
    end

    V24 --> L0
    A12 -->|"5-Stem Audio-Reactive Bindings"| L1C
    A12 -->|"Sidechain & Sub Energy"| L3
    H4 --> L2
    L0 --> L1A --> L1B --> L1C --> L1D --> INS --> L2 --> L3
    L3 --> JSON
    JSON --> MUT --> JSON
    JSON --> HTML
```

---

## Recipe Combinatorics

| Axis | Dimension | Production Alignment |
|---|---|---|
| **Visual Look Presets** | `24` distinct looks | Exact superset of `Neural-Scene-Lab` `observatory/look/src/look_prism.js` uniforms (`hairHue`..`bgDim`) + `shader_fx` |
| **Audio-Visual Variations** | `12` parametric presets | Exact alignment with `Phonk Studio` `phonk_layers/engine.py` 5 stems (`808_sub`, `cowbell_lead`, `drums`, `vocal_chop`, `fx_glue`) |
| **Content-to-Story Harnesses** | `4` deterministic pipelines | `article-to-story`, `book-chapter-to-story`, `github-project-to-story`, `newspaper-to-story` |
| **Semantic Channel Masks** | `6` orthogonal classes | `hair`, `face`, `body`, `clothing`, `other`, `background` (zero-bleed MediaPipe 3×2 atlas) |
| **Elasticity / Physics Models** | `3` physical solvers | `kinematic` (`physMode=0`), `spring` (`physMode=1`), `learned_lag` (`physMode=2`) |
| **Base Cartesian Matrix** | **`1,152` base recipes** | `24 looks × 12 audio × 4 harnesses`, expanded infinitely by arbitrary `insert_between()` LBL stacks, UV polygon overrides, and deterministic seeded `mutate_recipe(recipe, seed, intensity)` |

---

## Quick Start

### Python Composable Graph API

```python
from engine.variation_engine import (
    LayerNode,
    bind_audio_reactive,
    bind_uv_polygon_override,
    compose_recipe,
    export_recipe_json,
    mutate_recipe,
)

# 1. Compose a base recipe across Visual Look x Audio Preset x Story Harness
recipe = compose_recipe(
    visual_id="14_wet_asphalt_motorsport",
    audio_id="tokyo_drift_144",
    story_harness="github-project-to-story",
)

# 2. Insert a custom Layer-Between-Layer sublayer between Hair Optics and Wardrobe Chrome
recipe.insert_between(
    "L1c_hair_optics",
    LayerNode(
        id="L1c5_rain_streak_refraction",
        name="L1c.5 · Rain Streak Micro-Refraction",
        kind="post_fx",
        semantic_masks=("hair", "clothing", "other"),
        elasticity_model="learned_lag",
        opacity=0.82,
        blend_mode="screen",
        params={"wetClearcoat": 0.92, "anisotropicBloom": 0.68},
    ),
)

# 3. Bind Phonk 808 sub-bass energy to the interposed layer & add a UV-stable polygon override
bind_audio_reactive(
    recipe,
    stem="808_sub",
    param="anisotropicBloom",
    gain=0.45,
    layer_id="L1c5_rain_streak_refraction",
    curve="exp",
)
bind_uv_polygon_override(
    recipe,
    uv_tri=[[0.42, 0.24], [0.54, 0.24], [0.48, 0.36]],
    overrides={"rgb": [255, 64, 148], "glow": 0.72, "smooth": 0.15},
    semantic_guard="face",
)

# 4. Deterministically mutate parameters using a reproducible seed
variant = mutate_recipe(recipe, seed=20261227, intensity=0.30)
print(export_recipe_json(variant))
```

### Command-Line Interface

```bash
# List all 24 looks, 12 audio presets, 4 harnesses, and combinatorics
python3 -m engine.variation_engine --list

# Compose + interpose a custom sublayer + deterministically mutate
python3 -m engine.variation_engine \
  --visual 17_vr180_stereo_depth_accent \
  --audio cinematic_orchestral_phonk_120 \
  --harness article-to-story \
  --insert-after L1d_wardrobe_chrome \
  --layer-id L1e_volumetric_caustics \
  --layer-name "L1e · Volumetric Caustics Pass" \
  --layer-kind post_fx \
  --masks hair,clothing,background \
  --mutate-seed 777 \
  --intensity 0.25 \
  --out my_recipe.json

# Run full unit test suite
python3 -m unittest -v tests/test_variation_engine.py
```

---

## Interactive Variation Explorer (`Open.html`)

Open [`Open.html`](Open.html) in any desktop or mobile browser to interactively explore and export recipes completely offline:

- **24-Look Visual Gallery** with category filters, live procedural canvas preview reflecting semantic masks, lighting angle, rim glow, cel-shading, caustics, thermal ironbow, halftone dots, topographic contours, and VR180 stereo depth offset.
- **12-Preset Phonk Audio-Visual Matrix** with 5-stem (`808_sub`, `cowbell_lead`, `drums`, `vocal_chop`, `fx_glue`) energy faders, Web Audio pulse auditioning (synthesized cleanly in-browser when toggled), and live stem-to-parameter modulation meters.
- **Arbitrary Layer-Between-Layer Stack Editor**: click **+ Insert Layer After** on any layer, reorder up/down, toggle any of the 6 semantic channel masks (`hair`, `face`, `body`, `clothing`, `other`, `background`), switch elasticity models (`kinematic`, `spring`, `learned_lag`), and add UV polygon overrides.
- **Deterministic Seed Mutator & Export**: dial mutation seed & intensity, inspect SHA-256 recipe fingerprints, export valid JSON recipes compatible with `engine/variation_engine.py`, and **Copy CLI Command** with one click.

---

## Complete Teleion Public Portfolio (`@ThatAITechGuy`)

This Variation Studio sits at the center of our curated open engineering portfolio across neural rendering, procedural cinema, source-verified storytelling, agentic verification harnesses, and privacy-firewalled intelligence tooling:

| # | Public Repository | Domain & Core Capabilities |
|---:|---|---|
| 1 | **[`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab)** | Calibrated Prism human-dance reconstruction (`0.9775` SSIM / `5,047` frames), 6-class segmentation, 10-Look UV-brush factory, DIBR VR180 stereo, public 3D telemetry (Moore EF5, Puget Sound AIS, Flight 1549), and Colab T4 GPU motion MLP (`Winner #67`). |
| 2 | **[`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio)** | 5-stem 48 kHz NumPy DSP phonk engine + 6-generation spectral mutator (`48.26 -> 53.25`), 60-minute continuous cinema (Fernwater v2, Full Race broadcast HUD/minimap with `0` black seconds), crisp JP/US license plate generator, and the 112-entry Graphics & Shader Math Bible. |
| 3 | **[`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab)** | Deterministic multi-stage procedural visual generators (`Relief -> Glass -> Tide`, 28/28 SHA-256 identical replays), Geofilms 3× 1080p documentaries, 35/35 verified public-data atlas endpoints, and the 4 Content-to-Story harnesses (`article`, `book-chapter`, `github-project`, `newspaper`). |
| 4 | **[`teleion-media-and-comfy-workbench`](https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench)** | Offline ComfyUI & AUTOMATIC1111 motion lab (`13` custom nodes, `6` editor graphs, `6` API graphs, `152` RGB-identical offline previews), repaired production pipelines, and 11 public continuity/motion/pixel discovery labs. |
| 5 | **[`teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab)** | `157` editable experiment cards (`37` measured findings, `68` synthetic cards, `52` proposals), `6` standalone verification harnesses (`36` regression tests), and the public `basalt-response-v1` neural material study (`-90.8%` MAE, zero silhouette bleed). |
| 6 | **[`teleion-mac-ops-and-backup-kit`](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit)** | Privacy-firewalled dual-tier Local Org Brain + `intel.teleionlabs.com` continuous loop, typed Graph Weaver (`POST /bits/add`), continuous Mac Drive backup & disk-rescue utilities, and sanitized LaunchAgent templates. |
| 7 | **[`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub)** | Structured research queue (`89` falsifiable questions), offline contributor draft reviewer, knowledge distillation notes, and the strict pure-stdlib secret/PII/size sanitizer (`21/21` security tests). |
| 8 | **[`teleion-game-rendering-lexicon`](https://github.com/ThatAITechGuy/teleion-game-rendering-lexicon)** | Deduplicated `2,800+` term real-time game rendering & graphics engineering lexicon spanning 10 technical domains with instant CLI search. |
| 9 | **[`teleion-omnilayer-look-studio`](https://github.com/ThatAITechGuy/teleion-omnilayer-look-studio)** | Multi-pass look grading workbench with 15 layered preset definitions and interactive channel inspection. |
| 10 | **[`teleion-burn-tokens-for-good-lab`](https://github.com/ThatAITechGuy/teleion-burn-tokens-for-good-lab)** | Agent operations blueprints, public-good automation patterns, and structured evaluation harnesses for high-leverage compute workflows. |
| 11 | **[`teleion-variation-studio`](https://github.com/ThatAITechGuy/teleion-variation-studio)** | *(This repository)* Universal Layer-Between-Layer engine, 24 visual looks × 12 audio-visual presets × 4 story harnesses, deterministic seeded mutator, offline `Open.html` explorer, and unified benchmark & skill catalog. |

---

## Privacy & Open-Science Guarantee

Every file in this repository is strictly public code, synthetic parametric recipes, verified scientific benchmarks, and documentation. **Zero credentials, zero personal emails, zero private logs, zero local filesystem paths, and zero heavy media binaries** are included — verified automatically by the strict pure-stdlib secret/PII gate (`strict_local_paths=True`).

## License

MIT License.
