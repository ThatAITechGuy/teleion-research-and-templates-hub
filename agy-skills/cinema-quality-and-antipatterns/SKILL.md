---
name: cinema-quality-and-antipatterns
description: >-
  Enforce cinema-grade craft standards across all video, audio, shader, neural
  scene, and storyboard pipelines: hard ban on robotic TTS (`say`/`espeak`/`pyttsx3`),
  hard ban on low-poly faceted meshes and old-school fractals (`NO_LOWPOLY_OR_OLD_FRACTAL`),
  Frame-0 0-5s visual hooks, photographic PBR + ACES Filmic graphics, and automated
  verification via `antipattern_gate.py`. Use before shipping any film, broadcast
  render, WebGL scene, procedural audio mix, or StoryPackage.
---

# Cinema Quality Gate & Avoidable Antipatterns Skill

Apply these non-negotiable standards to every video, shader, motion graphic, audio mix,
and StoryPackage created in future sessions. Reference spec:
`teleion-creative-qa/docs/CREATIVE_ANTIPATTERNS_AND_CRAFT_SPEC.md`.

## Non-Negotiable Rules

### 1. Zero Bad TTS Audio (`AP-A01`–`AP-A06`)
- **HARD BAN:** Never call macOS `say`, `espeak`, `espeak-ng`, `pyttsx3`, `gTTS`, `SAPI`, `flite`, `festival`, or `speechSynthesis.speak()` in rendered videos or broadcast mixes.
- **Approved Replacements:**
  1. **Diegetic Sound + Procedural Foley/Music + Kinetic Typography** (default path — e.g., `--audio-mode diegetic`).
  2. **Real Public-Domain Archival Audio** (NASA Apollo/ISS comms, FAA TRACON ATC, NOAA hydrophones, LibriVox human voice).
  3. **Real Human Narration WAV** (`--audio-mode human-wav --narration-wav <voice.wav>`) EQ'd (`highpass 130 Hz`), sidechain-ducked (`-5 to -8 dB` on music), mastered to **`-14 LUFS`** (short/web) or **`-16 LUFS`** (documentary) with true-peak **`<= -1.0 dBTP`** and mono-safe sub-bass (`< 120 Hz`, correlation `>= 0.85`).
- Never leave `0.0–3.0s` silent; plant an acoustic transient within `0.0–0.35s`.

### 2. Frame-0 Visual Hooks & 0–5s Cold Opens (`AP-B01`–`AP-B06`)
- **HARD BAN:** Fade-from-black `> 0.4s`, static logo bumpers, 5-second title cards, Beat 1 `> 3.5s`, or throat-clearing phrases (*"In this video..."*, *"Welcome to..."*, *"Today we will..."*, *"Hey guys..."*, *"Before entering on the subject..."*).
- **Required 0–5s Cadence** (use `engine/hook_and_intro_architect.py` + `graphics/cinema_motion_presets.json`):
  - `0.0–1.2s`: **Frame-0 Visual Pattern Interrupt** (immediate luminance `YAVG >= 22`, fade `<= 0.35s`, instant motion/contrast).
  - `1.2–2.8s`: **Crisp Visual Question / Data Tension** (tabular metric delta, split contrast, scale plunge, or anomaly breach — readable muted on mobile).
  - `2.8–5.0s`: **Escalation / Payoff Promise** (seamless motif handoff into Beat 2).

### 3. Photographic Cinema Fidelity & `NO_LOWPOLY_OR_OLD_FRACTAL` (`AP-C01`–`AP-C07`)
- **HARD BAN (`NO_LOWPOLY_OR_OLD_FRACTAL`):** Never default to low-poly faceted meshes (`flatShading: true`), `wireframe: true` / retro-grid neon triangles, low-segment spheres/cones/cylinders (`< 16` segments), or old-school Mandelbrot / Perlin-rainbow / un-toned plasma fractals unless explicitly requested by the user.
- **Default Visual Target:** Ultra-realistic photographic cinema fidelity — scanned 4K PBR textures, smooth normals (`>= 32` segments on curved geometry), physically plausible lighting with **`ACESFilmicToneMapping`**, real government/photogrammetry plates (USGS 3DEP, NASA Landsat, calibrated captures), targeting **`SSIM >= 0.96`** and **`PSNR >= 34 dB`**.
- **Typography & Motion:** Strict `1:1` uniform glyph scale (never `scale(1, 1.3+)`), critically damped springs or `easeOutExpo` (`cubic-bezier(0.16, 1, 0.3, 1)`), WCAG `>= 4.5:1` (`>= 7:1` headline) over protected scrims, `tabular-nums` on every live counter, `<= 3` HUD clusters, broadcast `5%` Title-Safe & `3.5%` Action-Safe margins, restrained vignette (`<= 0.25`), subtle micro-grain + halation, zero aggressive unsharp halos.

### 4. Pipeline, Storyboard & Retention Discipline (`AP-D01`–`AP-E06`)
- Always encode H.264 MP4s with `-pix_fmt yuv420p -color_range tv -movflags +faststart` and square pixels (`SAR 1:1`).
- Prevent neural mask shimmer (UV-space or temporal EMA anchoring) and temporal train/test leakage (contiguous block holdouts, never random adjacent-frame splits).
- Keep storyboard beats `<= 6.0s` (hook `<= 3.5s`), narration/captions `<= 165 WPM`, strictly `<= 2` lines per SRT/VTT cue, distinct 3x hook variants, primary source citations on every beat, and zero local home paths (`/Users/<name>/`).

## Mandatory Pre-Delivery Gate

Run `antipattern_gate.py` on every video pipeline, shader, StoryPackage, and rendered MP4 before declaring work done:

```bash
python3 teleion-creative-qa/engine/antipattern_gate.py \
  --scan-code <pipeline_or_shader_dir> \
  --scan-story <story_json_or_outputs_dir> \
  --scan-video <rendered_clip.mp4> \
  --out reports/creative_qa_audit.json
```

All `BLOCK` findings MUST be resolved (`exit 0`). Preview and tune 0–5s openings in `teleion-creative-qa/graphics/Intro-Hook-Lab.html`.
