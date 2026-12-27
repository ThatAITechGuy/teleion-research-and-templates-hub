# Teleion Creative QA — Cinema Quality Gate, Zero-Bad-TTS & Hook/Intro Lab

A zero-dependency quality gate, cinema craft specification, and interactive 0–5s hook studio built to eliminate robotic TTS voiceovers, sluggish intros, low-poly/old-fractal shortcuts, and retention-killing storyboard antipatterns across video, shader, and narrative pipelines.

## Contents

- **[docs/CREATIVE_ANTIPATTERNS_AND_CRAFT_SPEC.md](docs/CREATIVE_ANTIPATTERNS_AND_CRAFT_SPEC.md)** — Practitioner-grade standard cataloging **31 Avoidable Antipatterns** across 5 domains (*Audio & Zero-Bad-TTS*, *Intros & First-3-Second Hooks*, *Graphics/Typography/Photographic Fidelity (`NO_LOWPOLY_OR_OLD_FRACTAL`)*, *Neural/Shader/Video Pipelines*, and *Storyboard & Retention*).
- **[engine/antipattern_gate.py](engine/antipattern_gate.py)** — Pure-stdlib CLI & Python library scanning code/pipelines (`--scan-code`), StoryPackages + SRT/VTT captions (`--scan-story`), and rendered media via binary MP4 atom check + `ffprobe`/`ffmpeg` (`--scan-video`).
- **[engine/hook_and_intro_architect.py](engine/hook_and_intro_architect.py)** + **[graphics/cinema_motion_presets.json](graphics/cinema_motion_presets.json)** — Deterministic 0–5s intro & hook timeline generator across 6 cinema presets with damped spring physics, cubic-bezier keyframes, verified WCAG AAA contrast ratios, ACES Filmic optical targets, and 100% Zero-TTS procedural foley/riser/impact cues.
- **[graphics/Intro-Hook-Lab.html](graphics/Intro-Hook-Lab.html)** — 100% offline 60fps interactive Canvas + Web Audio studio previewing all 6 cinema hooks, broadcast 5% title-safe guides, ACES + 35mm micro-grain toggle, side-by-side **Compare Antipattern** mode, live 9-rule **Antipattern Inspector**, and 24fps keyframe JSON export.
- **[reports/workspace_antipattern_audit.json](reports/workspace_antipattern_audit.json)** — Real live audit findings caught across active workspace code, StoryPackages, captions, and MP4 telemetry, plus before/after verification of the zero-TTS upgrade to `render_showcase.py`.
- **[tests/test_creative_qa.py](tests/test_creative_qa.py)** — Comprehensive unit test suite validating all detectors, all 6 presets, `Intro-Hook-Lab.html` parity, upgraded `render_showcase.py`, and zero-finding sanitizer compliance.

## Quick Start

```bash
# Audit code pipelines, StoryPackages, captions, and MP4 renders
python3 engine/antipattern_gate.py \
  --scan-code path/to/pipeline \
  --scan-story path/to/story_outputs \
  --scan-video path/to/render.mp4 \
  --out reports/audit.json

# Generate a custom 0-5s cinema cold-open timeline JSON
python3 engine/hook_and_intro_architect.py \
  --style automotive_wet_asphalt_apex \
  --headline "FERRARI #51 VS CUP #24" \
  --metric-start 118 --metric-end 184 --metric-unit " MPH" \
  --fps 24 --out /tmp/hook_timeline.json

# Launch the offline 60fps Cinema Intro & Hook Lab
open graphics/Intro-Hook-Lab.html

# Run all unit tests & sanitizer checks
python3 -m unittest discover -s tests -v
```
