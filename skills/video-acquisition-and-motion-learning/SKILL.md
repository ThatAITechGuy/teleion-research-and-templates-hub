---
name: video-acquisition-and-motion-learning
description: >-
  Lawfully acquire diverse real-world open/public-domain/Creative-Commons training videos
  and images (YouTube CC via yt-dlp, NASA Images API, Internet Archive, Wikimedia Commons),
  run OpenCV Farneback optical flow, shot-cut, dHash dedup, blur/blockiness/spectral curation,
  enforce strict Leave-One-Video-Out anti-overfitting splits & physics augmentations, and
  mine hard-example next-wave acquisition queries.
---

# Anti-Overfitting Open Video Acquisition & Motion-Learning Skill (v2.0)

Use `$HOME/projects/teleion-video-learning-foundry/` whenever acquiring real-world training videos for quadruped motion learning, rain/water physics, vehicle dynamics, or neural look transfer without overfitting to single clips.

## 6-Stage Anti-Overfitting Flywheel

1. **Lawful Multi-Source Acquisition (`acquire_media.py`):**
   - **YouTube Creative Commons (`yt_cc`):** Uses official CC search filter (`sp=EgIwAQ%3D%3D`) PLUS secondary `yt-dlp --match-filter "license ~= '(?i)creative commons'"` AND post-download `.info.json` license check (deletes any non-CC file automatically).
   - **NASA Images & Video API (`nasa`):** US Gov Public Domain `.mp4` streams.
   - **Internet Archive (`archive`):** Public Domain / CC0 / USFWS / NPS `.mp4` derivatives.
   - **Wikimedia Commons (`wikimedia`):** CC0 / CC-BY wildlife & nature stills/videos.
   - **Optional Pexels (`pexels`):** Activated only when `PEXELS_API_KEY` is present in environment.
   - Logs creator, license, URL, duration, size, and SHA-256 into `PROVENANCE_MANIFEST.json`. Never bypass paywalls, auth gates, or DRM.
2. **OpenCV Image & Video Processing + Curation Gate (`video_processor.py`):**
   - **64-bit `dHash` Perceptual Dedup** (`hamming <= 6` rejects re-encoded cross-platform duplicates before splitting).
   - **HSV Histogram Shot-Cut Detector** (Bhattacharya `> 0.42` isolates unbroken continuous shots).
   - **Anti-Garbage Filters:** Rejects blurry clips (`Laplacian < 18`), heavy compression (`8x8 blockiness > 1.48`), static slideshows (`fg_flow < 0.06 px`), and audits natural `1/f^beta` spatial spectral slope.
   - **Farneback Dense Optical Flow (`cv2.calcOpticalFlowFarneback`):** Separates global camera pan (median `(u, v)`) from articulated foreground motion, extracts FFT cadence (`Hz`), `CIELAB` lighting buckets, and saves visual RGB + HSV optical-flow strips.
3. **Strict Anti-Overfitting Splits & LOVO Iterative Learning (`video_dataset_pipeline.py`, `iterative_learning_harness.py`):**
   - **Zero-Leakage LOVO / Source-Disjoint Splits:** Lock every unique video into ONE partition; fit feature normalization (`mean`/`std`) strictly on train fold only.
   - **Physics-Safe Domain Augmentation:** Horizontal mirror flip, Froude cadence speed scaling (`0.85x`, `1.18x`), and camera-pan drift injection.
   - **Hard-Example Active Acquisition Advisor:** Ranks worst unseen `(domain, lighting_bucket)` errors and prints exact next-wave `acquire_media.py` commands.

## Standard Commands

```bash
cd $HOME/projects/teleion-video-learning-foundry

# 1. Acquire & download verified Creative Commons / Public Domain videos
python3 acquire_media.py --query "red fox running wildlife" --domain quadruped \
  --sources yt_cc,wikimedia --download-videos 3 --max-video-mb 15 --out datasets/live_pool/quadruped

# 2. Run OpenCV Farneback optical flow, shot-cut, dHash dedup & quality curation
uv run --with opencv-python-headless --with numpy --with pillow \
  python3 video_processor.py --input-dir datasets/live_pool --out processed

# 3. Run strict LOVO iterative anti-overfitting benchmark & get active acquisition blindspots
uv run --with numpy \
  python3 iterative_learning_harness.py --features processed/processed_video_features.json --out-dir benchmarks

# 4. Run full regression test suite (core + OpenCV + LOVO)
uv run --with opencv-python-headless --with numpy --with pillow \
  python3 -m unittest discover -s tests -v
```
