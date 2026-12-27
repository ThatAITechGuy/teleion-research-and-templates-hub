---
name: quadtree-hyperrealism
description: >-
  Operate, benchmark, extend, and verify the Teleion Adaptive Quadtree, 3D Octree,
  Three.js HDR LEADR, Full-3D Animated Cinema, Real-CAD 2.5D Photometric Matched
  Aerospace Fleet, Beyond-Forza PBR-Adjacent Shader Lab, Forza 10-20MB Open Asset
  Lake, Massive 260-Photo/65.7m Video Motion Harness, and 42-Paper Research Brain
  across 13 offline WebGL2 studios/games, 11 HD MP4s, 6 one-command capstones, and
  4 ComfyUI workflows.
---

# Teleion Adaptive Quadtree, 3D Octree, Real-CAD Aerospace & Beyond-Forza PBR Lab Skill

Use this skill whenever operating, tuning, benchmarking, rendering, or extending the
Adaptive Quadtree & 3D Hyperrealism Lab at `$HOME/projects/teleion-quadtree-hyperrealism`
(or override via `QUADTREE_LAB_DIR`).

## Core Capabilities

1. **13 Offline Interactive Studios & Playable 3D Games (Zero CDN, ACES Filmic PBR + GPU LEADR):**
   - `index.html`: Master showcase hub with embedded 720p24 HD 3D cinema & flight videos (11 MP4s), interactive benchmark tables, and all 6 Capstones.
   - `Quadtree-Hyperrealism-Studio.html`: 512×512 analytical ACES PBR studio plate across all 8 paradigms, cursor foveation lens, strict 2:1 balance validator, and JSON recipe export.
   - `Quadtree-3D-WebGL2-Lab.html`: Three.js WebGL2 PBR + GPU LEADR + UV Virtual Clipmap + `1,930` 2DGS surfels + GLSL curvature heatmap.
   - `Bidirectional-Ensemble-Lab.html`: Multigrid V-Cycle (`-94.65%` energy error), FB-Consistent Optical Flow + STBN, 4-Expert Guarded PBR Ensemble, and `12×` Toksvig/LEADR firefly stress test.
   - `Octree-Contour-Agentic-Studio.html`: 3D Sparse SDF & Hermite Contour-Vector QEF Octree (`95.50%` compression), 5-Specialist Micro-Models + FiLM/LoRA HyperNet, and 4-Agent Critic-Refiner.
   - `Cinema-Finishing-And-Frontier-Lab.html`: 8-Stage Post-Tree Cinema Finishing (Optics-Gated RCAS, Wiener Deconv, Halation, Chroma Lock) + 7 SIGGRAPH Frontier engines + `49.59 dB` waterfall.
   - `Embedding-Region-Transform-Studio.html`: Click-to-probe 8D embeddings, OKLab recolor (`0.000` skin leak), PBR fabric/VTON swaps, 360° IC-Light compass, and anti-plastic face quadtree.
   - `ThreeJS-Hyperrealism-Master-Renderer.html` + `threejs_hyperrealism/TeleionHyperrealPipeline.js`: Drop-in FP16 Linear HDR + Depth/Normal G-Buffer + GPU `dFdx/dFdy` LEADR + 8-stage GLSL ES 3.00 finishing pipeline with live Split-Compare vs Stock Three.js.
   - `Beyond-Forza-PBR-Macro-Lab.html` + `threejs_hyperrealism/TeleionBeyondForzaMaterials.js`: 8-layer PBR-adjacent shader engine (`242K` tris, `1,619` rivets, 16-step Steep POM + self-shadow, Kulla-Conty, Airy thin-film iridescence, micro-flake glints, anisotropy, 3-scale RNM+LEADR, Lagarde specular cavity AO, fluid wetness).
   - `Vision-Fidelity-Octant-Inspector.html`: Live 1×–16× zoom-to-octant inverse-procedural texture & wear refiner (`-92.5%` / `-99.0%` GPU DISTS, `0.04°` orientation error).
   - `cinema_3d/ThreeJS-Full-3D-Animated-Cinema-Studio.html` + `cinema_3d/render_3d_cinema_videos.py`: 4 articulated full-3D animated scenes rendered to 720p24 HD MP4s (Kinetic Gyroscope, Articulated Humanoid, Hypercar Wind Tunnel, Orbital Habitat).
   - `aerospace_3d/Teleion-RealCAD-25D-Matched-Showroom.html` + `aerospace_3d/real_cad_and_25d_relief_pipeline.py`: Real human-sculpted FlightGear CAD `.glb` jets (`SR-71A, F-22A, F-35B, B-2A, F-14B/D`) paired with dual orthographic Top+Side 2.5D photometric relief atlases and real CC0 Poly Haven `.hdr` skies (`80.39/100` vs 20 live NASA/USAF photos, `+12.40 pts` jump; B-2 `90.81/100`).
   - `aerospace_3d/Teleion-UltraPoly-Aerospace-Showroom.html` + `aerospace_3d/{aerospace_detail_escalator,aerospace_pbr_2k_textures,photoreal_flight_environments}.js`: Pass 1→5 ultra-poly escalator (`193K–352K` tris/jet, `3K–6K` rivets) + 333 m Nimitz carrier, 73K-tri Gerstner ocean, 100K-tri triplanar canyon, and Skunk Works hangar.
   - `aerospace_3d/Teleion-Mach3-Flight-Game.html` + `aerospace_3d/aircraft_fleet_builder.js` + `aerospace_3d/render_flight_videos.py`: Playable Three.js WebGL2 Mach-3 flight simulator game with 1:1 USAF/NASA metric fleet (`0.062%` mean dimensional error).
2. **Closed-Loop Machine-Vision, Massive Photo/Video Motion Harness & 42-Paper Research Brain (`vision_fidelity/`, `asset_lake/`, `research_brain/`):**
   - `vision_fidelity/real_photo_reference_harness.py` & `vision_fidelity/massive_photo_video_motion_harness.py`: `20`-photo live NASA/Wikimedia setpoint critic + `260`-image / `38`-video (`65.67 min`) 6-DOF motion-learning & sampling-bias correction corpus (`-100%` KL bias, `-66.33%` motion Wasserstein error).
   - `vision_fidelity/real_reference_fidelity_gate.py`: Hard exit-2 `AP-R01`–`AP-R07` anti-toy 3D gate + temporal video checker + atomic-rollback learning ledger.
   - `asset_lake/forza_10mb_asset_lake.py`: Forza 10–20MB open asset-lake harvester (`3,057` live CC0/PD assets + real Poly Haven `.hdr` skies).
   - `research_brain/literature_and_prompt_learning_engine.py`: `42`-paper arXiv/SIGGRAPH/NeurIPS/CVPR knowledge graph + 7 live quantitative experiments (AgX, Kulla-Conty, NTC `8.65× @ 44.73 dB`, Lagarde SpecAO, KV-Cache `51.65×`, Adaptive MoE/PACER, Fluid-on-Material physics).
3. **6 One-Command Reproducible Capstones (`capstones/`):**
   - CLI scripts (`capstone_01..06_*.py`), self-bootstrapping Jupyter/Colab `.ipynb` notebooks, step-by-step `PROCEDURE_01..06_*.md` guides, and `./capstones/recreate_all_capstones.sh`.
4. **4 Deterministic ComfyUI Workflows & 49-Model License-Audited Catalog (`comfyui/`, `docs/`).**

## Portable Commands

```bash
# Serve all 13 offline 2D/3D WebGL2 studios & playable flight game locally
bash "$HOME/projects/teleion-quadtree-hyperrealism/skills/quadtree-hyperrealism/scripts/run.sh" serve 8765

# Recreate all 6 Capstones (zero pip install; pure Python 3.10+ stdlib)
bash "$HOME/projects/teleion-quadtree-hyperrealism/capstones/recreate_all_capstones.sh"

# Run the complete unit + WebGL2 verification suite
bash "$HOME/projects/teleion-quadtree-hyperrealism/skills/quadtree-hyperrealism/scripts/run.sh" test
```

## Non-Negotiable Craft Guardrails

- **NO_LOWPOLY_OR_OLD_FRACTAL:** Keep all 3D curved primitives `>= 32` segments (`48–64` on hero meshes), never set `flatShading: true` or `wireframe: true`, always apply `THREE.ACESFilmicToneMapping` + GPU LEADR roughness broadening, and ban old-school Mandelbrot/Perlin-rainbow fractals.
- **100% Offline & Zero Secrets:** Use only local `./vendor/three.module.js` and `./vendor/OrbitControls.js` (zero CDN URLs, zero hardcoded home paths). Never name a subfolder `renders/` (use `media/videos/`).
- **Cinema Video Gate:** Every MP4 must pass `antipattern_gate.py --scan-video` with `0` blocks and `0` warnings (`>= 1280×720`, `24 fps` CFR via `-fps_mode cfr`, `yuv420p`, `color_range tv`, `+faststart`, `SAR 1:1`, zero robotic TTS).
