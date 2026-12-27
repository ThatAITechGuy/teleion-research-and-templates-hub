# Cinema Quality Standard & Avoidable Creative Antipatterns Specification

**Version:** 1.0  
**Scope:** Video rendering pipelines, procedural audio & voice mixes, neural scenes, WebGL/GLSL shaders, motion graphics, and StoryPackage / storyboard harnesses.  
**Enforcement:** Automated via `engine/antipattern_gate.py` (`BLOCK` fails CI/delivery gates; `WARN` requires explicit creative review).

---

## Core Craft Mandate

Every frame, transient, and caption must feel intentional, tactile, and broadcast-ready:

1. **Zero Robotic TTS:** Never ship OS speech synthesis (`say`, `espeak`, `pyttsx3`, `gTTS`, `SAPI`) in a finished film or broadcast render. When real human narration is unavailable, lean into **diegetic soundscapes + procedural foley/music + kinetic typography** or **verified public-domain archival audio**.
2. **Frame-0 Visual Authority (`0.0–5.0s`):** Viewers decide in under 2 seconds — often with sound muted. Open with motion, contrast, and an immediate visual question rather than black fades, logos, or throat-clearing prose.
3. **Optical & Typographic Discipline:** Uniform `1:1` glyph proportions, spring/`easeOutExpo` physics, ACES Filmic tone mapping, broadcast `5%` title-safe margins, tabular numerals for live telemetry, and WCAG `>= 4.5:1` contrast backed by clean scrims.
4. **Source-Verified, Leak-Free Pipelines:** Every quantitative claim links to a primary source, every MP4 ships `yuv420p` + `-movflags +faststart`, and zero secrets, PII, or machine-local home paths enter outputs.

---

## The 0–5 Second Cinema Hook Blueprint

Every opening sequence MUST follow this 3-phase cadence (automated presets in `graphics/cinema_motion_presets.json` and `engine/hook_and_intro_architect.py`):

| Phase | Window | Objective | Motion & Audio Rule |
|---|---|---|---|
| **1. Frame-0 Pattern Interrupt** | `0.00s – 1.20s` | Immediate luminance, spatial depth, and visual anomaly or high-velocity motion. | Fade-in `<= 0.35s` (or hard cold cut). Frame-0 acoustic anchor (`sub-drop`, engine bark, hydrophone pulse, or shutter click). |
| **2. Visual Question / Data Tension** | `1.20s – 2.80s` | Lock viewer curiosity with a crisp metric delta, rival contrast, or calibrated scale drop. | Spring / `easeOutExpo` entrance (`240–380 ms`). Tabular live counter + 3–7 word headline readable muted on mobile. |
| **3. Escalation / Payoff Promise** | `2.80s – 5.00s` | Bridge into Beat 2 with rising harmonic/foley tension and a persistent visual motif. | Camera push/wipe or timeline vector seamlessly handing off to Beat 2 without resetting to black. |

### Four Canonical Hook Archetypes

1. **Split-Screen Contrast** — Side-by-side or diagonal razor comparison (`Before vs. After`, `Control vs. Anomaly`, `Rival A vs. Rival B`).
2. **Orbital-to-Ground Scale Plunge** — Macro geographic/orbital frame locking coordinates and plunging cleanly to ground-level evidence.
3. **Live Anomaly Spike** — Oscilloscope, telemetry sparkline, or counter surging past a visual threshold line in real time.
4. **Before -> After Transformation** — Instant 0.8s flash of the end-state payoff, wiping back to the origin state to answer *"How did we get here?"*

---

## 31 Avoidable Antipatterns Catalog

Each antipattern specifies **What NEVER To Do**, **What To Do Instead**, and its **Automated Gate Check** (`engine/antipattern_gate.py`).

---

### Domain A — Audio & Voice (Zero Bad TTS)

#### `AP-A01` `[BLOCK]` — Robotic OS / Legacy TTS Voiceover
- **What NEVER To Do:** Shelling out to macOS `say`, `espeak`, `espeak-ng`, `flite`, `festival`, or calling `pyttsx3`, `gTTS`, `SAPI.SpVoice`, `System.Speech`, or headless `window.speechSynthesis.speak()` to generate narration or commentary.
- **Why It Fails:** Flat prosody, metallic formant artifacts, and synthetic cadence immediately signal low-effort spam and destroy cinematic immersion.
- **What To Do Instead:** Choose one of three authentic audio tiers:
  1. **Diegetic Sound + Procedural Foley/Music + Kinetic Typography** (e.g., Ferrari/NASCAR V8 engine chorus + wet asphalt spray + 144 BPM Drift Phonk + crisp broadcast lower-thirds).
  2. **Real Public-Domain Archival Audio** (NASA Apollo/ISS mission comms, FAA TRACON ATC captures, NOAA hydrophones, Library of Congress / LibriVox human recordings).
  3. **Real Human Narration WAV** ingested via `--audio-mode human-wav --narration-wav <voice.wav>`, EQ'd (`highpass 120–130 Hz`, gentle `2.8 kHz` presence lift), compressed (`3.5:1`), and mastered to `-14 LUFS` (web/short-form) or `-16 LUFS` (broadcast documentary).
- **Automated Check:** `AUDIO_ROBOTIC_TTS` (code/pipeline scanner) & `STORY_TTS_AUDIO_DEPENDENCY` (story scanner).

#### `AP-A02` `[BLOCK]` — Clipped Audio & Inter-Sample Peaks (`> -1.0 dBTP`)
- **What NEVER To Do:** Summing stems (`vox + engines + music`) and applying hard `np.clip(mix, -1, 1)` without headroom or a true-peak limiter, causing audible digital harshness and streaming codec distortion.
- **What To Do Instead:** Soft-saturate gently (`np.tanh` or bus glue compressor), apply `alimiter=limit=-1dB` (linear ceiling `<= 0.891`), and normalize integrated loudness to `-14 LUFS` (`±1 LU`) with `LRA 6–11 LU`.
- **Automated Check:** `MEDIA_AUDIO_CLIPPING` (`ffprobe` + `volumedetect` peak check `max_volume > -0.8 dB`).

#### `AP-A03` `[BLOCK]` — Dead First-3-Second Silence
- **What NEVER To Do:** Leaving `0.0–3.0s` silent (or `<-45 dBFS`) while waiting for a slow fade-in or delayed narrator cue.
- **What To Do Instead:** Plant a diegetic or musical transient within `0.0–0.35s` (room tone, sub-drop, mechanical click, rain wash, or musical downbeat) and keep audio fade-in `<= 0.35s`.
- **Automated Check:** `MEDIA_DEAD_OPENING_AUDIO` (first-2.5s audio RMS check) & `INTRO_SLOW_FADE_IN`.

#### `AP-A04` `[WARN]` — Un-Ducked Music vs. Speech Frequency Clash
- **What NEVER To Do:** Running full-volume synths, cowbells, or broadband engine roar underneath human speech at identical loudness in the `1.2–4.0 kHz` intelligibility band.
- **What To Do Instead:** Apply envelope-following sidechain ducking (`-5 to -8 dB` on music, `-3 dB` on diegetic ambience, `10–20 ms` attack / `180–250 ms` release) plus a gentle dynamic bell dip at `2.5–3.2 kHz`.
- **Automated Check:** `AUDIO_UNDUCKED_VOICE_MIX` (inspects narration mix pipelines for envelope/sidechain ducking when voice tracks are mixed).

#### `AP-A05` `[WARN]` — Phase-Cancelled Wide Sub-Bass (`< 120 Hz`)
- **What NEVER To Do:** Applying stereo chorus, Haas delay, or wide random stereo noise to frequencies below `120 Hz`, causing thin playback or complete cancellation on phone speakers.
- **What To Do Instead:** Mono-sum all energy below `120 Hz` (`L/R correlation >= 0.85`) and reserve stereo imaging for mid/high textures, panning effects, and foley.
- **Automated Check:** `AUDIO_MONO_SUB_CHECK` (verified in audio synthesis suites & media stereo checks).

#### `AP-A06` `[WARN]` — Audio-Only Narrative Dependency
- **What NEVER To Do:** Burying the sole hook or statistic inside spoken dialogue while the frame displays an unlabeled scenic shot (`on_screen_text: []`).
- **What To Do Instead:** Make the opening 5 seconds 100% legible on silent autoplay via concise kinetic callouts (3–7 words + tabular metric) that complement — rather than duplicate — the audio track.
- **Automated Check:** `STORY_MISSING_SILENT_AUTOPLAY_TEXT`.

---

### Domain B — Intros & First-3-Second Hooks

#### `AP-B01` `[BLOCK]` — Slow Fade-From-Black (`> 0.4s`)
- **What NEVER To Do:** Opening on black frames (`mean_luma < 12`) or ramping opacity linearly over `0.7s–2.0s` (`Math.min(1, t / 0.7)` or FFmpeg `fade=t=in:d=1.5`).
- **What To Do Instead:** Open with a hard visual cut or crisp `0.20–0.35s` exposure reveal where primary motion and key visual contrast are legible by `t = 0.15s`.
- **Automated Check:** `INTRO_SLOW_FADE_IN` (code scanner) & `MEDIA_BLACK_OPENING` (`ffmpeg signalstats` first-0.5s luminance check).

#### `AP-B02` `[BLOCK]` — Static Logo Bumpers & Slow Opening Title Cards
- **What NEVER To Do:** Spending the first `4.0–7.5s` on a centered static title card, channel logo spin, or slow-moving beat 1 (`duration > 3.5s`).
- **What To Do Instead:** Keep Shot 1 (`Hook`) tightly paced at `1.8–3.5s` (or decompose a 5s cold open into explicit `0–1.2s` Interrupt + `1.2–2.8s` Tension + `2.8–5.0s` Payoff phases). Put brand marks in a subtle `<= 1.2s` end-tag or discreet corner bug.
- **Automated Check:** `STORY_SLOW_HOOK_OPENING` (blocks Beat 1 `duration > 3.5s` without sub-phase cuts).

#### `AP-B03` `[BLOCK]` — Throat-Clearing Intro Phrases
- **What NEVER To Do:** Starting scripts, headlines, or hooks with *"In this video we will..."*, *"Welcome to..."*, *"Today we're going to..."*, *"Hey guys..."*, *"Before entering on the subject..."*, *"We will now discuss..."*, or *"Let's dive right in."*
- **What To Do Instead:** Start on the sharpest concrete fact, anomaly, or visual tension: *"Lake Mead just dropped to 27% — its lowest shoreline since 1937."*
- **Automated Check:** `STORY_THROAT_CLEARING_INTRO` & `SCRIPT_THROAT_CLEARING_PHRASE`.

#### `AP-B04` `[WARN]` — Muted-Autoplay Illegibility
- **What NEVER To Do:** Rendering 14–18px captions on 1080p frames or omitting on-screen hook badges during `0.0–3.0s`.
- **What To Do Instead:** Display primary hook typography at `>= 54px` (`5%` of frame height) on 1080p, max 7 words per visual beat, high contrast (`>= 7:1`), anchored cleanly inside title-safe bounds.
- **Automated Check:** `STORY_MISSING_SILENT_AUTOPLAY_TEXT` & `Intro-Hook-Lab.html` live inspector.

#### `AP-B05` `[WARN]` — Non-Distinct / Copy-Pasted Hook Variants
- **What NEVER To Do:** Emitting 3 hook entries in `story.json` that share the exact same sentence under different labels (or fewer than 3 distinct hook angles).
- **What To Do Instead:** Generate 3 genuinely distinct hooks spanning different archetypes (e.g., *Quantitative Shock*, *Split-Screen Contrast*, *Orbital-to-Ground Plunge*), verified via uniqueness checks.
- **Automated Check:** `STORY_DUPLICATE_OR_MISSING_HOOKS`.

#### `AP-B06` `[WARN]` — Disconnected Hook / Unpaid Setup
- **What NEVER To Do:** Flashing dramatic clickbait telemetry in `0–3s` and resetting completely to an unrelated static layout at `t = 5s`.
- **What To Do Instead:** Carry one continuous design token (accent stripe, live coordinate, or camera motion vector) cleanly from `2.8–5.0s` into Beat 2.
- **Automated Check:** `hook_and_intro_architect.py` handoff contract (`payoff_handoff` metadata).

---

### Domain C — Graphics, Typography & Motion

#### `AP-C01` `[BLOCK]` — Stretched Canvas or CSS Typography (`scale(1, 1.3+)`)
- **What NEVER To Do:** Applying non-uniform transforms (`ctx.scale(1, 1.35)`, `transform: scaleX(1.4)`, `scaleY(1.3)`) to fake tall/wide display type.
- **Why It Fails:** Warps horizontal vs. vertical stroke weights, destroying letterform geometry and immediately screaming amateur graphic overlays.
- **What To Do Instead:** Choose an authentic condensed/extended typeface or variable font width axis, and always transform text uniformly (`scale(s, s)`).
- **Automated Check:** `GRAPHICS_STRETCHED_TEXT`.

#### `AP-C02` `[WARN]` — Linear Un-Eased Motion & Robotic Pans
- **What NEVER To Do:** Animating slides, lower-thirds, bars, or camera pushes with `linear` CSS timing or raw `lerp(a, b, progress)` from start to stop.
- **What To Do Instead:** Use critically damped springs (`stiffness: 220–320, damping: 24–30`) for UI/typography entrances and asymmetric Bezier curves (`easeOutExpo: [0.16, 1, 0.3, 1]` for enters, `easeInOutQuart: [0.76, 0, 0.24, 1]` for camera moves).
- **Automated Check:** `MOTION_LINEAR_EASING`.

#### `AP-C03` `[BLOCK]` — Sub-4.5:1 Contrast & Unmasked Background Bleed
- **What NEVER To Do:** Floating thin white/pastel typography directly over high-frequency foliage, sunlit clouds, wet reflections, or bright footage with zero scrim.
- **What To Do Instead:** Place a graduated dark scrim (`rgba(6, 10, 18, 0.74)`) or frosted glass card with `1px` crisp hairline border behind every text cluster, guaranteeing WCAG `>= 4.5:1` for body/subheads and `>= 7.0:1` for headlines.
- **Automated Check:** `GRAPHICS_LOW_CONTRAST` (automated WCAG relative-luminance contrast calculator in `hook_and_intro_architect.py` & `Intro-Hook-Lab.html`).

#### `AP-C04` `[WARN]` — Default Raw Boxes, Proportional Jitter & HUD Overcrowding
- **What NEVER To Do:** Stacking `> 3` simultaneous HUD panels per frame, rendering raw `Arial`/`monospace` black rectangles outside safe margins, or animating counters with proportional fonts so digits jitter horizontally every frame.
- **What To Do Instead:** Enforce `<= 3` HUD clusters per view, broadcast **Title-Safe (`5%`)** and **Action-Safe (`3.5%`)** margins, strict `font-variant-numeric: tabular-nums` on every numeric readout, and clear typographic hierarchy (`display / eyebrow / tabular telemetry`).
- **Automated Check:** `GRAPHICS_HUD_CLUTTER` & `GRAPHICS_SAFE_AREA_VIOLATION` (enforced in presets + live Inspector).

#### `AP-C05` `[WARN]` — Missing ACES Filmic Tone Mapping & Clipped Shader Highlights
- **What NEVER To Do:** Rendering HDR WebGL/Three.js scenes with `NoToneMapping` or outputting raw unclamped `rgb > 1.0`, resulting in harsh pastel/white-clipped highlights and plastic CGI look.
- **What To Do Instead:** Enable `THREE.ACESFilmicToneMapping` (exposure `1.0–1.2`) or an explicit ACES RRT/ODT GLSL fit, paired with restrained procedural film grain (`1.5–3%` luminance) and gentle highlight halation (`opacity <= 0.14`).
- **Automated Check:** `SHADER_MISSING_ACES_TONEMAPPING`.

#### `AP-C06` `[WARN]` — Unsharp-Mask Halos / Ringing & Heavy Fake Vignettes
- **What NEVER To Do:** Cranking FFmpeg `unsharp=5:5:2.5` (creating bright halo outlines around text/edges) or slapping a `0.55–0.80` black oval vignette across corners to simulate "cinema."
- **What To Do Instead:** Keep optical vignette falloff subtle (`<= 0.25` corner attenuation), create true depth via 3-plane parallax (`BG 0.2x / Mid 0.6x / FG 1.0x`), and preserve clean natural edge roll-off.
- **Automated Check:** `GRAPHICS_HEAVY_VIGNETTE_OR_UNSHARP`.

#### `AP-C07` `[BLOCK]` — `NO_LOWPOLY_OR_OLD_FRACTAL` (Low-Poly Facets, Wireframe Retro-Grids & Rainbow Fractals)
- **What NEVER To Do:** Defaulting to low-poly faceted meshes (`flatShading: true`), neon wireframe/retro-grid triangles (`wireframe: true`), low-segment primitive spheres/cones/cylinders (`< 16` segments, e.g. `SphereGeometry(1, 8, 6)` or unsubdivided `IcosahedronGeometry`), or old-school Mandelbrot / Perlin-rainbow / un-toned plasma fractal visuals unless explicitly requested by the user.
- **Why It Fails:** Faceted primitives and 1990s plasma fractals look synthetic and dated, immediately breaking photographic plausibility and editorial authority.
- **What To Do Instead:** Default every visual pipeline to **ultra-realistic photographic cinema fidelity** — scanned 4K PBR textures (albedo/roughness/normal/displacement), smooth vertex normals (`>= 32–64` radial segments on curved primitives), physically plausible area/IBL lighting with `ACESFilmicToneMapping`, real public-domain government or photogrammetry plates (USGS 3DEP, NASA Landsat, calibrated captures), targeting perceptual quality **`SSIM >= 0.96`** and **`PSNR >= 34 dB`**.
- **Automated Check:** `NO_LOWPOLY_OR_OLD_FRACTAL` (flags `flatShading: true`, `wireframe: true`, low-segment primitives `< 16` segments, and un-toned Mandelbrot/Perlin-rainbow/plasma shaders).

---

### Domain D — Neural Scene, Shader & Video Pipeline Antipatterns

#### `AP-D01` `[BLOCK]` — Black Frames (`YAVG < 12`) & Uninitialized Shader Frame 0
- **What NEVER To Do:** Capturing Frame 0 before WebGL shaders/textures/HDRIs finish compiling, or allowing dropped/black frames (`mean_luma < 12`) at clip start or mid-timeline.
- **What To Do Instead:** Await full asset hydration + render 1 warm-up frame offscreen before recording frame 0, then verify opening luma (`YAVG >= 18`) with FFmpeg `signalstats`.
- **Automated Check:** `MEDIA_BLACK_OPENING`.

#### `AP-D02` `[BLOCK]` — Missing `-movflags +faststart` or Incompatible Pixel Format
- **What NEVER To Do:** Shipping MP4 files with `moov` atom at the end of the file (stalling web playback) or encoding in `yuv444p`/`rgb24` (breaking Safari, QuickTime, iOS, and social uploaders).
- **What To Do Instead:** Always encode delivery MP4s with `-pix_fmt yuv420p -color_range tv -movflags +faststart` and validate `moov < mdat` byte offset.
- **Automated Check:** `PIPELINE_MISSING_FASTSTART`, `PIPELINE_MISSING_YUV420P`, & `MEDIA_FASTSTART_MISSING` / `MEDIA_NON_YUV420P`.

#### `AP-D03` `[BLOCK]` — Aspect-Ratio Stretching & Non-Square Pixel Distortion
- **What NEVER To Do:** Scaling a `16:9` render directly into `9:16` or `4:3` containers without responsive reframing or cropping (`SAR != 1:1`, `DAR` mismatch).
- **What To Do Instead:** Render natively at target aspect (`1920x1080`, `1080x1920`, or `1080x1080`) with layout-aware safe zones and `SAR 1:1`.
- **Automated Check:** `MEDIA_ASPECT_DISTORTION` (`ffprobe` SAR/DAR verification).

#### `AP-D04` `[WARN]` — Per-Frame Unanchored Mask / Segmentation Shimmer
- **What NEVER To Do:** Thresholding depth/segmentation masks independently on every frame in neural look transfer, causing boiling silhouette edges and strobe flicker.
- **What To Do Instead:** Anchor masks in UV/canonical surface space or apply exponential temporal smoothing (`alpha = 0.25`) + edge-preserving bilateral feathering.
- **Automated Check:** `NEURAL_TEMPORAL_ANCHOR_CHECK` (flags per-frame raw hard mask thresholds without smoothing/UV stabilization hooks).

#### `AP-D05` `[BLOCK]` — Leaky Unshuffled / Adjacent-Frame Train/Test Splits
- **What NEVER To Do:** Randomly splitting consecutive 30fps frames (`frame t` in train, `frame t+1` in test) when training neural appearance or motion MLPs, producing fake near-zero validation error that collapses on novel views.
- **What To Do Instead:** Use contiguous temporal block splits with a `>= 1.0s` guard band or hold out entire camera/take trajectories.
- **Automated Check:** `NEURAL_SPLIT_LEAKAGE_RISK` (flags random per-frame splits on sequential frame indices without sequence/block grouping).

#### `AP-D06` `[BLOCK]` — Unverified 404 Sources, Duplicate APFS Uploads & Local Path/Secret Leaks
- **What NEVER To Do:** Citing unverified/404 URLs, uploading duplicate multi-GB APFS renders without content-hash deduplication, committing binary media into code repos, or leaking `/Users/<name>/` paths or API keys.
- **What To Do Instead:** Hash-deduplicate uploads (`SHA-256` manifest), keep code repositories `< 5 MB`, verify HTTP `200` on external references, and gate every release with `sanitizer.py --strict-paths` (`0 findings`).
- **Automated Check:** `STORY_LOCAL_PATH_LEAK` + external `sanitizer.py --strict-paths` gate.

---

### Domain E — Storyboard & Retention Antipatterns

#### `AP-E01` `[BLOCK]` — Static Shot Holds `> 6.5s` Without Visual Progression
- **What NEVER To Do:** Holding a single static SVG card, diagram, or locked frame for `7.0–10.0s` with no camera move, callout progression, or data animation.
- **What To Do Instead:** Keep individual beats at `3.0–6.0s` (hook `<= 3.5s`), or insert explicit mid-beat motion/data cues every `<= 3.5s`.
- **Automated Check:** `STORY_STATIC_HOLD_TOO_LONG`.

#### `AP-E02` `[WARN]` — Captions Exceeding `165 WPM` or `> 2` Lines
- **What NEVER To Do:** Packing 3–4 wrapped subtitle lines onto the lower third or writing `170–210 WPM` voiceover walls that viewers cannot read while processing visuals.
- **What To Do Instead:** Cap narration/caption pacing at `135–165 WPM`, strictly `<= 2` lines per SRT/VTT cue, `<= 42` characters per line, split at natural phrase boundaries.
- **Automated Check:** `STORY_CAPTION_WPM_HIGH` & `CAPTION_TOO_MANY_LINES`.

#### `AP-E03` `[BLOCK]` — Unbacked Claims Without Primary Citations
- **What NEVER To Do:** Shipping documentary, news, or engineering explainers with empty `verified_facts` or beats lacking `source_attribution`.
- **What To Do Instead:** Bind every number, date, and quote to a verifiable primary publication, commit hash, or public dataset record.
- **Automated Check:** `STORY_UNBACKED_CLAIMS`.

#### `AP-E04` `[WARN]` — Flat or Monotonically Decaying Tension Curve
- **What NEVER To Do:** Letting story tension peak at `0.45` in Beat 1 and decay downhill (`0.45 -> 0.38 -> 0.32 -> 0.28`) through the climax, or keeping tension flat (`range < 0.12`).
- **What To Do Instead:** Build an intentional escalation curve: Hook (`0.68–0.75`) -> Context (`0.52–0.62`) -> Evidence Escalation (`0.78–0.85`) -> Climax Peak (`0.88–0.95`) -> Resolution (`0.42–0.50`).
- **Automated Check:** `STORY_FLAT_OR_DECAYING_TENSION`.

#### `AP-E05` `[WARN]` — Verbatim Repeated Narration Across Distinct Beats
- **What NEVER To Do:** Re-using the identical sentence (or boilerplate copyright disclaimer) as the narration across multiple beats.
- **What To Do Instead:** Ensure every beat advances the argument with fresh verified evidence or a direct primary quote; move rights boilerplate to the closing provenance slate.
- **Automated Check:** `STORY_REPEATED_BEAT_NARRATION`.

#### `AP-E06` `[BLOCK]` — Machine-Local Paths in Story Metadata or Credits
- **What NEVER To Do:** Embedding `/Users/<username>/...` inside `source_ref`, `source_attribution`, or lower-third captions.
- **What To Do Instead:** Normalize references to canonical public URLs, DOI/archive IDs, or repository-relative paths before exporting StoryPackages.
- **Automated Check:** `STORY_LOCAL_PATH_LEAK`.

---

## Quick Verification Commands

```bash
# 1. Scan code/render pipelines, story packages, and rendered MP4s in one pass
python3 engine/antipattern_gate.py \
  --scan-code path/to/pipeline \
  --scan-story path/to/story_outputs \
  --scan-video path/to/render.mp4 \
  --out reports/audit.json

# 2. Generate a cinema-grade 0-5s intro & hook keyframe timeline JSON
python3 engine/hook_and_intro_architect.py \
  --style telemetry_anomaly_spike \
  --headline "LAKE MEAD HITS 27%" \
  --metric "27.0%" \
  --subhead "LOWEST LEVEL SINCE APRIL 1937 · LANDSAT 8" \
  --out /tmp/hook_timeline.json

# 3. Preview all 6 presets interactively with Web Audio procedural SFX
open graphics/Intro-Hook-Lab.html
```
