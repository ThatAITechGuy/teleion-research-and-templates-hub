# Measured Results & Verified Benchmarks Compendium

> **Scope:** Strictly sanitized, reproducible public benchmarks and telemetry across the 12-repository **Teleion / ThatAITechGuy** open-source suite (verified **December 27, 2026**).  
> **Privacy Guarantee:** Zero private chat logs, zero credentials, zero personal emails, zero private Drive links, and zero hardcoded local home paths.

---

## Executive Scorecard

| # | Domain / Benchmark | Primary Verified Result | Repository |
|---:|---|---|---|
| 1 | Prism Calibrated Human-Dance Reconstruction | **`SSIM 0.9775`**, **`PSNR 34.71 dB`**, blind holdout **`SSIM 0.9398`** | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) |
| 2 | 10-Look / 12-Variation Factory Segmentation | **`5,047`** lossless 6-class PNG masks + UV-stable polygon brush | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) |
| 3 | DIBR VR Stereo 3D Pipeline | **`0.0%`** post-inpaint disocclusion, **`37.31 dB`** L/R consistency | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) |
| 4 | Neural Basalt Bilinear Wet×Heat Shader | **`-90.8%`** combined-state MAE (`0.0334 -> 0.0031`), `0` bleed | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) |
| 5 | Fernwater 2.0 Continuous WebGL2 Cinema | **`23-29 FPS`** live + **`7`** verified Hour Editions | [`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio) |
| 6 | Graphics, VFX & Shader Math Formula Bible | **`112`** verified formulas + **`2,918`** Game Rendering Lexicon terms | [`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio) / [`teleion-game-rendering-lexicon`](https://github.com/ThatAITechGuy/teleion-game-rendering-lexicon) |
| 7 | `Lake-Mead-Map-to-Ground` 3D USGS Geofilm | **`-14.8 LUFS`** integrated loudness, **`100%`** QA green (`10` mastered films) | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 8 | 4 Content-to-Story Harnesses & Skills | **`31 / 31`** source-anchored claims verified (`100%` SHA-256 provenance) | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 9 | Public Data Atlas & Economy Explorer | **`13,461`** datasets, **`35`** live gov deltas, **`3,142`** US counties | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 10 | Media, ComfyUI/A1111 & PBR Model Inventory | **`5`** CPU-verified graphs (`152` previews), **`37`** HF PBR/3D + **`34`** repos + **`28`** binaries | [`teleion-media-and-comfy-workbench`](https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench) |
| 11 | Grokbot Experiment & Verification Lab | **`157`** cards, **`6`** harness families, **`102 / 102`** missing controls caught | [`teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab) |
| 12 | Teleion Intel Hygiene & Live Graph Waves | **`1,131 / 1,434`** broken links diagnosed; **`192`** verified live bits/edges across 5 waves | [`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub) |

---

## 1. 3D, Neural Rendering & VR Stereo Benchmarks

### 1.1 Prism Calibrated Human-Dance Reconstruction (`teleion-neural-scene-lab`)

Evaluated across `136` sampled validation points spanning `5,047` rendered frames (`640x1080`, `30 fps`, calibrated resting camera lock `yaw = 0 deg, pitch = 0 deg`):

| Evaluation Split | SSIM | PSNR (dB) | Global PSNR (dB) | MAE | P95 Error | Sobel Edge Error |
|---|---:|---:|---:|---:|---:|---:|
| **Final Encoded `Prism.mp4`** | **`0.9775`** | **`34.71`** | `34.66` | `3.85` | `8.13` | `4.54` |
| **Fitted Reconstruction** | **`0.9805`** | **`37.17`** | `37.06` | `2.72` | `6.41` | `3.78` |
| **Blind Holdout Midpoint Prediction** | **`0.9398`** | **`27.75`** | `25.92` | `5.35` | `21.58` | `17.89` |
| Linear Interpolation Baseline | `0.9120` | `25.90` | `24.75` | `6.32` | `30.71` | `18.10` |
| Reference Proxy Ceiling | `0.9912` | `44.62` | `44.54` | `0.87` | `3.05` | `2.08` |

- **Colab Tesla T4 Motion-Weight Training:** `96` parallel candidate blend MLPs trained for `1,500` steps in **`3.5 s`** on Tesla T4; winner **`#67`** achieved validation loss **`7.86758`** in a compact **`4,264 B`** SHA-256 verified artifact.
- **Adaptive Geometry:** Balanced-fan quadtree (`256x256` base grid, adaptive `L3-L7`) with zero T-junction cracks.

### 1.2 10-Look / 12-Variation Factory & UV-Stable Polygon Brush

- **Lossless Segmentation Cache:** **`5,047`** lossless 6-class segmentation PNG masks (`hair`, `body`, `face`, `clothing`, `other`, `background`; `192x324` per class grid) generated via MediaPipe Selfie-Multiclass TFLite and reused across all downstream look and stereo rebuilds.
- **UV-Stable Polygon Edits:** All per-polygon brush overrides persist in normalized UV triangles `[[u0,v0],[u1,v1],[u2,v2]] in [0,1]^2`, guaranteeing zero edit drift under dynamic quadtree subdivision.
- **Basalt Bilinear Neural Material Head:** `436`-parameter WebGL2 fragment shader (`16`-unit ReLU shared trunk + `4` linear heads) reduces combined wet×heat MAE by **`90.8%`** (`0.033372 -> 0.003061`) with **`0`** protected pixels altered across `279,217` editable pixels.
- **Fieldglass Neural Materials:** `181` active parameters per surface across basalt, copper, and ice with verified WGSL, HLSL, and Godot shader ports.

### 1.3 Depth-Image-Based Rendering (DIBR) VR Stereo 3D Pipeline

| Parameter / Metric | Verified Measurement |
|---|---|
| Output Format | `1280x1080` Full Side-by-Side (`stereo_mode=left_right`), `30 fps` |
| Proof Clip Duration & Size | `300` frames (`10.0 s`, frames `700..999`), `3.87 MiB` (`4,060,744 B`) |
| Stereo Baseline & Convergence | `24.0 px` baseline, `0.56` normalized convergence depth |
| Disparity Range | `[-12.80 px, +10.29 px]` |
| Post-Inpaint Disocclusion Rate | **`0.0%`** (horizontal + Telea background occlusion-fill) |
| Left/Right Photometric Consistency | **`37.31 dB`** |

### 1.4 Game Rendering Lexicon, Neural Critic & Discovery Studies

- **Game Rendering Lexicon (`teleion-game-rendering-lexicon`):** `2,918` verified rendering terms across `11` domains, `239`-cluster semantic synonym graph, `7`-axis composable variation matrix (`10` lighting rigs x `8` BG noise controls x `7` FG noise controls), `6`-profile allowance-aware fidelity critic, trainable SIREN neural appearance MLP, `11` executable procedure books, and `52`-variation catalog.
- **Discovery — Calibrated Rail Motion:** `0.251 px` median reserved-track residual, `0.76 mm` camera accuracy, `0.77%` median depth error across `508` landmarks; 4-layer depth beats naive continuous stereo at 4 of 5 camera offsets, while backdrop backfill raises `220 mm` coverage to **`96.7%`**.
- **Discovery — Temporal Continuity:** `fps_plan.py` passes **`76/76`** and **`180/180`** irregular timing sequences; 12-frame lag residual drift measured at **`0.372`** (stereo reprojection) vs `0.469` (chained optical flow) vs `0.940` (screen-fixed noise).
- **Discovery — Pixels & Rasterization:** **`30`** Khronos-validated stereo GLB meshes (`0` errors/warnings); 4-sample linear-light box downsampling cuts RGB error by **`46.5%`** (`2.777 -> 1.485`) while eliminating unsharp ringing (`59.25` overshoot levels avoided).

---

## 2. Procedural Audio, Continuous Cinema & Racing Benchmarks (`teleion-phonk-cinema-studio`)

| Module | Verified Result | Technical Notes |
|---|---|---|
| **Fernwater 2.0 Nature Engine** | **`23-29 FPS`** live WebGL2 | Vertex-shader wind gusts, swaying ferns, bioluminescent glow particles, refractive swimming fish, multi-phase day/dusk/night/dawn lighting |
| **Verified Hour Editions** | **`7`** full 60-minute masters | Includes `Willow Run` (`86,400` unique `1080p24` frames, `2.05 GB`) and `Rain Glass` (`2.61 GB`); loudness-normalized `-14 dB LUFS` / `<= -1 dB TP` |
| **Full Race Broadcast Engine** | **`3`** flagship circuits (`Daytona`, `Monza`, `Spa`) | Multi-car dry/rain physics, live broadcast HUD (speed/RPM/gear/lap/gap), animated minimap, weather/HUD variations, commentary audio |
| **High-DPI Embossed License Plates** | **`3`** regional standards (`JP`, `EU`, `US`) | Close-up typography QA, 3D bolt geometry, normal/roughness embossing, anisotropic mipmapping (`verify_plates.py`) |
| **Graphics, VFX & Shader Math Bible** | **`112`** verified formulas | Interactive HTML formula explorer + Python verification (`verify_bible.py`) + extended `120`-entry compendium |
| **Phonk Reference-Mirror Engine** | **`5`** modular stems | `808_sub`, `cowbell_lead`, `drums`, `vocal_chop`, `fx_glue` with iterative spectral/onset/MFCC similarity mutation loop |

---

## 3. Public Data, 3D USGS Geofilms & Content-to-Story Benchmarks (`teleion-public-data-and-story-lab`)

### 3.1 Geofilms & Mastered Public-Data Cinema

- **`Lake-Mead-Map-to-Ground`:** 3D USGS DEM `geofilms/` production mastered at **`-14.8 LUFS`** integrated loudness (`<= -1 dB` True Peak), **`100%` QA green** across audio, frame cadence, and caption sync.
- **YouTube-Ready Mastered Films:** **`10`** completed broadcast-mastered films spanning terrain flythroughs, public telemetry, and continuous cinema.
- **Public Data Atlas & Economy Explorer:** **`13,461`** cataloged public datasets, **`35`** live government dataset deltas verified, and **`3,142`** US counties interactive Economy Explorer.
- **Deterministic Local Procedural Geometry Forks:** `FastNoiseLite`, `delaunator`, and `simplify-js` verified across **`28`** repeatable recipes with **`0.399825`** max pen deviation.

### 3.2 Four Content-to-Story Harnesses (`31 / 31` Source-Anchored Claims)

| Harness | Validated Benchmark Source | Provenance Claims | Output Bundle |
|---|---|---:|---|
| `article-to-story` | NASA Earth Observatory (*Lake Mead Keeps Dropping*) | `100%` pass | `story.json`, `provenance.json`, 3 hooks, `shot-list.{json,csv}`, `.srt`/`.vtt`, SVG plates, `storyboard.html` |
| `book-chapter-to-story` | H.G. Wells (*The Time Machine*, Chapter 1, Gutenberg) | `100%` pass | Scene/cast/dialogue extraction, computed tension curve, ambient audio map, SVG plates, `storyboard.html` |
| `newspaper-to-story` | Library of Congress Chronicling America (*New-York Tribune*, Oct 23, 1909) | `100%` pass | OCR hyphenation repair, dated broadcast lower-thirds, normalized Ken Burns `zoom_box` SVG plates |
| `github-project-to-story` | Local procedural forks (`teleion-generation` & `FastNoiseLite`) | `100%` pass | Problem -> Architecture -> Measured Benchmark -> Live Demo arc with code callouts & benchmark SVGs |
| **Combined Suite** | **All 4 Harnesses** | **`31 / 31` verified** | Every numeric & quote claim carries exact `char_start`..`char_end` spans + SHA-256 input digest |

---

## 4. Media, ComfyUI/A1111 Workbench & Agent Verification Harnesses

### 4.1 Media & ComfyUI/A1111 Workbench (`teleion-media-and-comfy-workbench`)

- **ComfyUI/A1111 Motion Lab:** `13` offline ComfyUI custom motion nodes, **`5`** real CPU-verified workflow graphs (`6` editor v0.4 + matching API graphs total), `1` AUTOMATIC1111 contact-sheet script with per-shot cut reset, verified for identical RGB digests across **`152`** deterministic previews.
- **Repaired Production Workflows:** **`6`** audited & repaired ComfyUI production workflows (Stages B, C, D, E, J, K).
- **Unified Open Model & Tool Inventory:** **`37`** Hugging Face neural PBR/3D checkpoints + **`34`** GitHub repositories + **`28`** verified binary releases + ComfyUI/A1111 marketplaces index + Mov2Mov depth-anchored continuity benchmark.

### 4.2 Grokbot Experiment & Verification Harness Lab (`teleion-grokbot-harness-lab`)

- **Experiment Library:** **`157`** sanitized editable experiment cards across **`7`** collections (`37` measured findings, `68` synthetic comparisons, `52` proposals) — zero private transcripts or credentials.
- **Runnable Harnesses & Regression Suite:** **`6`** runnable Python 3.11+ harness families verified by **`36`** automated regression checks.
- **Swarm Missing-Control Patch:** Caught **`102 / 102`** missing-control omissions (`100%` detection rate) in controlled mutation-swarm replay benchmarks.
- **Silent Recovery Scheduler:** Verified automated detection and deterministic replay recovery for silent scheduler stalls.

---

## 5. Teleion Intel Data Hygiene, Sanitizer & Live Contribution Waves

### 5.1 Pre-Publish Hygiene & Broken-Link Forensics

- **Intel Feed Link Audit:** Diagnosed **`1,131 / 1,434`** broken, dead, placeholder, or redirect-trapped links (`78.9%`) in legacy Intel feeds prior to automated link repair and canonical URL normalization.
- **Structured Research Queue:** **`89`** public research questions with explicit falsification/reject criteria (`Research-queue.csv`).
- **Offline Draft Reviewer (`review_draft.py`):** Zero-network pre-flight verifier checking HTTPS identity, placeholder pages, anchor passages, numeric grounding, and prior-claim collisions.
- **Sanitizer Gate (`sanitizer.py`):** Pure-stdlib scanner verified by **`21`** regression unit tests blocking API keys, OAuth secrets, PEM keys, signed URLs, private Drive links, personal emails, contact suppression files, `.sqlite` DBs, symlinks, hardcoded home paths, and oversized files.

### 5.2 Verified Live `intel.teleionlabs.com` Contribution Waves

| Wave | Verified Accepted / Submitted | Content Focus |
|---|---:|---|
| Initial Curated Wave | **`23 / 28`** | Verified open-source graphics, data & ops resources (5 rate/dedup filtered cleanly) |
| Bulk Verified Wave | **`124 / 124`** | Evidence-grounded technical references passing `review_draft.py` + `POST /bits/check` |
| Wave 1 — Curated Repos & Skills | **`10 / 10`** | Canonical public GitHub repository & portable skill entries |
| Wave 2 — Typed Graph Weaver Edges | **`25 / 25`** | Sparse/0-edge types (`newer_than`, `disagrees_with`, `alternative_to`, `built_on`, `same_as`, `looks_like`, `sounds_like`) + `es`/`tl` language bridges |
| TRELLIS / Neural PBR Wave | **`10 / 10`** | Verified Hugging Face neural 3D/PBR checkpoints and material benchmarks |
| **Total Verified Live Contributions** | **`192`** live bits & graph edges | Plus **`18`** canonical public feed bits published in [`graph/items.jsonl`](../graph/items.jsonl) |

---

*Re-verify the local showcase integrity and sanitizer status anytime via `python3 verify_showcase.py`.*
