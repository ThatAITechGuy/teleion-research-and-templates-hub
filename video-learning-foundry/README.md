# Teleion Video Learning & Anti-Overfitting Acquisition Foundry (v2.0)

Lawful multi-source open video/image acquisition (`YouTube Creative Commons` via `yt-dlp`, `NASA Images API`, `Internet Archive`, `Wikimedia Commons`, optional `Pexels`), OpenCV 5.1 Farneback optical-flow & quality curation, and strict **Leave-One-Video-Out (LOVO)** iterative anti-overfitting learning harness.

## Measured Anti-Overfitting Breakthrough (`10` Real Creative Commons Videos, Zero Frame Leakage)

Evaluated strictly Leave-One-Video-Out across `10` real Creative Commons videos spanning wild quadrupeds (Red Fox, Forest Wildlife), rain-on-leaves, flowing mountain rivers, and motorsport (`1` static slideshow automatically rejected by the OpenCV curation gate):

| Iteration | Train Videos | Physics Aug | L2 Lambda | Train MAE | Unseen-Video Test MAE | Overfit Gap (`Test - Train`) |
|---|---:|:---:|---:|---:|---:|---:|
| **Iter 0:** 1-Video Overfit Baseline | `1` | No | `0.01` | `0.2094` | `2.7046` | `+2.4951` |
| **Iter 1:** 2-Video Pool + L2 Reg | `2` | No | `1.0` | `0.2105` | `0.8035` | `+0.5930` |
| **Iter 2:** 4-Video Pool + L2 Reg | `4` | No | `5.0` | `0.3161` | `0.5114` | `+0.1953` |
| **Iter 3:** Full 9-Video Diverse Pool | `9` | No | `12.0` | `0.4341` | `0.4728` | `+0.0387` |
| **Iter 4:** Full Pool + Physics Augmentation | `9` | **Yes** | `32.0` | `0.4415` | **`0.4570`** | **`+0.0155`** |

- **Unseen-Video MAE Reduction:** **`-83.10%`** (`2.7046 -> 0.4570`)
- **Overfitting Gap Reduction (`Test - Train`):** **`-99.38%`** (`+2.4951 -> +0.0155`)

## Visual RGB + Farneback Dense Optical-Flow Curation Strips

| Wild Red Fox Meadow (`ytcc_Tcvr7-o_6B0`) | Flowing River Rapids (`ytcc_aUqxObnXiHY`) | Motorsport Track (`ytcc_AACbt51CGBw`) |
|---|---|---|
| ![Red Fox Flow Strip](processed/strips/ytcc_Tcvr7-o_6B0_flow_strip.jpg) | ![River Flow Strip](processed/strips/ytcc_aUqxObnXiHY_flow_strip.jpg) | ![Vehicle Flow Strip](processed/strips/ytcc_AACbt51CGBw_flow_strip.jpg) |

## Core Modules

- **`acquire_media.py` (v2.0):** Queries & downloads verified Creative Commons YouTube segments (`sp=EgIwAQ%3D%3D` + secondary `--match-filter "license ~= '(?i)creative commons'"` + `--download-sections "*0:03-0:23"` clip slicing), NASA PD MP4s, Internet Archive MP4s, Wikimedia Commons, and optional Pexels API, logging SHA-256 and full creator/license attribution into `PROVENANCE_MANIFEST.json`.
- **`video_processor.py`:** OpenCV 5.1 Farneback dense optical flow separating global camera pan from foreground articulated motion, 64-bit `dHash` near-duplicate elimination, HSV Bhattacharya shot-cut detection, Laplacian focus sharpness, 8×8 macroblock artifact scoring, `1/f^beta` natural spectral slope, CIELAB lighting clustering, and visual RGB+Flow strip export.
- **`video_dataset_pipeline.py`:** Source-disjoint stratified splitting, causal gap-buffered temporal splitting, and `ffprobe` quality gating.
- **`iterative_learning_harness.py`:** Strict LOVO learning-curve benchmark, physics-safe domain augmentation (mirror flip, Froude speed scaling `0.85x–1.18x`, camera-pan drift injection), and Hard-Example Active Acquisition Advisor emitting targeted next-wave queries.
- **`docs/ANTI_OVERFITTING_DATA_AND_ITERATION_PLAYBOOK.md`:** Complete 6-stage architecture, curation thresholds, and Three.js / quadruped integration strategy.

## Quick Start

```bash
# 1. Acquire verified Creative Commons & Public Domain clips (20s slices, < 15 MB)
python3 acquire_media.py --query "red fox running wildlife" --domain quadruped \
  --sources yt_cc,wikimedia --download-videos 3 --max-video-mb 15 --out datasets/live_pool/quadruped

# 2. Extract OpenCV Farneback optical flow, dHash dedup, shot-cuts & quality curation
uv run --with opencv-python-headless --with numpy --with pillow \
  python3 video_processor.py --input-dir datasets/live_pool --out processed

# 3. Run strict LOVO anti-overfitting benchmark & active blindspot recommendations
uv run --with numpy \
  python3 iterative_learning_harness.py --features processed/processed_video_features.json --out-dir benchmarks

# 4. Run full 8-test regression suite
uv run --with opencv-python-headless --with numpy --with pillow \
  python3 -m unittest discover -s tests -v
```
