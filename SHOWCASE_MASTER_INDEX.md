# Teleion Creative, Neural Scene, Story & Research Showcase (`ThatAITechGuy`)

A unified public index of open-source rendering engines, radically flexible multi-layer variation factories, procedural audio/video/world studios, content-to-story harnesses, research desk tooling, and portable AI agent skills.

> **Security & Verification:** Every repository below is published through an automated secret/PII/size sanitizer gate (`sanitizer.py`, 21/21 regression tests, zero private data or credentials, strict `< 2 MiB` file discipline).

---

## Live Public Repositories (`github.com/ThatAITechGuy`)

| # | Repository | Core Capabilities & Verified Highlights |
|---:|---|---|
| 1 | **[teleion-neural-scene-lab](https://github.com/ThatAITechGuy/teleion-neural-scene-lab)** | WebGL2/Three.js Neural Scene Lab: Fieldglass shaders, calibrated Prism reconstruction (`PSNR 34.71 dB`, `SSIM 0.9775`), **16-primitive Insert-Between-Layer DAG (`layer_composer.py`, `10/10` tests)**, **36 curated + evolved look recipes (`Variations_36x_Matrix.jpg`)**, live browser **`Composable_Layer_Lab.html`** w/ UV-stable polygon brush, Colab T4 verification (`25.07 dB` beating local CPU `24.93 dB`), and DIBR Stereo 3D/VR180 viewer. |
| 2 | **[teleion-phonk-cinema-studio](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio)** | Procedural Cinema & Audio Studio: **24-preset × 12-FX Insert-Between-Stem Audio DAG (`composable_audio_dag.py`, `8/8` tests, `-14.0 LUFS`)**, live Web Audio **`Composer_Studio.html`**, **12-World × 8-Physics × 10-PostFX Three.js Lab (`world_variations_lab.html` + `world_variations_12x_sheet.jpg`)**, Fernwater v2 (wind-bending ferns, bioluminescence, swimming fish, 24h cycle), crisp embossed JP/US license plates, Narrated NASCAR/Ferrari Race w/ HUD & minimap, and **126-Term Graphics/Shader/Math Compendium**. |
| 3 | **[teleion-public-data-and-story-lab](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab)** | Procedural Generation, Public Records Atlas & Content-to-Story Suite: **Universal `any-to-story` router (`any_to_story.py`)**, **4 specialized harnesses** (`article`, `book-chapter`, `newspaper`, `github-project`), **8 pluggable visual/narrative style packs** (`style_packs.json` + `mix_styles()` + `insert_beat_between()`), **A/B/C Multi-Hook generator**, strict anti-date-conflation `story_schema.json` validator (**21/21 tests, 22/22 strict validations**), interactive `style_matrix_showcase.html`, and Map-to-Ground `geofilms` renderer. |
| 4 | **[teleion-research-and-templates-hub](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub)** | Master Research Desk, **9 Portable Agent Skills (`agy-skills/`)**, **OmniLayer 25-Preset Look Engine (`omnilayer-look-studio/`)**, offline contributor draft reviewer (`review_draft.py`), dual-tier Org Brain blueprint, sanitizer publisher factory, `1,434 → 0` flagship link repair script, and live Teleion Intel **`graph/items.jsonl`** feed. |
| 5 | **[teleion-media-and-comfy-workbench](https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench)** | ComfyUI & A1111 Motion Lab (13 custom nodes, 6 production workflows, 25/25 pytest, deterministic CPU verification), TRELLIS.2 / PBR / 3D-binary **`material-net` offline explorer** (37 HF manifests, 48 GitHub releases, 31 pinned commits), and `M08` comic lab. |
| 6 | **[teleion-grokbot-harness-lab](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab)** | 157 structured experiment cards across 7 collections, neural materials 181-param MLP weight-space edit (`90.8%` combined wet+hot error reduction), and deterministic `evidence-replay` verification harness (`4/4` tests). |
| 7 | **[teleion-mac-ops-and-backup-kit](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit)** | Copy-only checksum-verified macOS offload & backup tooling, regenerable cache reclaimers, personal OAuth `rclone` upgrade helper, local zero-dependency `intel_local.py` MCP server, and parameterized `__HOME__` LaunchAgent templates. |
| 8 | **[teleion-game-rendering-lexicon](https://github.com/ThatAITechGuy/teleion-game-rendering-lexicon)** | 2,918-term 11-domain video game rendering lexicon, 239-cluster semantic synonym engine, 7-axis composable variation matrix, SIREN neural appearance MLP, and interactive WebGL2 Workbench. |
| 9 | **[teleion-burn-tokens-for-good-lab](https://github.com/ThatAITechGuy/teleion-burn-tokens-for-good-lab)** | Deterministic Agent Operations Blueprint, domain packs, execution gates, and reproducible verification suites. |

---

## Included Portable Agent Skills (`agy-skills/`)

All **9 skills** are self-contained `SKILL.md` bundles ready to drop into `~/.gemini/config/skills/` or any compatible agent harness:

1. **`any-to-story`** — Universal auto-routing source-to-story harness across 8 visual/narrative style packs & A/B/C hooks
2. **`article-to-story`** — Web/HTML/Markdown essay → source-verified documentary StoryPackage
3. **`book-chapter-to-story`** — Book chapter → dramatic episode storyboard with computed tension curve & audio map
4. **`newspaper-to-story`** — Archival/modern newspaper → date-locked documentary storyboard with Ken Burns zoom boxes
5. **`github-project-to-story`** — Repository/README → Problem → Architecture → Benchmark → Demo developer explainer
6. **`neural-scene-look-vr`** — Prism reconstruction, 16-primitive Layer-Between-Layer 36x Factory, UV polygon brushing, VR Stereo & Colab GPU
7. **`phonk-multilayer-studio`** — 24-preset Composable Audio DAG, Fernwater v2, Narrated Race HUD/minimap, crisp plates & 126-term Shader Compendium
8. **`github-teleion-publisher`** — Automated secret/PII sanitizer (`sanitizer.py`), portfolio auditor & safe GitHub/Intel feed publisher
9. **`teleion-intel-contributor`** — Privacy-firewalled dual-tier local Org Brain + public typed Graph Weaver (`POST /bits` & `POST /bits/add`)

---

## Architecture Principles Shared Across All Engines

1. **Insert-Between-Layer Composability:** Visual looks (`layer_composer.py`), multi-stem audio (`composable_audio_dag.py`), 3D world/physics scenes (`biome_physics_mutator.py`), and narrative storyboards (`style_engine.py`) all implement first-class `insert_between()`, reorder, mute/solo, seeded genetic `mutate()`, `crossover()`, and clean JSON recipe export/import.
2. **Resolution- & Subdivision-Invariant Edits:** Polygon brush overrides live in normalized UV coordinates `[[u0,v0],[u1,v1],[u2,v2]] ∈ [0,1]²` so adaptive quadtree subdivision never invalidates edits.
3. **Objective Measurement & Anti-Conflation QA:** Every pipeline pairs generative flexibility with deterministic verification (`SSIM`/`PSNR`/`MAE`, EBU R128 `-14.0 LUFS`, Playwright zero-error browser checks, strict anti-date-conflation schema checks, and 21-test secret sanitization).
