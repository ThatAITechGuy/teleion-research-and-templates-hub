# Verified Results & Benchmarks Across the Teleion Stack

Every metric recorded in this document comes from reproducible local runs, deterministic test harnesses, or SHA-256 verified artifacts across our curated public repositories under [`https://github.com/ThatAITechGuy`](https://github.com/ThatAITechGuy). No private logs, personal data, or unverified claims are included.

---

## Executive Benchmark Summary

| Lane / System | Public Repository | Headline Verified Measurement |
|---|---|---|
| **Neural-Scene-Lab (Prism Human Reconstruction)** | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) | **`0.9775` SSIM** · **`34.71 dB` PSNR** · `3.85` MAE across **`5,047` calibrated frames** + `5,047` 6-class lossless PNG masks |
| **Neural-Scene-Lab (Colab T4 Motion MLP)** | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) | `96` parallel blend MLPs trained in **`3.5 s`** on Tesla T4 · **Winner `#67`** val **`7.86758`** (`4,264 B` SHA-256 verified `.npz`) |
| **Basalt Neural Material Shader (`basalt-response-v1`)** | [`teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab) | **`-90.8%` MAE reduction** (`0.033372 -> 0.003061`) on wet×heat interaction with `436` parameters and **`0` protected pixels bled** |
| **Phonk Studio (5-Stem DSP & Spectral Mutator)** | [`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio) | 5 independent 48 kHz stereo stems · 6-generation mutator (`37` evals): **`48.26 -> 53.25`** (`+4.99` total, spectral `48.32 -> 61.28`) |
| **Phonk Studio (Continuous Cinema & Broadcast)** | [`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio) | **Fernwater v2** procedural nature engine · **Full Race Broadcast** HUD/minimap with **`0` black seconds** · **`112` entries** (`108+` baseline) in VFX Shader Math Bible |
| **Geofilms, Atlas & Content-to-Story Harnesses** | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) | **`3×` 1080p documentaries** · **`35/35` atlas endpoints** verified · **`28/28` bit-identical** generator sweeps · **`4/4` Content-to-Story harnesses** validated |
| **Grokbot Experiment & Harness Lab** | [`teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab) | **`157` editable experiment cards** (`37` measured / `68` synthetic / `52` proposals) · **`6` verification harnesses** (`36` regression tests) |
| **Media & ComfyUI Offline Workbench** | [`teleion-media-and-comfy-workbench`](https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench) | **`13` custom ComfyUI nodes** · `6` editor + `6` API workflows · **`152` RGB-identical** offline previews · `30/30` Khronos-valid GLBs |
| **Dual-Tier Teleion Intel Loop & Graph Weaver** | [`teleion-mac-ops-and-backup-kit`](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit) | Strict Tier 1 local Org Brain isolation · `3`-source deduplicator (`441` prior items) · `14` typed `POST /bits/add` Graph Weaver edges + `10` policy/creator bits |
| **Secret, PII & Hygiene Sanitizer Gate** | [`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub) | Pure-stdlib scanner · **`21/21` unit tests PASS** · strict `0` secret / `0` PII / `0` local-path enforcement across public staging |
| **Teleion Variation Studio (LBL Engine)** | [`teleion-variation-studio`](https://github.com/ThatAITechGuy/teleion-variation-studio) | **`24` visual looks × `12` audio variations × `4` story harnesses = `1,152` base recipes** × arbitrary LBL stacks × deterministic seeded mutations |

---

## 1. Neural-Scene-Lab: Calibrated Reconstruction, Look Factory, VR180 & GPU Lab

**Repository:** [`https://github.com/ThatAITechGuy/teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab)

### 1.1 Prism Calibrated Human-Dance Reconstruction (`observatory/human/`)
- **Dataset & Stream:** `5,047` calibrated `1600×1080` packet frames (albedo + guided depth + alpha + zones + multiscale residual) across `43` JS-wrapped zero-duplication MP4 media bundles.
- **Resting-Camera Fidelity (Yaw `0°`, Pitch `0°`):**
  - **SSIM:** **`0.9775`**
  - **PSNR:** **`34.71 dB`**
  - **MAE:** **`3.85`** (8-bit RGB scale)
  - **Sobel Edge Error:** **`4.54`**
- **Adaptive Topology:** Balanced-fan quadtree (`256×256` base grid, adaptive levels `L3–L7`) guaranteeing **zero T-junctions** across level transitions.
- **Visual Audit Deliverable:** `1920×1080` 3-panel compare-and-contrast render with 4× amplified Inferno error heatmap.

### 1.2 6-Class Segmentation, 10-Look Factory & UV-Stable Polygon Brush (`observatory/look/`)
- **Segmentation Coverage:** **`5,047` lossless 2×3 grayscale PNG masks** (`192×324` per class tile) covering `hair`, `body`, `face`, `clothing`, `other`, and `background` via MediaPipe Selfie-Multiclass TFLite.
- **UV / Quadtree-Stable Brushing:** Per-polygon edits are anchored in normalized `[0, 1]²` UV triangle coordinates (`[[u0,v0],[u1,v1],[u2,v2]]`) so dynamic quadtree subdivision or coarsening never shifts or corrupts painted attributes.
- **Secondary Elasticity Physics:** Three selectable physical modes (`kinematic`, damped `spring`, `learned_lag`) plus horizontal/Telea background occlusion-fill and live edge-confidence heatmap.

### 1.3 Stereo 3D DIBR & WebXR VR180 (`observatory/vr/`)
- **Pipeline:** Two-layer ortho-stereo Depth-Image-Based Rendering (DIBR) with horizontal/Telea occlusion fill, bounded camera orbit clamps (`±18°` yaw, `±12°` pitch), Full-SBS (`1280×1080`, `stereo_mode=left_right`) video output, and interactive WebXR / SBS / Anaglyph / VR180 Dome playback.

### 1.4 Colab Tesla T4 GPU Motion-Weight Training (`observatory/gpu/`)
- **Architecture:** `96` parallel blend MLPs trained simultaneously on shuffled non-spatial delta features (`learn30.npz`) for `1,500` optimization steps.
- **Measured Performance:** Completed in **`3.5 seconds`** on Tesla T4 (`PyTorch 2.14.1+cu130`).
- **Winning Checkpoint:** **Winner `#67`** achieved best validation loss **`7.86758`** (population median `7.973739`).
- **Harvested Artifact:** `4,264`-byte compact `.npz` weights verified locally via SHA-256 (`1e609a05...`).

---

## 2. Neural Materials: Basalt Wet×Heat Bilinear Shader Study

**Repository:** [`https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab) (`neural-materials/`)

- **Model (`basalt-response-v1`):** Compact 16-unit ReLU shared trunk + 4 linear heads totaling **`436` parameters**, exported directly to a real-time WebGL2 fragment shader (`material.frag`).
- **Combined-State Accuracy:** Adding a bilinear `wet × heat` interaction head dropped combined-state MAE by **`90.8%`** (`0.033372 -> 0.003061`).
- **Zero-Bleed Silhouette Guardrail:** Half-mask isolation test verified **`0` protected pixels altered** across `279,217` editable pixels — directly informing the semantic mask guardrails in our Layer-Between-Layer engine.

---

## 3. Phonk Studio: 5-Stem DSP, 6-Gen Mutation, Continuous Cinema & Shader Bible

**Repository:** [`https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio)

### 3.1 5-Stem Pure-NumPy 48 kHz Phonk Engine & Iterative Mutator (`phonk_layers/`)
- **5 Independent Stems:** `808_sub`, `cowbell_lead`, `drums`, `vocal_chop`, and `fx_glue` synthesized at `48 kHz` stereo with causal FFT biquads, asymmetric tube/hard-clip saturation, formant-filtered vocal chops, stereo ping-pong delay, dark FDN convolution reverb, analog tape flutter, and kick-driven sidechain ducking.
- **Mastering Standard:** Broadcast loudness compliance at **`-14 dB` integrated LUFS** and **`<= -1.0 dB` True Peak**.
- **6-Generation Spectral/Rhythmic Mutator (`mutate.py`):** Across `6` generations × `6` candidates (`37` total evaluations against `drift_tokyo`):
  - **Composite Score:** **`48.26 -> 53.25`** (`+4.99` gain)
  - **Beat-Grid Alignment:** `61.51 -> 66.51` (`+5.00`)
  - **Spectral Match:** `48.32 -> 61.28` (`+12.96`)
  - **MFCC Band Similarity:** `36.21 -> 38.24` (`+2.03`)
  - **Dynamic Envelope Match:** `67.63 -> 73.51` (`+5.88`)

### 3.2 Continuous Cinema, Fernwater v2, Full Race Broadcast & Plate Generator
- **Fernwater v2 Nature Engine:** Procedural Three.js WebGL2 continuous creek and glen renderer (`brook_v2.js`, `glen_v2.js`, `fernwater_v2_fx.js`) with continuous 60-minute non-repeating camera/lighting progression and automated frame QA.
- **Full Race Broadcast (`race-broadcast/`):** Real-time 3D multi-car motorsport engine with live telemetry HUD, track minimap, synchronized procedural race commentary, and verified **`0` black seconds** across full broadcast renders.
- **Crisp JP/US License Plate Generator:** Resolved texture stretching via dedicated procedural embossing, bolt geometry, normal/roughness maps, and anisotropic mipmapping verified by close-up proof scripts.
- **7 Verified 1-Hour Continuous Films:** Includes *Willow Run* (`86,400` non-repeating D2Q9 C++ Lattice-Boltzmann fluid frames) assembled via zero-copy ISO-BMFF MP4 pipelines.

### 3.3 Graphics, Shader, Physics & Cinematography Math Bible (`graphics-bible/`)
- **Coverage:** Expanded from the `108`-entry target to **`112` numbered, production-verified entries** spanning `10` core domains (Terrain & Erosion, Volumetric Atmosphere, Water & Fluids, PBR Micro-Surfaces, Camera & Optics, Post-Processing, Procedural Geometry, Neural Rendering, Physics & Alternate Worlds, and Game Art/Cinematography Vocabulary), bundled with a zero-dependency searchable offline HTML explorer and paired with the `2,800+`-term [`teleion-game-rendering-lexicon`](https://github.com/ThatAITechGuy/teleion-game-rendering-lexicon).

---

## 4. Public Data, Geofilms, Atlas Endpoints & Content-to-Story Harnesses

**Repository:** [`https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab)

- **Geofilms Documentary Suite:** **`3×` full 1080p procedural documentaries** driven by public scientific & civic telemetry datasets, accompanied by `3D` public-records scenes (Moore EF5 Tornado + 13 NWS polygons, Puget Sound AIS Ferries, Flight 1549 Hudson River corridor with synchronized TRACON ATC audio).
- **Public Records Atlas:** **`35/35` verified live public-data atlas endpoints** alongside `259` reviewed records, `56` USA.gov jurisdiction portals, and `643` indexed public directory links.
- **Deterministic Field Studies (`Relief -> Glass -> Tide`):** **`28/28` recipes replayed twice with bit-identical SHA-256 hashes** (`0.399825` max pen deviation under `0.4` unit tolerance, retaining `3,397` of `78,387` vertices).
- **4 Content-to-Story Harnesses (`story-harnesses/`):**
  1. `article-to-story` — Validated on NASA Earth Observatory *"Lake Mead Keeps Dropping"*.
  2. `book-chapter-to-story` — Validated on H.G. Wells *The Time Machine* Ch. 1 (tension curve + character/dialogue extraction).
  3. `newspaper-to-story` — Validated on Library of Congress Chronicling America *New-York Tribune* (Oct 23, 1909).
  4. `github-project-to-story` — Validated on `teleion-generation` & `FastNoiseLite` (`Problem -> Architecture -> Benchmark -> Demo`).

---

## 5. Grokbot Experiment Library & 6 Verification Harnesses

**Repository:** [`https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab)

- **Structured Knowledge Base:** **`157` editable experiment cards** (`37` measured findings, `68` synthetic comparisons, `52` structured proposals) across 7 collections (`Swarm`, `Agent Kits`, `Operations`, `Civic Data`, `Creative`, `Guardrails`, `Upstream`).
- **6 Standalone Verification Harnesses (`verify.py`):** Re-executes all `6` main harnesses across `15` width/depth parameter settings and **`36` regression tests**:
  - **Swarm Missing-Control Detection:** Expanding starting hazard width from `4` to `6` raised missing-control detection from `68/102` (`34` missed) to **`102/102` (`100%`)**.
  - **Fingerprint Regression Rule:** Improved unit/period/order/case/type-aware fingerprinting from `6/14` to **`14/14`** exact pair agreement.
  - **Operations Silent-Recovery Probe:** Per-payer isolation preserved all `4` ready deliveries; a 3-minute probe recovered **`12/12` stalled jobs** in `30` checks (vs `78` checks for 1-minute polling).

---

## 6. Media, ComfyUI Offline Workbench & Discovery Labs

**Repository:** [`https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench`](https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench)

- **ComfyUI & AUTOMATIC1111 Motion Lab:**
  - **`13` custom ComfyUI nodes** (`Teleion` timing, optical-flow shot noise transport, tangent-space normal-map roughness filtering, linear-light atmospheric extinction, `4n+1` bridge-strip framing, contact-sheet img2img).
  - **`6` Editor Graphs + `6` matching API Graphs + `1` A1111 extension script** + **`6` repaired ComfyUI production stages** (`B, C, D, E, J, K`).
  - **Offline Deterministic Test Harness:** Verified **`152` RGB-identical offline previews** across repeatable synthetic contact-sheet runs with zero external downloads or hosted dependencies.
- **Motion, Continuity & Pixel Discovery Labs:**
  - **Rail Motion Calibration:** `0.251 px` median reserved-track residual, `0.76 mm` camera pose accuracy, `0.77%` median depth error across `508` landmarks; backdrop backfill raised `220 mm` novel-view coverage to **`96.7%`**.
  - **Continuity Frame Planner (`fps_plan.py`):** **`76/76`** + **`180/180`** irregular timing sequences passed; 12-frame lag residual drift cut from `0.940` (screen-fixed noise) to **`0.372`** (stereo reprojection).
  - **Khronos Pixel & Mesh Study:** **`30/30` Khronos-validated stereo GLB meshes** (`0` errors/warnings); 4-sample linear-light box AA cut RGB error by **`46.5%`** (`2.777 -> 1.485`) while avoiding `59.25` unsharp ringing overshoot levels.

---

## 7. Dual-Tier Teleion Intel Loop, Graph Weaver & Sanitizer Gate

**Repositories:** [`teleion-mac-ops-and-backup-kit`](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit) · [`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub)

- **Tier 1 Local Org Brain (Strict Local Isolation):** Incremental zero-LLM, zero-network SQLite/JSONL indexer using `(mtime_ns, size)` watermarks with automatic pruning of all encrypted/restricted vaults.
- **Tier 2 Public Intel & Graph Weaver (`intel.teleionlabs.com`):**
  - **3-Source Cross-Workstream Deduplicator:** Indexes `441` prior submissions (`124` research + `136` atlas + `181` recovery) with canonical URL (`utm_*`/fragment stripping) and normalized title checks.
  - **Typed Graph Weaver (`POST /bits/add`):** `14` verified typed edges targeting sparse live graph relations (`newer_than`, `disagrees_with`, `alternative_to`, `built_on`, `same_as`, plus `es`/`tl` multilingual bridges) + `10` verified Cycle 1 creator/policy bits validated offline and via non-saving `POST /bits/check`.
- **Strict Pure-Stdlib Secret, PII & Size Sanitizer (`sanitizer.py`):**
  - **`21/21` security unit tests PASS**, enforcing hard blocks on API key prefixes, private key blocks, OAuth/Bearer secrets, signed URLs, private cloud drive URLs, personal email domains, contact/outreach lists, symlinks, forbidden folders/DBs/media blobs, oversized files, and (in `--strict-paths` mode) local home directory paths.
