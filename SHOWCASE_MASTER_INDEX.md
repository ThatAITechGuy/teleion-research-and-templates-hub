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

## HyperQuad 29-Architecture Quadtree, 3D/4D Octree, Embedding & Three.js HyperReal Capstone

Published inside [`ThatAITechGuy/teleion-neural-scene-lab` (`observatory/hyperquad/`)](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/hyperquad):

- **29 Empirically Benchmarked Architectures (`M0–M20` Quadtrees + `O1–O8` 3D/4D Octrees & Contour AI/ML):**
  - **Wave 1 & 2 Quadtree Champions:** `M20_HyperQuad_Evo_Omega` (`43.19 dB` Hero `640×1080`, `41.68 dB` blind holdout, 96-genome evolutionary Pareto search), `M10_Wavelet_DCT` (`43.04 dB` Hero / `42.48 dB` 4F in `73.6 KB`), `M12_HyperQuad_Apex` (`42.62 dB` 4F / `46.17 dB` Face / `97.1` Score), `M16_Steerable_Gabor` (`42.97 dB` Hero / `97.3` Score, `0` background ringing), `M15_Anisotropic_KDQuad` (`40.96 dB` at `29.6×` compression), `M9_GPU_CBT_LEB` (`9.5 ms` Hero, `0` T-junction cracks), and `M19_Recursive_2x_SuperRes` (strict blind 2× SR: `46.65 dB` Hero / `44.14 dB` 4F, `+1.47 dB` vs Bicubic).
  - **3D/4D Octrees & Contour AI/ML (`O1–O8`):** `O2_SVDAG` (`6.70×` canonical DAG dedup, `71.2%` memory saved), `O4_4D_Spacetime_VDB` (`5.34×` 24-frame node savings), `O6_ML_MLP_Split_Oracle` (`R²=0.756` blind holdout, `+3.93 dB` Hero Face vs SVO), and `O8_Contour_AI_Gaussian_Octree_Apex` (`37.42 dB` Hero / `40.94 dB` Face with genuine `-5° / 0° / +5°` 3D multi-view parallax & `79.5%` empty-space pruning).
- **4-Domain Cross-Benchmark, Rate-Distortion Scaling Laws & 3D Stereo VR:** Hybrid wins 4/4 domains (Human Portrait, NASA Landsat-9 Lake Mead, NASA Orbital Port of Long Beach, USGS Chicago Harbor Lock); `15.41×` fewer leaves vs Uniform at `35.0 dB` (`+3.76 dB/2×`); calibrated `1280×1080` SBS VR & Dubois Anaglyph (`53.72 dB` L–R cycle).
- **Three.js HyperRealism Engine & Reusable Plugin (`observatory/hyperquad/threejs_hyperreal/`):** `hyperquad_three_plugin.js` + 100% offline 3-World `HyperQuad_ThreeJS_HyperReal_Studio.html` (R-Adaptive `4.03×` edge gain, `0` cracks, `1,111` contour surfels, Steerable Gabor + Cook-Torrance/SSS/Kajiya-Kay PBR, skin-locked M18 material swap, live Stereo VR).
- **Universal Dense Patch-Embedding Surface Selector & Colab GPU Labs:** `embedding_mask_adapter.py` (`99.0 dB` face lock across 3 domains), `HyperQuad_Colab_GPU_Lab.ipynb`, `Universal_Embedding_Transform_Colab_Lab.ipynb`, `HyperQuad_Workbench.html`, `HyperQuad_All29_Capstone_Explorer.html`, `reproduce_all.py` (`8/8` test suites PASS, `antipattern_gate.py` `0` BLOCKs / `0` WARNs).
- **Master Research Monograph:** [`HYPERQUAD_29_METHODS_QUADTREE_AND_OCTREE_MONOGRAPH.md`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/blob/main/observatory/hyperquad/HYPERQUAD_29_METHODS_QUADTREE_AND_OCTREE_MONOGRAPH.md)
## Teleion AAA 3D Game Engines, Full-3D Videos/GIFs, 5-Engine Scene IR & Grand TRELLIS Ensemble

Published inside [`ThatAITechGuy/teleion-neural-scene-lab` (`observatory/aaa_studio/`)](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/aaa_studio):

- **12 Playable 100%-Offline Three.js WebGL2 3D Engines + 11 Live-Captured Full-3D MP4s + 11 GitHub-Inline Animated 3D GIFs (`<= 1.85 MB` each):**
  - **Full-3D Hypercar, 3D Adaptive Octree & Lake Mead Studio** (`observatory/hyperquad/threejs_hyperreal/HyperQuad_Full3D_Modeling_Studio.html` • `reproduce_3d_threejs_media.py`)
  - **Tokyo Midnight Wet-Asphalt Phonk Racer** (`353K` hero tris, `331` sub-assemblies, `1,936` rivets, 4-wheel drift physics, concrete tunnel spatial low-pass phonk audio, 4-channel 3D Diffusion buffers)
  - **Storm Carrier v2 Jet Catapult & Flight Sim** (`197K` jet tris, `208` sub-assemblies, `1,992` rivets, `73.7K` Gerstner ocean, Poly Haven CC0 steel/rivet/oxide PBR, 3D Cockpit Pitch-Ladder HUD)
  - **4-Cascade Radiance Cascades GI + Autonomous AI Art Director** (`528K` tris, `262,144` RCGI rays/frame at `82 FPS` M2 Metal, 32-render closed-loop evolution `32.0 → 93.3`)
  - **StageCraft Cliffside Glass Villa ArchViz** (`323K` tris, 24-step raymarched volumetric 3D clouds, refracted Voronoi pool caustics, StageCraft LED frustum parallax)
  - **Living 3D Physics Coastal Lighthouse World** (`800K` tris, `320` autonomous Reynolds Boids, `1,823` Verlet cloth/cable constraints, 6-probe spring-damper buoyancy, 3D HRTF spatial audio)
  - **Orbital Space Station & 6DoF Zero-G Docking Sim** (`568.7K` hero tris, `211` sub-assemblies, `3,328` fasteners, Kapton gold MLI, 16 RCS cold-gas plumes, 7-window cupola, COAS docking HUD, Rayleigh Earth limb & night city lights)
  - **Bioluminescent Deep-Sea Submersible (`Triton-X Abyss`)** (`254.9K` / `513K` inst. hero tris, `130` sub-assemblies, `2,016` bolts, `IOR 1.49` acrylic dome cockpit, 20 sunbeam god-rays, 3D Voronoi caustics, 250 schooling bioluminescent boids, 3D sonar pulse)
  - **True Hybrid 3DGS + Shadow-Casting PBR Inspection Drone Sandbox** (`20,480` EWA Jacobian covariance-projected 3D Gaussians sorted in `0.122 ms` on M2 Metal + `349.8K`-tri Recon-X drone, live `1.0× ↔ 0.32×` ellipsoid reveal & relightable normal-splat curtain)
- **Universal `any-to-3d-world` & 5-Engine `Teleion Scene IR v1.0` Compiler (`scene_ir_and_world_factory/`):** Compiles NASA Lake Mead & USGS Chicago Harbor Lock once → Playable Three.js WebGL2, Godot 4.4 Metal/Vulkan, Blender Cycles 4K, WebXR VR, and `ThreeJS_3D_Buffers_to_Diffusion_Cinema_Colab.ipynb`.
- **Grand Cross-Ecosystem Ensemble (`trellis_foundry_ensemble/`):** Compares & fuses **TRELLIS.2 (SLAT/O-Voxel) + Hunyuan3D-2.1 + TripoSG + Q-Octree 24-D Vector Memory + HyperQuad 29-Method Suite + Real-Photo `AP-R01–R07` Critic**, hitting **`45.146 dB`** (`+1.952 dB` vs Best Single `M20`, `0.98585` SSIM, verified `ATOMIC_ROLLBACK` & 3-Macro crops) + `Teleion_TRELLIS2_Hunyuan3D_HyperQuad_Ensemble_Colab.ipynb`.
- **Interactive Hub & Master Verification:** [`AAA_Master_3D_Arcade_and_Cinema_Hub.html`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/blob/main/observatory/aaa_studio/AAA_Master_3D_Arcade_and_Cinema_Hub.html) • [`README.md` (with 8 Animated 3D GIFs)](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/blob/main/observatory/aaa_studio/README.md) • `python3 observatory/aaa_studio/reproduce_aaa_studio.py --quick-verify`.
