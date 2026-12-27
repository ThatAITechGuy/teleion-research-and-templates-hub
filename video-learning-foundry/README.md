# Teleion Video Learning & Anti-Overfitting Acquisition Foundry

Lawful multi-source open video/image acquisition, provenance tracking, technical `ffprobe` quality gating, and strict anti-overfitting split governance for wildlife locomotion, weather/water optics, and vehicle dynamics learning.

## Why This Exists

Single-video motion models easily overfit to one camera angle, lighting condition, or stride cadence. This foundry solves overfitting structurally:

1. **Multi-Source Open Acquisition (`acquire_media.py`):** Queries **NASA Images & Video API** (US Gov Public Domain), **Internet Archive** (PD/CC/USFWS/NPS), **Wikimedia Commons** (CC0/CC-BY), plus an optional **Creative-Commons-only `yt-dlp`** command builder (`--match-filter "license ~= '(?i)creative commons'"`) logging SHA-256 hashes and attribution in `PROVENANCE_MANIFEST.json`.
2. **Strict Zero-Leakage Splits (`video_dataset_pipeline.py`):**
   - `source_disjoint_split()` locks every unique `source_id` into strictly ONE split (`train` / `val` / `test`) with provider/biome stratification and Shannon diversity entropy checks.
   - `causal_temporal_split()` enforces `train < gap_frames < val < gap_frames < test` buffers on single-clip evaluations.
   - `probe_video_quality()` rejects clips below `720p`, `24 fps`, or `3.0 s` before training.

## Quick Start

```bash
# 1. Acquire open-license wildlife / water reference catalog
python3 acquire_media.py --query "red fox wildlife" --sources nasa,archive,wikimedia --limit 6 --out datasets/fox_pool --print-yt-cc-cmd

# 2. Generate strict source-disjoint train/val/test splits
python3 video_dataset_pipeline.py --manifest datasets/fox_pool/PROVENANCE_MANIFEST.json --out datasets/fox_splits

# 3. Validate candidate video quality via ffprobe
python3 video_dataset_pipeline.py --probe-video path/to/clip.mp4

# 4. Run unit tests
python3 -m unittest discover -s tests -v
```
