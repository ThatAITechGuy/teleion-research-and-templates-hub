---
name: universal-variation-factory
description: >-
  Generate, mutate, crossbreed, and verify multi-modal creative variations across
  four unified engines — Visual Looks (24 presets x 11 axes), World Physics
  (12 biomes), 12-Genre Procedural Audio with 6 hot-injectable sublayers, and
  6-Profile Multi-Platform Story Variations plus 1-command custom story harness
  scaffolding. Use when producing look variations, alternate-physics worlds,
  procedural genre WAV stems, multi-platform story cuts, or scaffolding new
  Content-to-Story harnesses.
---

# Universal Variation Factory Skill

Operate all four Teleion Variation Factory engines from a single portable workflow
with deterministic seeds, JSON recipes, and verifiable provenance/acoustic checks.

## Engines & Capabilities

1. **Visual Look Variations** (`visual_variations.py` + `Look-Variations-Playground.html`)
   - 24 presets across 11 visual axes (`recipes/visual_24_presets.json`), Layer-Between-Layer mid-layer injection, Latin-Hypercube sampling, deterministic mutation & crossbreeding.
2. **World & Alternate-Physics Variations** (`world_variations.py` + `World-Physics-Studio.html`)
   - 12 biomes (`recipes/world_12_biomes.json`) spanning gravity, drag, buoyancy, atmospheric optics, and terrain/weather physics.
3. **12-Genre Procedural Audio Factory** (`audio_variations.py` + `Audio-Variation-Deck.html`)
   - 12 genre/mood presets (`recipes/audio_12_genres.json`) + 6 hot-injectable sublayers (`subharmonic_grit`, `tape_wow_flutter`, `octave_ghost_cowbell`, `vinyl_rain_bed`, `stereo_shimmer`, `sidechain_pump`) + `mutate_recipe()` & `crossbreed_recipes()` + acoustic verification (`variation_matrix.json`).
4. **6-Profile Multi-Platform Story Transformer & Scaffolder** (`story_variations.py` + `create_story_harness.py`)
   - Transforms any verified `StoryPackage` JSON into `youtube_doc_16x9`, `viral_short_9x16` (<=2.2s hook), `technical_deep_dive`, `archival_broadcast`, `cinematic_teaser` (<=30s), and `social_carousel_thread` (10 slides + X/Bluesky/LinkedIn thread + alt-text).
   - Scaffolds brand-new custom story harnesses (`harnesses/<name>.py`, `cli.py`, `SKILL.md`, `scripts/run.sh`, and unit tests) in one command.

## Workflow

Use the portable router script `./scripts/run.sh <subcommand> [args...]` (or invoke the Python engines directly):

```bash
# Export Visual Look & World Physics recipe bundles
./scripts/run.sh visual
./scripts/run.sh world

# Batch-render all 12 audio genre WAVs + variation_matrix.json
./scripts/run.sh audio --batch --out ./generated_audio --duration 4.5 --sr 22050

# Crossbreed two audio genres with hot-injected sublayers
./scripts/run.sh audio --crossbreed drift_phonk_144 rain_lofi_82 \
  --ratio 0.5 --add-sublayers tape_wow_flutter,stereo_shimmer \
  --out ./hybrid.wav

# Transform a verified StoryPackage into 6 platform variations + comparison HTML
./scripts/run.sh story --input /path/to/story.json --out ./story-6x

# Scaffold a brand-new custom story harness plug-in
./scripts/run.sh scaffold --name paper-to-story \
  --domain "Academic Research Paper" --out ./paper-to-story

# Run the factory verification test suite
./scripts/run.sh test
```

## Guardrails

- Keep all rendered WAV demo clips under `1.5 MiB` each (e.g., 4–5s @ 22.05 kHz stereo ≈ 388 KB) and verify zero clipping (`peak_dbfs <= -0.1`) and mono-safe sub-bass (`sub_mono_correlation >= 0.85`).
- Never invent facts, dates, quotes, or metrics when transforming a `StoryPackage`; preserve 100% source-claim verification and sanitize any local home-directory paths from `provenance.source_path`.
- Keep all HTML interactive studios 100% offline with zero external CDN dependencies.
