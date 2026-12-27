# OmniLayer Studio

Standardized, JSON-parameterized multi-layer video editing, enhancement, and style-transfer engine supporting **Human Dance / Portrait Reels** (`human_pro`) and **Universal Non-Human Subjects** (`universal_depth` — 3D Spartans, dogs, animations, TikTok 3D shows, wildlife).

## Architecture Overview

```
Input Video (YouTube / Local / Google Drive) + Optional Audio Track (Phonk / Beats)
  │
  ├─► Audio Beat Engine (FFmpeg PCM → 35–170 Hz FFT Bass Envelope + Attack/Decay)
  │       └─► Drives per-frame beat_env ∈ [0, 1] → Aura Pulse, Beat Flash, Sparks, Micro-Zoom
  │
  ├─► Pluggable Layer Extractor Backend:
  │     ├── human_pro (MediaPipe parts.tflite 6-class + face.task 478pt FaceMesh V2 + 10 Iris)
  │     │     • Layers: background, hair, body-skin, face-skin, clothes, other
  │     │     • Surgical facial masks: lips (outer − inner), sclera, iris (+ centers/radii), brows
  │     │     • Temporal EMA mask stabilization (zero frame-to-frame edge flicker)
  │     │
  │     └── universal_depth (ONNX Depth Anything V2 + HSV/Specular Decomposition)
  │           • Layers: continuous depth, soft foreground/background matte,
  │             accent_red (capes/collars), warm_gold (bronze armor / golden fur), armor_metal
  │           • Works on ANY subject (Spartans, dogs, 3D animations, wildlife, cars)
  │
  └─► Composable Layer Stack (JSON-driven):
        1. Background Bokeh + Atmospheric Tint Grade
        2. Independent Material Recolor (Clothes / Hair / Armor / Fur) with luminance-adaptive silk curve & micro-texture preservation
        3. Skin Frequency-Separation Micro-Detail + Warm Subsurface Scattering (SSSS)
        4. 478-Point Surgical Eyes (Sclera Brighten + Iris Clarity/Tint + Catchlight Glint + Brow Contrast)
        5. 478-Point Surgical Lips (Zero Cheek Bleed + Specular Gloss)
        6. Stylized Cel/Anime Hybrid Shader (Optional Bilateral + Ink Contours)
        7. Beat-Reactive Dual-Color Silhouette Aura, Animated Rain/Mist, Floating Embers/Sparks
        8. Filmic Color Grade, Contrast-Adaptive Sharpening (CAS), Vignette & Beat Micro-Zoom
        9. H.264 `yuv420p` + AAC 192k FastStart Posting-Ready MP4 / Side-by-Side / Multi-Preset Grid
```

## Quick Commands

Use the observatory virtualenv (`<WORKSPACE>/Neural-Scene-Lab/observatory/.venv/bin/python3`):

### 1. Render a Posting-Ready Vertical Reel (with Phonk Audio Beat-Sync)
```bash
PY=<WORKSPACE>/Neural-Scene-Lab/observatory/.venv/bin/python3
$PY <WORKSPACE>/projects/omnilayer-studio/engine/omnilayer.py render \
  --input <WORKSPACE>/Neural-Scene-Lab/observatory/kbj/sources/FFHwECc_G3w.mp4 \
  --preset <WORKSPACE>/projects/omnilayer-studio/presets/01_emerald_silk_violet_hair_pro.json \
  --audio <WORKSPACE>/projects/phonk-studio/cinema/music/afterlight.mp3 --audio-start 12 \
  --crop center_9x16 --start 23 --duration 10 --fps 30 \
  --out <WORKSPACE>/projects/omnilayer-studio/outputs/videos/my_posting_reel.mp4
```

### 2. Render a Side-by-Side Original vs. OmniLayer Comparison Video
Add `--side-by-side` to any `render` command:
```bash
$PY <WORKSPACE>/projects/omnilayer-studio/engine/omnilayer.py render \
  --input <WORKSPACE>/projects/omnilayer-studio/sources/dog_running_E7M4woDePPU.mp4 \
  --preset <WORKSPACE>/projects/omnilayer-studio/presets/07_golden_dog_sunlit_cinema.json \
  --audio <WORKSPACE>/projects/phonk-studio/cinema/music/relay.mp3 \
  --start 2 --duration 6 --fps 24 --side-by-side \
  --out <WORKSPACE>/projects/omnilayer-studio/outputs/videos/dog_compare.mp4
```

### 3. Generate a Multi-Preset Contact Sheet for ANY Video
```bash
$PY <WORKSPACE>/projects/omnilayer-studio/engine/omnilayer.py compare \
  --input /path/to/any_video.mp4 \
  --time 10.0 --crop center_9x16 \
  --presets <WORKSPACE>/projects/omnilayer-studio/presets/01_*.json \
            <WORKSPACE>/projects/omnilayer-studio/presets/02_*.json \
            <WORKSPACE>/projects/omnilayer-studio/presets/03_*.json \
  --out <WORKSPACE>/projects/omnilayer-studio/outputs/grids/custom_grid.jpg
```

## Included Standardized Presets (`presets/`)

| Preset File | Backend | Style & Target Subjects |
|---|---|---|
| `01_emerald_silk_violet_hair_pro.json` | `human_pro` | **Flagship posting-ready #08**: Emerald silk dress + violet hair + 478pt emerald-glint eyes + surgical rose lips + skin micro-detail + beat aura |
| `02_crimson_velvet_amber_gold_pro.json` | `human_pro` | Crimson velvet outfit + honey-gold hair + ruby gloss lips + gold embers |
| `03_sapphire_cyber_neon_pro.json` | `human_pro` | Electric sapphire outfit + ice-cyan hair + high-energy beat neon aura |
| `04_obsidian_platinum_rain_pro.json` | `human_pro` | Wet chrome-black outfit + silver-platinum hair + animated rain & mist |
| `05_rose_satin_studio_editorial_pro.json` | `human_pro` | Rose-gold satin dress + chestnut hair + editorial skin/eye portrait polish |
| `06_spartan_bronze_ember_epic.json` | `universal_depth` | Burnished bronze armor + crimson cape pop + flying embers & warm rim glow |
| `07_golden_dog_sunlit_cinema.json` | `universal_depth` | Crisp fur micro-detail + golden-hour rim light + lush shallow bokeh |
| `08_neon_cel_anime_universal.json` | `universal_depth` | Works on humans, dogs, Spartans & 3D shows — bilateral cel shading + ink + neon rim |

## JSON Parameter Schema Reference

Every preset is plain JSON and can be cloned or tweaked without editing Python:
- `backend`: `"human_pro"` or `"universal_depth"`
- `ema_alpha` (`0.0–1.0`): Temporal smoothing weight for masks/depth across consecutive frames (`0.65–0.70` recommended)
- `fg_depth_thresh` (`0.0–1.0`, universal only): Normalized inverse depth threshold separating foreground subject from background
- Material blocks (`clothes`, `hair`, `accent_red`, `warm_gold`, `armor_metal`): `enabled`, `tint_rgb [R,G,B]`, `strength`, `contrast`, `ambient`, `sheen`, `specular_thresh`, `detail_boost`
- `skin`: `enabled`, `ssss_warmth`, `micro_detail`, `luminance_lift`
- `eyes`: `enabled`, `sclera_brighten`, `iris_clarity`, `iris_brightness`, `iris_tint_rgb`, `iris_tint_strength`, `catchlight`, `brow_contrast`
- `lips`: `enabled`, `color_rgb`, `strength`, `gloss`
- `background`: `enabled`, `bokeh_radius`, `tint_rgb`, `brightness`, `strength`
- `cel_style`: `enabled`, `strength`
- `aura`: `enabled`, `base_intensity`, `beat_gain`, `outer_radius`, `inner_radius`, `outer_rgb`, `inner_rgb`
- `rain`: `enabled`, `drops`, `mist`, `alpha`
- `sparks`: `enabled`, `count`, `color_rgb`
- `grade`: `saturation`, `contrast`, `exposure`, `beat_flash`, `sharpen`, `vignette`
- `audio_sync`: `beat_zoom`

## Google Colab CLI GPU Workflow (`<YOUR_GOOGLE_ACCOUNT>`)

ADC authentication is configured and verified (`--auth=adc` avoids the macOS Keychain hang):

```bash
COLAB=<WORKSPACE>/Neural-Scene-Lab/observatory/gpu/tooling/cli/bin/colab

# Verify account & compute units
$COLAB --auth=adc whoami
$COLAB --auth=adc usage
$COLAB --auth=adc sessions

# If 2 active browser/CLI assignments are open, stop an unused one first:
# $COLAB --auth=adc stop --all   # (or stop a specific session name)

# Run an ephemeral auto-cleaning GPU script (releases VM automatically on finish!)
$COLAB --auth=adc --config /tmp/omnilayer-colab.json run --gpu L4 \
  <WORKSPACE>/projects/omnilayer-studio/colab/run_colab_gpu_sam2_pilot.py
```

If ADC token ever expires, refresh it in one step:
```bash
gcloud auth application-default login \
  --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
```
