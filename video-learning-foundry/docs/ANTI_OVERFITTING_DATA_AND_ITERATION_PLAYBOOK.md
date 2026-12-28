# Anti-Overfitting Video Acquisition, Image/Video Processing & Iterative Learning Playbook (v2.0)

## Why Single-Clip Motion & Look Models Overfit — And How We Solve It Structurally

When a quadruped motion learner, water-physics shader calibrator, or neural look model trains on a single clip (e.g., one snow-walk recording or one lighting angle), it memorizes:
- That single camera's pan rate and focal length,
- That single lighting temperature and shadow contrast,
- That single animal's or vehicle's exact cadence/speed (`Fr` Froude regime),
- Background textures correlated with foreground limbs.

**Solution:** Replace one-off ad-hoc scraping with a closed-loop **6-Stage Anti-Overfitting Flywheel** (`teleion-video-learning-foundry` v2.0):

```
[1. Multi-Source Legal Acquisition]  (YouTube CC sp=EgIwAQ==, NASA PD, Internet Archive, Wikimedia, Pexels)
                │
                ▼
[2. Curation, Shot-Cut & pHash Gate] (SHA-256 + 64-bit dHash dedup, HSV cut detection, Laplacian focus,
                │                     8x8 blockiness ratio, 1/f^beta natural spectral slope, zero slideshows)
                ▼
[3. Dense Optical Flow & Optics]     (Farneback flow separating global camera pan from articulated foreground
                │                     motion, FFT cadence Hz, CIELAB lighting/biome fingerprints)
                ▼
[4. Strict Zero-Leakage Splits]      (Leave-One-Video-Out / Source-Disjoint Stratified Folds + Causal Buffers)
                │
                ▼
[5. Physics-Safe Augmentation + Reg] (Mirror flip, Froude speed scaling 0.85x-1.18x, camera-pan drift injection,
                │                     CIELAB lighting jitter, L2-regularized dynamics trained strictly on train stats)
                ▼
[6. Hard-Example Active Acquisition] (Rank worst unseen lighting/biome/motion blindspots -> emit next targeted
                                      `acquire_media.py` queries -> repeat!)
```

---

## Stage 1 — Multi-Source Legal Open Video Acquisition (`acquire_media.py`)

| Source | Flag | License / Verification | Best Visual Domains |
|---|---|---|---|
| **YouTube Creative Commons** | `yt_cc` | Official CC search filter (`sp=EgIwAQ%3D%3D`) **PLUS** hard secondary `yt-dlp --match-filter "license ~= '(?i)creative commons'"` & post-download `.info.json` verification | Wild quadrupeds (red fox, wolf, deer, otter), rain on leaves, flowing creeks, track motorsport |
| **NASA Images & Video API** | `nasa` | US Gov Public Domain (`images-api.nasa.gov`) | Ocean waves, atmospheric clouds, Earth rain/storms, spacecraft, clean 1080p B-roll |
| **Internet Archive** | `archive` | Public Domain / CC0 / USFWS / NPS (`archive.org/advancedsearch.php`) | Archival wildlife, national park rivers, aviation, historical vehicles |
| **Wikimedia Commons** | `wikimedia` | CC0 / CC-BY (`commons.wikimedia.org/w/api.php`) | High-resolution zoological anatomy & coat photography, `.webm` nature clips |
| **Pexels Video API** | `pexels` | Free stock license (activated only when `PEXELS_API_KEY` env var is set) | Crisp 1080p/4K slow-motion rain, macro leaves, forest creeks, cars |

### Hard Acquisition Hygiene Rules
1. Never bypass paywalls, auth gates, DRM, or CAPTCHAs; download **exclusively** verified Public Domain / CC0 / Creative Commons Attribution clips.
2. Always log creator, source URL, license string, duration, size, and SHA-256 checksum into `PROVENANCE_MANIFEST.json`.
3. Never commit bulky raw downloaded `.mp4` training lakes to GitHub; commit only compact scripts, provenance manifests, extracted feature JSONs, visual analysis strips (`< 300 KB`), and benchmark reports.

---

## Stage 2 & 3 — OpenCV Image & Video Processing Gates (`video_processor.py`)

Every candidate clip must pass automated computer-vision curation BEFORE entering training:

| Quality / Curation Metric | Rejection Threshold | Purpose |
|---|---|---|
| **SHA-256 Exact Checksum** | Exact match | Blocks duplicate files across mirrors |
| **64-bit Perceptual `dHash`** | Hamming distance `<= 6` | Catches re-encoded/cropped re-uploads across YouTube & Archive so they never leak across train/test splits |
| **HSV Histogram Shot-Cut Detector** | Bhattacharya dist `> 0.42` | Segments unbroken continuous shots; prevents optical-flow explosions across jump cuts |
| **Laplacian Focus Variance** | `< 18.0` | Rejects out-of-focus or motion-smeared low-detail videos |
| **8×8 Macroblock Artifact Ratio** | `> 1.48` | Rejects heavily re-compressed low-bitrate garbage |
| **Foreground Flow Energy** | `< 0.06 px/frame` | Rejects static Ken Burns photo slideshows masquerading as real videos |
| **`1/f^beta` Natural Spectral Slope** | Audited (`R²`, `beta ~ 1.8–3.0`) | Flags synthetic flat-shaded CGI or artificial fractal patterns |
| **Global vs Foreground Flow Split** | Median `(u, v)` subtracted | Separates handheld camera panning from true animal leg/tail/water-ripple articulated kinematics |

---

## Stage 4, 5 & 6 — Iterative Anti-Overfitting Learning & Active Acquisition (`iterative_learning_harness.py`)

1. **Strict Leave-One-Video-Out (LOVO) Cross-Validation:** Every test video is 100% unseen during feature scaling (`mean`/`std` computed on train fold ONLY) and model fitting.
2. **Physics-Safe Domain Augmentation:**
   - **Horizontal Mirror Flip:** Negates horizontal camera pan (`global_u -> -global_u`) while preserving articulated motion speeds and directional entropy.
   - **Froude / Cadence Speed Scaling (`0.85×`, `1.18×`):** Teaches scale invariance across slower/faster animals and wind/river currents.
   - **Camera-Pan Drift & Sensor-Noise Injection:** Prevents models from memorizing tripod-only footage and hardens generalization to handheld wildlife tracking shots.
3. **Hard-Example Active Acquisition Loop:** After every LOVO iteration, `iterative_learning_harness.py` groups unseen errors by `(domain, lighting_bucket)` and prints exact next-wave `acquire_media.py` CLI commands targeting the highest-error visual blindspots.

---

## Integration With Teleion 3D & Quadruped Repositories

- **`fieldwork-quadrupeds` (`tools/motion_learning_v2.py`):** Feed multi-video wildlife pools from `datasets/live_pool/quadruped/` into causal gait-phase & stance-dwell fitting so the fox controller generalizes beyond a single snow recording.
- **`teleion-quadruped-fox-lab` (`gpu/Quadruped-MANN-Wildlife-T4.ipynb`):** Feed source-disjoint wildlife clips into Colab T4 pose extraction + `MANN-Lite` multi-gait training.
- **`teleion-3d-foundry/qoctree_refiner/`:** Use real extracted `CIELAB` palettes and `1/f^beta` spectral distributions from curated rain/water/wildlife clips as quantitative material targets for the 2,500-step Q-Octree vector residual bank.
- **`teleion-cinema-10min/`:** Calibrate raindrop ripple cadence (`Hz`), leaf-drop acoustics, and twilight/dawn `L*a*b*` tone curves against real rain-on-leaves reference footage.
