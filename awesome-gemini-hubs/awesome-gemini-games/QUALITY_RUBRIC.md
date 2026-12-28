# Production Quality & Anti-Cartoon Guardrail Rubric (AI-Coded 3D Games & Interactive Worlds)

Most community awesome lists accept raw unverified links without separating high-craft, reproducible pipelines from broken or low-effort demos. This repository pairs curated discovery with **quantitative craft guardrails** (`AP-R01`–`AP-R16`) so builders can ship cinema-grade videos and non-blocky 3D games consistently.

## 1. Anti-Cartoon & Anti-Blocky 3D Geometry Standards (`AP-R01`–`AP-R13`)
- **Ban the High-Triangle Primitive Trap (`AP-R13`):** Do not stack raw `BoxGeometry` / `CylinderGeometry` primitives with flat painted stickers. Ground hero vehicles, props, terrain, and foliage on **real CAD (`.glb`), real CC0 photogrammetry (`.gltf`), high-density height-displaced terrain (`>= 256×256` to `512×512`), or smooth beveled assemblies**.
- **Multi-Scale PBR & Weathering (`AP-R03`, `AP-R10`, `AP-R15`):** Couple at least 3 spatial frequencies — macro world-space grime/puddle masks + meso 1K–2K scanned PBR (`Albedo`, `Normal`, `Roughness`, `Metalness`, `AO`, `Displacement`) + micro `12×–24×` tiled detail normals with GPU `dFdx/dFdy` LEADR roughness broadening.
- **Photoreal Lighting, Contact AO & Optics (`AP-R14`):**
  - Real 32-bit `.hdr` / `.exr` PMREM IBL (never flat gradient skies alone).
  - Grounded contact occlusion (`GTAOPass` or baked contact AO + `PCFSoftShadowMap` + planar `Reflector` wet mirrors where wet).
  - Restrained bloom (`strength <= 0.35`, `threshold >= 0.88`), `35mm–85mm` telephoto lenses for cinema shots, and filmic print tone mapping (`ACESFilmic` + Kodak 2383 / ARRI LogC3).

## 2. Quantitative Vision & Anti-Cartoon Guarding Loop (`AP-R14`–`AP-R16`)
Every flagship visual pipeline should pass through an automated **6-node Directed Guarding Loop**:
1. **Silhouette Complexity (`N1`):** Gradient orientation entropy `>= 2.6 bits`, non-cardinal contour richness (catches boxy primitive silhouettes).
2. **Multi-Scale Texture Spectrum (`N2`):** Shannon render entropy `>= 6.2 bits/byte`, radial 2D FFT `1/f^β` slope `β ∈ [1.65, 2.55]`, active Macro/Meso/Micro Laplacian detail bands.
3. **Anti-Blocky Flat-Region Detector (`N3`):** Local-variance flat-shaded region ratio **`<= 18%`** (`<= 24%` in dark noir scenes).
4. **Anti-Cartoon Chromaticity Ceiling (`N4`):** **OKLab chroma `P90 <= 0.15`** (catches neon plastic CGI unless explicitly stylized).
5. **Contact Occlusion & Grounding (`N5`):** Lower-half dark contact anchor (`P10 <= 38`) + Sobel edge density `>= 0.14`.
6. **Guard Decision & Atomic Rollback (`N6`):** Composite score **`>= 82/100`** with `0` critical flags to ship; otherwise route back to prescriptive mutation nodes and automatically roll back any pass that regresses.

## 3. Cinema Audio, Frame-0 Hooks & Delivery Hygiene
- **Zero Robotic TTS:** Never ship `say`, `espeak`, `pyttsx3`, or `speechSynthesis` narration in production videos. Use procedural WebAudio/DSP foley & scores, verified public-domain archival recordings, or real human narration.
- **Frame-0 Visual Hook:** Bright, active opening (`YAVG >= 22`, fade `<= 0.35s`) with an acoustic transient inside `0.0–0.35s`.
- **Broadcast Mastering:** Target **`-14 LUFS`** (short/web) or **`-16 LUFS`** (documentary), true peak `<= -1.0 dBTP`, mono-safe sub-bass (`< 120 Hz`, correlation `>= 0.85`), H.264 `yuv420p`, `SAR 1:1`, `-movflags +faststart`.
- **Reproducible Verification:** Every entry in this repository is checked by `scripts/verify_catalog.py` for valid schema, zero duplicates, and live `HTTP 200` availability.
