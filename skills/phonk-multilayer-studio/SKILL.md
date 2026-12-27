---
name: phonk-multilayer-studio
description: >-
  Produce, iterate, and QA procedural phonk music stems, 60-minute continuous
  films, Fernwater v2 nature scenes, Full Race broadcast HUD/minimap videos,
  crisp JP/EU/US license plates, and GLSL shader presets inside
  `<WORKSPACE>/teleion-phonk-cinema-studio/`. Use when working with
  `phonk_layers/`, `music_engine/`, `cinema/continuous/`, `race-broadcast/`,
  `racing/`, or `graphics-bible/`.
---

# Phonk Multi-Layer & Continuous Cinema Studio Skill

Operate the procedural music, Three.js/WebGL continuous filmmaking, race broadcast, and shader-math toolchain in `<WORKSPACE>/teleion-phonk-cinema-studio/` safely without exhausting local disk space.

- **Repository:** `https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio`

## Verified Module Map (`<WORKSPACE>/teleion-phonk-cinema-studio/`)

1. **5-Stem Phonk Music Layers & Reference Matching:**
   - `phonk_layers/` — `engine.py`, `metrics.py`, `mutate.py`, `Open.html`, `out/stems/` (`808_sub`, `cowbell_lead`, `drums`, `vocal_chop`, `fx_glue`) + `out/mutation_report.json` for iterative spectral/onset/MFCC similarity matching against reference tracks.
   - `music_engine/` — `phonk_layers.py`, `analyze_reference.py`, `presets.json`, `render_music_hour.py` (`drift_phonk`, `night_chillstep`, `rain_lofi`, reference-mirrored mixes).
   - Always normalize final masters to **`-14 dB integrated LUFS` and `<= -1 dB True Peak`** for YouTube/Spotify compliance.
2. **Crisp Embossed License Plate Generator (JP / EU / US):**
   - `cinema/continuous/{plate.js,plate_gen.js,proof_plate.py,proof_plate_gen.py,verify_plates.py}` and `cinema/car.js`.
   - Always run `verify_plates.py` / `proof_plate_gen.py` to inspect close-up typography, bolt geometry, normal/roughness embossing, and anisotropic mipmapping before long drive renders.
3. **Fernwater 2.0 Continuous Nature Engine (`23-29 FPS` WebGL2):**
   - `cinema/continuous/{brook_v2.js,glen_v2.js,fernwater_v2_fx.js,fernwater-v2.html,proof_fernwater_v2.py,render_fernwater_v2_hour.py}`.
   - Supports vertex-shader wind gusts, swaying ferns/foliage, bioluminescent glow particles, animated refractive swimming fish, and multi-phase day/dusk/night/dawn lighting cycles.
4. **Full Race Broadcast & Interactive Race Studio (`Daytona` / `Monza` / `Spa`):**
   - `race-broadcast/{race_engine.js,race_commentary.py,build_race_broadcast.py}` — multi-car racing with dry/rain physics, live broadcast HUD (speed/RPM/gear/lap/gap), animated track minimap, and commentary audio.
   - `racing/{race_engine.js,race_audio.py,race_studio.html,render_race_proof.py,render_race_hour.py,serve_race_studio.py}` — interactive preview & proof/hour renderer (`renders/race_telemetry.json`).
5. **112-Entry Graphics, VFX & Shader Math Formula Bible:**
   - `docs/VFX_SHADER_MATH_BIBLE_100.md`, `GRAPHICS_SHADER_MATH_COMPENDIUM_120.{md,json}`, and `graphics-bible/{build_bible.py,verify_bible.py,GRAPHICS_SHADER_MATH_BIBLE.md,index.html}`.

## Mandatory Disk-Space & Backup Guardrails

- **Always check `df -h /` BEFORE launching any 60-minute native render** (`Rain Glass` = 2.61 GB, `Willow Run` = 2.05 GB). Prototype 30-180s proof slices first (`proof_fernwater_v2.py`, `render_race_proof.py`) before full 1-hour exports.
- **Finished Hour Editions** live in `$HOME/Movies/Night Relay/Hour Editions/` (hardlinked from `cinema/continuous/releases/`). Archive >500 MB exports to Google Drive via copy-only `rclone copyto --checksum` (never auto-delete local copies).
- **YouTube AI Disclosure:** Check `Credits.html` before uploading and declare **Yes** in YouTube Studio's *Altered or synthetic content* field whenever AI-generated music or voice is the main focus.

## Standard Commands

```bash
cd "$HOME/projects/phonk-studio"
df -h /   # Mandatory pre-flight disk check!

# 1. Verify 5-stem phonk mutation engine & shader bible
python3 phonk_layers/mutate.py
python3 graphics-bible/verify_bible.py

# 2. Render fast proof stills/clips before 1-hour exports
python3 cinema/continuous/verify_plates.py
python3 cinema/continuous/proof_fernwater_v2.py
python3 racing/render_race_proof.py
```
