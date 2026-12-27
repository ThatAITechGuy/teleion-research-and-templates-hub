# Creative Video-as-Code & Phonk Production Playbook

Distilled production architecture, hard-won technical lessons, viral creative formulas (from Dec 2026 visual intelligence), and a ready-to-render bank of punchy 3-5 word Phonk video hooks drawn directly from Taylor's real systems and learnings.

---

## 1. Unified Inventory of Taylor's Local Creative & Video Engines

| Engine / Repo | Location | Core Capability | Proven Metric / Production Rule |
| --- | --- | --- | --- |
| **ZCode `vidkit` + `arena_compare`** | `/Users/taylor/.zcode/workspace/859119fb-7413-498c-b812-8b479fa91f01/` | 2x supersampled Pillow -> raw RGB pipe -> `ffmpeg` H.264; IK stick-figure animation (`render.py`, `story.py` 36s `"STICKS"`), spinning 3D-style gem (`diamond.py`), synthesized WAV beats/SFX, and 2-4 side-by-side AI Arena comparison videos (`arena_compare.py`) | **~25 fps** output throughput on Apple Silicon; zero API cost; automatic fallback to `/opt/homebrew/bin/ffprobe` |
| **Baltor `video-lab`** | `/Users/taylor/projects/baltor/video-lab/` | Storyboard JSON -> deterministic landscape (1920x1080) & vertical (1080x1920) MP4s with macOS `say` narration, burned captions + SRT, contact sheets, and scene-to-claim honesty mapping | **146 / 146** automated QA verification checks passed; zero hard-coded renderer copy; honest count boundaries |
| **Motion Lab (`11-07`, `11-08-studio`)** | `/Users/taylor/projects/motion-lab-2026-11-08-studio/` | 27 engines surveyed, 10 exercised (`Explainroo`, `Coldtype`, `Movis`, `Papermotion`, `Canvas Commons`, `glissade`, `Blender`, `Godot AStar3D` + `Panda3D TinyDisplay`) | Separate **clean visual master** from audio/caption remuxing so caption edits never trigger expensive 3D re-renders |
| **Teleion Social Batch (`11-09`)** | `/Users/taylor/projects/teleion-social-batch-2026-11-09/` | 4 vertical series (`Light Studies`, `Motion Field Notes`, `Fabric Field Notes`, `Work into Workflow`): seven 60s episodes + seven separately authored 15s teasers + 6 carousels + 15 post drafts | **Hash-gated QA before packaging:** packager rejects any stale asset hash; frame decode, blank-frame, audio, and caption bounds all verified locally |
| **Lumen Arcade 3D (`11-06`)** | `/Users/taylor/projects/lumen-arcade-2026-11-06/` | Offline Three.js r180 WebGL engine (`Lumen3D.make`), 3 playable 3D browser games (`Beat Bounce`, `Marble Garden`, `Sky Courier`), interactive style/component explorer, and 3 rendered 60s WebGL films with synthesized WAV scores | Zero bundler/server/API needed; keep `.tools/` (222 MiB) out of builds and clear `muse-render` license check before public launch |
| **Muse V4/V5 + Prompt Pack Pilot** | `/Users/taylor/Documents/Codex/2026-12-20/` & `Knowledge Intake/02_Packages/` | Compliant social distribution SOPs (`C01-C19`, `T1-T4`), 6-image + 6-prompt inline packs (`Winter red`, `Studio light`), and Beehiiv newsletter drafts (`luxeprompting.com`, `ofwjobs.org`, `lotsofcompanies.com`) | Help-first zero-URL public comments; zero comment-to-DM gates; 4-slide value + 1-slide bare-domain CTA carousel funnel |

---

## 2. Hard-Won Technical Production Rules (Never Re-Learn These)

1. **Keep Storyboards / Scripts Strictly Separate From Renderers:** Follow `baltor/video-lab` and `teleion-social-batch`: store scene copy, durations, captions, claims, and variants in JSON so one renderer produces 10+ thematic angles without touching engine code.
2. **Render Clean Masters Once; Remux Captions & Audio Separately:** Proven in `motion-lab-2026-11-08-studio` (`The Night Collector`). Changing a hook line, swapping a Phonk track, or testing 3 caption styles (phrase vs active-word vs kinetic punchline) should take seconds via `ffmpeg`, never a fresh 3D render.
3. **Avoid Headless Browser / Heavy Blender Dependencies on MacBook Air:** Chrome/Electron/WebKit/Firefox headless captures and Godot Movie Maker repeatedly failed locally, and Blender consumed precious SSD space. Use CPU-deterministic pipelines (`Pillow` -> `ffmpeg`, `Explainroo` CPU Canvas, `Panda3D TinyDisplay`, bespoke C++ micro-renderers like Screenshot `#21`, and **`Bndrwe/bob`** from Screenshot `#37` - a single 1.22 MB MIT binary running `189x` faster than Blender for AI agents).
4. **Use 3D Primitive Previs to Control Generative Video:** Screenshot `#34` (`Tesseract` + `Seedance 2.5`: `"Stop burning generations on shots that miss"`) shows how Taylor's code-generated 3D blockouts (`vidkit` / `bob` / `Three.js`) can serve as deterministic camera + lighting previs for photorealistic AI video passes whenever realistic footage is needed.
5. **Lock Audio Beats to Visual Events Programmatically:** Screenshot `#21` (`"every stitch plucks a string, right on time"`) and `vidkit/render.py` prove that deterministic beat-locked motion (camera punch, particle flash, text swap, or stick-figure step landed on exact BPM frames) creates hypnotic loop retention.
6. **Add Diegetic Camera Overlays & High-Contrast Framing:** Screenshot `#30` (Opus 5.6 tornado dashcam: `0 MPH`, timestamp, wet windshield glass) and `#09` (4.4M-view dark stick-figure contrast bars) show that simple HUD overlays, grain, or crisp dark-mode contrast dramatically increase perceived craft.
7. **Always Run Automated Decode + Contact-Sheet QA Before Publishing:** Follow `video-lab/src/verify.py` and `teleion-social-batch/workflow/runner.py`: check duration equality, zero blank frames, non-silent audio RMS, caption fit, and inspect a 1-image contact sheet (`story.py --sheet`) before posting.
8. **Author 15-Second Hooks Independently From 60-Second Cuts:** Never just trim the first 15 seconds of a 60s video. Author a dedicated vertical punch-cut (`--teaser`) with an immediate visual contrast in Frame 1 (0.0s - 1.5s).

---

## 3. Five High-ROI Content Formats Ready to Execute (Validated by Dec 2026 Screenshots)

### Format 1: Phonk Stick-Figure / Visual-Metaphor Contrast Shorts (9:16, 7-15s)
- **Proof:** Screenshot `#09` (`Habib Ullah`) - brand-new account hit **4.4M views on Day 1** with dark-background minimalist stick figures climbing bar-chart stairs (`MONEY` vs `HARD WORK`, `DISCIPLINE` vs `DISTRACTION`).
- **Taylor's Stack:** `zcode_vidkit` (`vidkit.py`, `render.py`, `story.py`, `diamond.py`) + `Bndrwe/bob` for crisp 3D blocks + beat-synced Phonk audio + 3-5 word kinetic captions.
- **Loop Trick:** End the final frame visually matching Frame 1 with a bass drop reset so viewers replay 2x before realizing it looped.

### Format 2: Model-vs-Model AI Arena Coding & Render Showdowns (16:9 or 9:16, 15-30s)
- **Proof:** Screenshot `#02` (`"GPT vs Claude vs Gemini in open water"`), `#21` (`"No camera. No Blender. No AI video generator."`), `#30` (`Opus 5.6` dashcam tornado).
- **Taylor's Stack:** `zcode_vidkit/arena_compare.py` (2-4 synchronized cells, top shared prompt bar, model badges, ~25 fps render) comparing code-rendered shaders, `bob` 3D scenes, or Three.js physics demos.

### Format 3: Dark-Mode Procedural Science / AI / Systems Explainers (16:9, 19-20 min YouTube)
- **Proof:** Screenshot `#35` (`Beyond The Graph - Physics`: **monetized in just 23 videos**, 7.22K subs, 2-day cadence, 6K-13K views/video) + `#05` (20-min AI trade-craft documentary with `(2026 Data)` freshness stamp).
- **Taylor's Stack:** `baltor/video-lab` storyboard JSON + `motion-lab` Manim/Canvas/Pillow dark-mode glowing diagrams + `Bndrwe/bob` 3D schematics.
- **Thumbnail Formula:** Pitch-black canvas + 1 glowing geometric/physics visual + **2-4 word paradox text** (`"TIME STOPS?"`, `"IT GETS WIDER?"`, `"WEIGHTS LIE?"`, `"ZERO API COST"`).

### Format 4: 5-Slide Native Carousel & 2-Panel "Myth vs Reality" Funnels (FB / IG / X)
- **Proof:** Screenshots `#22-#26` (`@jiaoyingsummers` 4-value-slides + Slide 5 bare domain CTA), `#36` (`Default Finance` 2-panel anime myth/reality with 1 red stat + 1 red punchline), `#38` (`Half Baked` Reddit-card-over-Minecraft newsletter ad).
- **Taylor's Stack:** Automated Pillow/HTML slide generator driving compliant, zero-link-in-caption organic traffic to `LUXEPROMPTING.COM`, `OFWJOBS.ORG`, and `LOTSOFCOMPANIES.COM`, paired with `prompt-pack-pilot.md` 6-image inline prompt packs.

### Format 5: Browser-Instant Mini-Games + YouTube Playables Solo-Publisher Loop
- **Proof:** Screenshot `#08` (`@anulagarwal`: 6 AI games on YouTube Playables -> `$1,000+` + meta-devlog video), `#16` (`All We Carry`: `"Free, right in your browser"`), `#27` (`SF Laser Taxi` with 5 bots), `#31-#32` (`GPT-Ada` + 6-stage asset strip).
- **Taylor's Stack:** Graduate `lumen-arcade-2026-11-06` (`Beat Bounce`, `Marble Garden`, `Sky Courier`) after license clearance + spin up bot-filled browser arcade titles + document earnings/tech in vertical Arena/devlog Reels.

---

## 4. Phonk Video Edit Hook & Line Bank (3-5 Word Lines Distilled From Taylor's Learnings)

Designed specifically for **1080x1920 vertical Phonk edits** (120-145 BPM drift/cowbell Phonk, dark canvas, oversized centered white/red/cyan bold typography, 0.8s-1.6s per beat card). Every line is rooted directly in Taylor's actual engineering, ML, creator, and systems lessons.

### A. Signature Hero Hooks (Top 8 Ready-to-Render Openers)
1. **`NO CAMERA. PURE CODE.`** *(From Video-as-Code / Opus 5.6 C++ / `vidkit`)*
2. **`FREEZE WEIGHTS. FIX HARNESS.`** *(From OmniNode Kaggle finding: harness beats naive weight edits)*
3. **`BRAIN PLANS. HANDS EXECUTE.`** *(From `Astra Brain + Skydive Hands` checkpoint architecture)*
4. **`PROOF BEATS HYPE ALWAYS.`** *(From `baltor/video-lab` honesty boundary & matched random controls)*
5. **`VERIFY FIRST. NEVER GUESS.`** *(From `mac-drive-sync` MD5 verification & 146/146 QA checks)*
6. **`STOP BURNING BAD SHOTS.`** *(From 3D Previs -> `Seedance 2.5` & deterministic rendering)*
7. **`BUILD SYSTEMS. NOT SLOP.`** *(From durable queues, clean masters & 4-pillar architecture)*
8. **`ZERO COST. INFINITE RENDERS.`** *(From local Apple Silicon `vidkit` + `Bndrwe/bob` 1.22 MB engine)*

### B. Contrast Drop Pairs (Pre-Drop -> Bass Drop, Stick-Figure / Split-Screen Style)
Pair these with `vidkit/render.py` dark-mode split stairs, rising bars, or spinning `diamond.py` flashes:

| Pre-Drop Card (0.0s - 3.0s) | Bass Drop Card (3.0s - 6.0s) | Visual Pairing |
| --- | --- | --- |
| `PROMPTING RANDOMLY` | `ENGINEERING DETERMINISTIC PIPELINES` | Left chaotic static -> Right glowing grid (`video-lab`) |
| `BLENDER TAKES HOURS` | `ONE MEGABYTE RUNS 189X` | Slow progress bar -> Instant 3D wireframe explosion (`Bndrwe/bob`) |
| `HYPE CLAIMS SOLVED` | `RECEIPTS SHOW ZERO` | Red inflated bar collapses -> Bold `0` (`baltor/video-lab`) |
| `ONE AGENT GUESSES` | `FIVE HARNESSES VERIFY` | Single blinking cursor -> 5-node synchronized mesh |
| `LINK SPAM DIES` | `INLINE VALUE COMPOUNDS` | Blocked red X -> 6-frame glowing prompt gallery |
| `CHASE TEN-DOLLAR CLICKS` | `CLOSE FOUR TWENTY-FIVE-K` | Tiny scatter dots -> 4 towering monolith bars (`#04` math) |
| `TRUST SYNTHETIC SCORES` | `TEST ON SEALED DATA` | Smooth fake line breaks -> Hard steel checkpoint gate |
| `DELETE IN PANIC` | `HASH. VERIFY. RECLAIM.` | Red 95% disk warning -> Green verified vault lock |

### C. Rapid-Fire 4-Beat Sequence Scripts (12-Second Loops at 130 BPM)

**Edit 1 - "The Video-as-Code Flex" (`vidkit` / `Bndrwe/bob` visual)**
- Beat 1 (0.0s): `NO CAMERA. NO STUDIO.`
- Beat 2 (3.0s): `JUST PYTHON AND MATH.`
- Beat 3 (6.0s): `EVERY BEAT LOCKS FRAME.`
- Beat 4 (9.0s): `ZERO API. INFINITE SCALE.` -> *Hard loop back to Beat 1*

**Edit 2 - "The Autonomous Builder" (`Astra + Skydive` / Terminal visual)**
- Beat 1 (0.0s): `BRAIN PLANS THE MOVE.`
- Beat 2 (3.0s): `HANDS WORK THE SCREEN.`
- Beat 3 (6.0s): `STOP RULE GUARDS SEND.`
- Beat 4 (9.0s): `SHIP RECEIPTS. NOT PROMISES.` -> *Hard loop*

**Edit 3 - "The ML Scientist" (Dark-Mode Glowing Graph / Neuron visual)**
- Beat 1 (0.0s): `TEN THOUSAND REAL TRACES.`
- Beat 2 (3.0s): `FREEZE WEIGHTS. TUNE HARNESS.`
- Beat 3 (6.0s): `BEAT THE RANDOM CONTROL.`
- Beat 4 (9.0s): `OR REJECT THE EDIT.` -> *Hard loop*

**Edit 4 - "The Quiet Compounder" (`render.py` Stick-Figure Climbing Stairs)**
- Beat 1 (0.0s): `DISCIPLINE BUILDS THE ENGINE.`
- Beat 2 (3.0s): `DISTRACTION CHASES THE NOISE.`
- Beat 3 (6.0s): `ONE SYSTEM. DAILY REPS.`
- Beat 4 (9.0s): `WATCH THE COMPOUND HIT.` -> *Hard loop*

---

## 5. Immediate Next Production Sprint (7-Day Executable Queue)

1. **Test `Bndrwe/bob` locally** (1.22 MB MIT binary) and benchmark a 10-second dark-mode 1080x1920 render against `vidkit.py`.
2. **Render 4 Phonk Shorts** using `zcode_vidkit` (`render.py` + `diamond.py` + 4 scripts above) with clean masters separated from burned typography so hooks can be A/B swapped in seconds.
3. **Render 2 Arena Comparison Clips** via `arena_compare.py` comparing two code-generated 3D/shader prompts side-by-side.
4. **Build 1 Dark-Mode 20-Min Explainer Pilot** (`baltor/video-lab` storyboard JSON, paradox thumbnail like `"WEIGHTS LIE?"` or `"TIME STOPS?"`) following the `Beyond The Graph - Physics` blueprint.
5. **Fix `ofw_jobs_career_brief.md` domain bug** and generate one compliant **5-slide carousel** (`4` value slides + Slide 5 `LUXEPROMPTING.COM` / `OFWJOBS.ORG`) plus the 6-image inline prompt pack.
