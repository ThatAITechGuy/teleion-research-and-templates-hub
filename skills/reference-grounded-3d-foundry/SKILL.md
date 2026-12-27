---
name: reference-grounded-3d-foundry
description: >-
  Build, ensemble, iteratively refine, rig, and visually verify hyperrealistic full-3D
  Three.js worlds, vehicles, macro optical PBR scenes, and anatomical quadrupeds using
  TRELLIS.2 / Hunyuan3D-2.1, 2,500-step Q-Octree + vector-memory error correction,
  real CC0 Poly Haven PBR textures & HDRIs, zoological/engineering reference facts,
  and Headless Chrome Metal visual QA.
---

# Reference-Grounded 3D Foundry & Hyperreal Three.js Skill

Use this workflow whenever upgrading procedural 3D scenes toward photographic realism, converting 2D Capstones into rigged/animated full-3D Three.js models, or iteratively refining quadrupeds & hard-surface vehicles against real-world measurements.

## Core Workspaces & Assets

- **3D Foundry & Ensemble CLI:** `$HOME/projects/teleion-3d-foundry/ensemble_3d_foundry.py`
  - Orchestrates `microsoft/TRELLIS.2`, `tencent/Hunyuan3D-2.1`, `tencent/Hunyuan3D-2mv`, `VAST-AI/TripoSG` (via `HF_TOKEN` or Colab T4/A100), fetches CC0 Poly Haven glTF 2.0 3D models (`--fetch-polyhaven`), and audits `.glb`/`.gltf` topology & rigging readiness (`--inspect`).
- **2,500-Step Q-Octree + Vector Residual Memory Refiner:** `$HOME/projects/teleion-3d-foundry/qoctree_refiner/`
  - `engine/qoctree_refiner.py` — 3D Sparse Octree + 2D UV Adaptive Quadtree + 24-D Qdrant-style cosine residual memory (`+3.14 dB` mean PSNR, `37%` fewer steps, `0` PSNR dips).
  - `gpu/TRELLIS2_Hunyuan3D_QOctree_3000Step_Refiner.ipynb` — Colab T4/L4/A100 3,000-step `nvdiffrast` + `qdrant-client` notebook.
- **3-World Hyperreal Three.js Studio:** `$HOME/projects/teleion-3d-foundry/threejs-hyperreal-world/Open.html`
  - 100% offline Three.js r185 + `RGBELoader` + `PMREMGenerator` + `26` CC0 1K Poly Haven PBR maps + `3` 1K `.hdr` HDRIs + `2` scanned CC0 glTF models (`World 1` Macro Optical Ice/Titanium/Basalt PBR, `World 2` Fernwater Flowing-River Tank Crossing, `World 3` Forza Wet-Asphalt GT3 Pass).
- **Anatomical Quadruped & Motion-Learning Fork:** `$HOME/projects/fieldwork-quadrupeds-fork/` (`ThatAITechGuy/fieldwork-quadrupeds`)
  - 98,880-tri 7-animal anatomical rig + `config/zoological_reference_facts.json` + Marschner keratin fur / corneal `IOR 1.376` / wet rhinarium upgrades + physics-informed motion learning (`tools/motion_learning_v2.py`) + closed-loop reference refiner (`tools/reference_hyperreal_loop.py`).

## Non-Negotiable Visual & Engineering Rules

1. **Always Separate 2D Reference Targets from Live 3D Meshes:** Never confuse 2D photographic Capstones with real 3D WebGL2 models; use 2D Capstones + multi-view sheets as quantitative photometric/spectral/color targets for 3D generation and iterative Q-Octree refinement.
2. **Real Scanned PBR + Real HDRI PMREM IBL Required:** Never rely on flat canvas textures or ambient light alone. Pair `ACESFilmicToneMapping` + `PCFSoftShadowMap` with real CC0 1K/2K scanned PBR (`diff` + `nor_gl` + `rough` + `disp`) and `.hdr` `PMREMGenerator` environment maps (keeping individual GitHub files `<= 1.95 MiB`).
3. **Ground Every Animal & Vehicle in Published Measurements & Material Constants:** Encode exact species morphometrics (`Vulpes vulpes` skull/limb/hock/tail ratios, Froude `Fr` gait transitions), optical constants (keratin `IOR 1.55`, cornea `IOR 1.376`, water/ice `IOR 1.31–1.333`, rhinarium `roughness 0.14`), and vehicle track/suspension kinematics before tuning shaders.
4. **Mandatory Headless Chrome Metal Visual QA + Gates:** Capture 1280×720 PNGs via CDP with `0` console errors, inspect EVERY image visually with `read_file`, score with `photoreal_setpoint_evaluator.py` (target `>= PASS_ULTRAREAL`), and enforce `antipattern_gate.py` (`0 BLOCK / 0 WARN`, zero robotic TTS) and `sanitizer.py --strict-paths` (`0` findings).
