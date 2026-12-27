---
name: real-reference-3d-fidelity-loop
description: >-
  Enforce continuous real-photo and real-video reference scanning, iterative
  Pass 1-to-5 polygon/sub-assembly/2K-PBR escalation, 3-macro close-up
  verification, temporal motion scoring, persistent learning ledgers, and hard
  pre-delivery anti-toy 3D gating (`AP-R01` through `AP-R07`). Activate before
  building, upgrading, or rendering any 3D model, aircraft, vehicle, Three.js
  game, environment, or 3D cinema video.
---

# Real-Reference Photo & Video 3D Fidelity Loop Skill

Prevent under-detailed, toy-like, low-polygon, flat-environment 3D renders from ever shipping again by running a **closed-loop Real-Photo & Real-Video Setpoint Harness** on every 3D project.

## Core Tools (`$HOME/projects/teleion-quadtree-hyperrealism/`)

- **Live Public-Domain Real-Photo Scanner & Setpoint Critic:** `vision_fidelity/real_photo_reference_harness.py`
  - Scans real NASA (`images-api.nasa.gov`) & Wikimedia Commons USAF/USN photographs (strict anti-CGI filter, zero API keys, local cache outside Git).
  - Extracts real-world reference setpoints: Sobel edge/facet density, 8-bin orientation histogram, Harris corner junctions, `1/f^β` spectral richness, structure-tensor anisotropy, OKLab chroma bounds, and specular `P99/P50` + kurtosis.
  - Compares rendered 3D PNGs against real photo setpoints and emits concrete auto-mutation prescriptions (`subdivision_pass_delta`, `panel_normal_depth_delta`, `camo_contrast_scale`, `rivet_density_delta`, etc.).
- **Hard Pre-Delivery Anti-Toy 3D & Real-Video Gate + Learning Ledger:** `vision_fidelity/real_reference_fidelity_gate.py`
  - Blocks delivery (`exit 2`) on any violation of `AP-R01`–`AP-R07`:
    - `AP-R01`: `< 75,000` hero tris OR `< 35` structural sub-assemblies OR `< 1,500` instanced rivets/fasteners
    - `AP-R02`: Opaque solid cockpit blobs or simplified nozzles without `>= 16` iris petals + internal blades
    - `AP-R03`: `< 2048×2048` hero PBR, `< 4` PBR channels, or missing tiled micro-detail normal + GPU LEADR
    - `AP-R04`: Flat-box landmarks (`< 10,000` tris) or low-poly `< 50,000` tri water/terrain
    - `AP-R05`: Real-Photo Fidelity Score `< 75/100` or cartoon chroma overshoot
    - `AP-R06`: Real-Video temporal motion jerk, specular flicker shimmer, or frozen frames (also compares against NASA `media_type=video` reference envelopes)
    - `AP-R07`: Missing 3 mandatory macro inspection renders (`Cockpit`, `Nozzle/Joint`, `Skin/Rivet`) or unlogged regression
  - Appends every pass to `~/.cache/teleion-photo-setpoints/learning_ledger.jsonl` and enforces atomic rollback whenever a mutation degrades the composite score.
- **5-Pass Iterative High-Poly Escalator & Real-World Environments (`aerospace_3d/`):**
  - `aerospace_detail_escalator.js` (`Pass 1 → Pass 5`, smooth curvature subdivision + sculpted cockpit interior + multi-petal iris nozzles + `3K–6K` 3D instanced rivets)
  - `aerospace_pbr_2k_textures.js` (`2048×2048` 5-channel PBR + `16×` micro-normal stacking + GPU LEADR)
  - `photoreal_flight_environments.js` (333 m Nimitz carrier, 73K-tri GLSL Gerstner ocean, 100K-tri triplanar canyon, Rayleigh/Mie Earth limb, Skunk Works hangar)

## Mandatory Continuous Iteration Protocol

1. **Refresh Real Photo & Video Setpoints First:**
   ```bash
   python3 "$HOME/projects/teleion-quadtree-hyperrealism/vision_fidelity/real_photo_reference_harness.py" \
     --scan-live --aircraft sr71,f22,f35,b2,f14 \
     --out "$HOME/projects/teleion-quadtree-hyperrealism/benchmarks/real_photo_aerospace_setpoints.json"
   ```
2. **Escalate 3D Asset Iteratively (`Pass 1 → Pass 5`) Until Every Real-Photo Axis Passes:**
   - Apply emitted `prescriptions[]` from the critic, re-render `Hero 3/4`, `Environment Wide`, AND **3 mandatory close-up macro crops** (`Cockpit/Interior`, `Exhaust/Joint`, `Skin/Panel/Rivet Grazing Light`).
   - Visually inspect all 3 macro crops directly with `read_file`.
3. **Run Hard Gate + Learning Ledger + Cinema QA Before Shipping:**
   ```bash
   python3 "$HOME/projects/teleion-quadtree-hyperrealism/vision_fidelity/real_reference_fidelity_gate.py" \
     --audit-json <audit.json> \
     --setpoints-json "$HOME/projects/teleion-quadtree-hyperrealism/benchmarks/real_photo_aerospace_setpoints.json" \
     --render-dir "$HOME/projects/teleion-quadtree-hyperrealism/media/images" \
     --video-dir "$HOME/projects/teleion-quadtree-hyperrealism/media/videos" \
     --record-ledger
   ```
4. **Schedule Continuous Background Reference Scans (Optional macOS `launchd` / Cron):**
   - Run `real_photo_reference_harness.py --scan-live` weekly to ingest new public-domain NASA/Wikimedia/DVIDS photography and verify existing renders still clear evolving real-photo tolerance bands.
