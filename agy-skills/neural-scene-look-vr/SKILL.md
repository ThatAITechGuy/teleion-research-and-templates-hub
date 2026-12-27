---
name: neural-scene-look-vr
description: >-
  Operate and extend `/Users/taylor/Neural-Scene-Lab/` across the Prism calibrated
  human-dance reconstruction, 10-Look / 12-Variation Factory with UV-stable polygon
  brushing, Depth-Image-Based Rendering (DIBR) VR Stereo 3D pipeline, and Colab T4
  GPU motion-weight training. Use when editing `observatory/{human,look,vr,gpu}`,
  rendering look/stereo comparisons, or maintaining the Layer-Between-Layer spec.
---

# Neural Scene Lab: Prism, 10-Look Factory, VR Stereo & Colab GPU Skill

Work cleanly inside `/Users/taylor/Neural-Scene-Lab/` while preserving calibrated camera-lock invariants, existing 5,047 lossless segmentation masks, and strict non-private upload boundaries.

## Core Architecture & Verified Workspace Layout

- **Architecture Spec:** `/Users/taylor/Neural-Scene-Lab/docs/RADICAL_LAYERED_ARCHITECTURE.md` & `docs/CURATED_UPLOAD_MANIFEST.json`
  - Calibrated resting camera lock (`yaw = 0°, pitch = 0°`) for objective `SSIM` / `PSNR` / `MAE` / `Sobel Edge` measurement.
  - Balanced-fan quadtree (`256×256` base, adaptive `L3–L7`, zero T-junction cracks).
  - **UV/Quadtree-Stable Polygon Brush:** Store all painted polygon overrides in normalized UV triangles `[[u0,v0],[u1,v1],[u2,v2]] ∈ [0,1]²` so quadtree subdivision never invalidates edits.
- **Prism Human Reconstruction (`observatory/human/`):**
  - Ready outputs: `output/Prism.mp4` (`SSIM 0.9775`, `PSNR 34.71 dB`, 5,047 frames, `640×1080` 30fps), `output/Prism-Compare-and-Contrast.mp4`, `output/Prism_vs_Reference_SideBySide.mp4`, `output/Open.html`, `proof/native.json`.
  - **Monetization/Upload Guardrail:** `Prism.mp4` has no audio track; when exporting for public YouTube, pair split-screen comparison renders ONLY with original royalty-free audio (never third-party dance audio).
- **10-Look & 12-Variation Factory (`observatory/look/`):**
  - **CRITICAL — DO NOT RERUN `src/masks.py`** unless raw source video changes! All **5,047 lossless 6-class segmentation PNGs** (`hair`, `body`, `face`, `clothing`, `other`, `background`) are already cached in `observatory/look/data/labels/0000.png..5046.png` (`proof/labels.json`, 28-min MediaPipe pass).
  - Builders & players: `src/build_look.py`, `src/render_look.py`, `src/render_showcase.py`, `variations_engine.py`, `build_variations_studio.py`, `output/Open.html`, `output/Comparison-Grid.html`, `Variations_Studio.html`, `output/Look-Compare.mp4`, `output/Look_Variations_12x_Showcase.mp4`.
- **VR Stereo 3D DIBR Pipeline (`observatory/vr/`):**
  - Scripts & viewers: `build_stereo.py`, `src/build_vr.py`, `Open.html` (WebXR stereo viewer), `Prism-Stereo-SBS.mp4`, `proof/stereo_proof.json`, `proof/stereo_qa_sbs.jpg`, `proof/stereo_qa_anaglyph.jpg`.
  - **YouTube 3D Metadata Rule:** Horizontal 16:9 YouTube 3D requires top-bottom layout (`frame-packing=4`); vertical Shorts 3D requires side-by-side left-right (`frame-packing=3`) with `st3d` / SEI metadata and doubled resolution.
- **Colab GPU Motion Lab (`observatory/gpu/`):**
  - Notebook & verification: `build/Prism-Motion-v1.ipynb`, `src/notebook.py`, `src/torchfit.py`, `src/verify_colab_artifact.py`, `COLAB_STATUS_AND_CLI_RUNBOOK.md`, `proof/Prism-Motion-v1.{npz,json}`, `proof/colab_verification.json`.
  - Never upload private face/person frames to untrusted remote buckets; only upload compact numerical features/weights.

## Standard Commands

```bash
# Use the observatory virtual environment
PY=/Users/taylor/Neural-Scene-Lab/observatory/.venv/bin/python3

# 1. Verify cached 5,047 masks exist before any Look/VR rebuild
ls /Users/taylor/Neural-Scene-Lab/observatory/look/data/labels | wc -l

# 2. Rebuild Look Studio / 12-Variation Showcase (fast; reuses cached masks)
$PY /Users/taylor/Neural-Scene-Lab/observatory/look/src/build_look.py
$PY /Users/taylor/Neural-Scene-Lab/observatory/look/build_variations_studio.py

# 3. Rebuild DIBR VR Stereo SBS output & WebXR viewer
$PY /Users/taylor/Neural-Scene-Lab/observatory/vr/build_stereo.py
$PY /Users/taylor/Neural-Scene-Lab/observatory/vr/src/build_vr.py

# 4. Verify Colab GPU weight artifacts against blind holdout frames
$PY /Users/taylor/Neural-Scene-Lab/observatory/gpu/src/verify_colab_artifact.py
```
