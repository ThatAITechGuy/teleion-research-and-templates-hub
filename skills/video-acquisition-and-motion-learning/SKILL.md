---
name: video-acquisition-and-motion-learning
description: >-
  Lawfully acquire diverse real-world open/public-domain/Creative-Commons training videos
  and images (NASA Images API, Wikimedia Commons, Internet Archive, yt-dlp CC-only),
  extract optical-flow, spectral, and CIELAB features, enforce source-disjoint
  anti-overfitting splits, and gate training quality before motion or look learning.
---

# Anti-Overfitting Open Video Acquisition & Motion-Learning Skill

Use `$HOME/projects/teleion-video-learning-foundry/` whenever collecting real-world training videos for quadruped motion learning, weather/water physics, vehicle dynamics, or neural look transfer without overfitting to single clips.

## Core Principles

1. **Lawful Open-License Provenance Only:** Acquire exclusively via official APIs and explicit Creative Commons / Public Domain filters:
   - **NASA Images & Video API** (`https://images-api.nasa.gov/search`) — US Gov Public Domain.
   - **Internet Archive API** (`https://archive.org/advancedsearch.php`) — Public Domain / USFWS / NPS / Prelinger / CC0.
   - **Wikimedia Commons API** (`https://commons.wikimedia.org/w/api.php`) — CC0 / CC-BY / Public Domain wildlife & nature clips.
   - **YouTube Creative Commons (`yt-dlp`)** — ONLY via `uv run --with yt-dlp yt-dlp --match-filter "license~=Creative Commons"` with full attribution logged in `PROVENANCE_MANIFEST.json`. Never bypass paywalls, auth gates, or DRM.
2. **Strict Anti-Overfitting Splits (Zero Temporal Leakage):**
   - **Source-Disjoint Splits:** Lock every unique `source_video_id` into a single partition (`train` / `val` / `test`) so adjacent frames from the same recording NEVER leak across splits.
   - **Single-Recording Causal Fallback:** When evaluating on a single clip, enforce strict causal prefix windows (`train < gap_buffer < val < gap_buffer < frozen_test`) with automated causality assertions.
   - **Domain-Diversity Stratification:** Balance lighting (dawn, overcast, rain, twilight), camera motion (tripod, pan, tracking), biome (forest, creek, snow, asphalt), and Froude speed regimes (`Fr = v^2 / (g * L_leg)`).
3. **Automated Quality & Anti-Artifact Gate Before Training:**
   - Filter every candidate clip with `ffprobe` (min `>= 720p`, `>= 24 fps`, `>= 3s`, no corrupt frames), optical motion energy check (reject static slideshows), and `photoreal_setpoint_evaluator.py` (reject low-poly/synthetic/watermarked clips).
4. **Standard Commands:**
   ```bash
   cd $HOME/projects/teleion-video-learning-foundry
   python3 acquire_media.py --query "red fox running" --sources nasa,archive,wikimedia --limit 10 --out datasets/fox_pool
   python3 video_dataset_pipeline.py --manifest datasets/fox_pool/PROVENANCE_MANIFEST.json --out datasets/fox_splits
   python3 -m unittest discover -s tests -v
   ```
