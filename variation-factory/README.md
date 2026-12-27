# Teleion Variation Factory

A 100% offline, deterministic, 4-pillar generative variation studio covering **Visual Looks**, **World Physics**, **12-Genre Procedural Audio**, and **6-Profile Multi-Platform Story Transformation + Custom Story Harness Scaffolding**.

Every engine speaks portable JSON recipes (`recipes/*.json`), supports seeded mutation and genetic crossbreeding, ships a zero-CDN interactive browser studio, and runs cleanly from Python CLI with verifiable unit tests.

## Interactive Browser Studios

Open [`index.html`](index.html) locally (or serve with `python3 -m http.server 8080`) to access all four offline studios:

| Pillar | Studio UI | Python Engine | Recipe Catalog | Highlights |
| --- | --- | --- | --- | --- |
| **1A · Visual Looks** | [`Look-Variations-Playground.html`](Look-Variations-Playground.html) | [`visual_variations.py`](visual_variations.py) | [`recipes/visual_24_presets.json`](recipes/visual_24_presets.json) | 24 presets × 11 visual axes (`1.5×10¹⁵` space), Layer-Between-Layer injection, Latin-Hypercube sampling |
| **1A · World Physics** | [`World-Physics-Studio.html`](World-Physics-Studio.html) | [`world_variations.py`](world_variations.py) | [`recipes/world_12_biomes.json`](recipes/world_12_biomes.json) | 12 biomes & alternate-physics worlds (gravity, drag, atmosphere, optics, terrain response) |
| **1B · Audio Synthesis** | [`Audio-Variation-Deck.html`](Audio-Variation-Deck.html) | [`audio_variations.py`](audio_variations.py) | [`recipes/audio_12_genres.json`](recipes/audio_12_genres.json) | 12 genre/mood presets, 6 real-time hot-injectable sublayers, Web Audio live sequencer + 12 verified WAVs |
| **2 · Story & Scaffolder** | [`generated_stories/lake-mead-6x/variations_comparison.html`](generated_stories/lake-mead-6x/variations_comparison.html) | [`story_variations.py`](story_variations.py) & [`create_story_harness.py`](create_story_harness.py) | [`recipes/story_6_profiles.json`](recipes/story_6_profiles.json) | 6 platform cuts (16:9, 9:16 ≤2.2s hook, Tech, 4:3 Archival, 2.39:1 30s Teaser, 10-Slide Carousel + Thread) + 1-command plug-in scaffolder |

---

## Pillar 1B — 12-Genre Audio Variation Factory

Synthesizes 12 distinct stereo genres using pure NumPy + stdlib `wave` (with an automatic zero-dependency pure-Python stdlib fallback), enforcing mono-locked sub-bass (`<140 Hz`), non-clipping `-0.9 dBFS` mastering, and SHA-256 uniqueness proofs in `generated_audio/variation_matrix.json`.

**12 Included Presets:**
`drift_phonk_144`, `memphis_vhs_126`, `brazilian_funk_130`, `dark_cowbell_152`, `hyper_drift_138`, `night_chillstep_140`, `rain_lofi_82`, `cyberpunk_synth_118`, `halftime_sub_85`, `deep_ambient_70`, `garage_break_132`, `industrial_acid_136`.

**6 Hot-Injectable Audio Sublayers:**
- `subharmonic_grit` — mono octave-down sub reinforcement + low-band asymmetric saturation
- `tape_wow_flutter` — LFO wow (0.65 Hz) + flutter (5.8 Hz) fractional delay + warm tape rolloff
- `octave_ghost_cowbell` — dotted-eighth delayed +12 semitone metallic 808-cowbell stereo echo
- `vinyl_rain_bed` — deterministic stereo pink rain ambience + analog vinyl crackle impulses
- `stereo_shimmer` — high-passed stereo Haas shimmer tail above 380 Hz (keeps sub mono)
- `sidechain_pump` — kick-triggered exponential ducking on lead, pad, and ambience

### Audio CLI Examples

```bash
# List all 12 genre presets and 6 sublayers
python3 audio_variations.py --list

# Batch-render all 12 WAV demos (~388 KB each, ~4.5 MiB total) + variation_matrix.json
python3 audio_variations.py --batch --out generated_audio --duration 4.5 --sr 22050

# Synthesize a single preset with custom hot-injected sublayers
python3 audio_variations.py --preset drift_phonk_144 \
  --add-sublayers tape_wow_flutter,octave_ghost_cowbell \
  --out ./custom_phonk.wav

# Mutate or crossbreed genres deterministically
python3 audio_variations.py --mutate rain_lofi_82 --intensity 0.35 --seed 77 --out ./lofi_mut.wav
python3 audio_variations.py --crossbreed cyberpunk_synth_118 garage_break_132 --ratio 0.5 --out ./cyber_ukg.wav
```

---

## Pillar 2 — Multi-Platform Story Variations & Custom Harness Scaffolder

### 1. Transform Any `StoryPackage` into 6 Platform Cuts

```bash
python3 story_variations.py \
  --input scaffolded_demo/paper-to-story/demo_output/story.json \
  --out generated_stories/paper-6x
```

Generates 6 complete sub-packages (`story_variation.json`, `narration.md`, `captions.en.srt`, `captions.en.vtt`), plus `carousel_slides.json` & `thread.md` for `social_carousel_thread`, plus `variations_manifest.json` and an interactive `variations_comparison.html` with aspect-ratio & safe-zone overlay previews:

1. **`youtube_doc_16x9`** — 16:9 (`1920×1080`), 145 WPM, measured authoritative pacing
2. **`viral_short_9x16`** — 9:16 (`1080×1920`), 175 WPM, ultra-punchy `≤ 2.2s` hook, mobile UI safe-zone metadata
3. **`technical_deep_dive`** — 16:9 (`1920×1080`), 135 WPM, verified numeric/architecture callouts
4. **`archival_broadcast`** — 4:3 (`1440×1080`), 130 WPM, dated lower-thirds on every shot + Ken Burns zoom-box metadata
5. **`cinematic_teaser`** — 2.39:1 (`2560×1072`), 150 WPM, `≤ 30s` high-tension trailer cut with dramatic music swell & silence-drop cues
6. **`social_carousel_thread`** — 4:5 (`1080×1350`), exact 10-slide carousel + X/Bluesky/LinkedIn thread + full slide alt-text

Included verified demo: [`generated_stories/lake-mead-6x/`](generated_stories/lake-mead-6x/) (generated from NASA Earth Observatory's public-domain *Lake Mead Keeps Dropping* `StoryPackage`, preserving 8/8 verified claims with zero local path leaks).

### 2. Scaffold a Brand-New Custom Story Harness in 1 Command

```bash
python3 create_story_harness.py \
  --name paper-to-story \
  --domain "Academic Research Paper" \
  --input-formats "markdown,txt,tex" \
  --out scaffolded_demo/paper-to-story

# Run the scaffolded harness's own generated unit tests
python3 -m unittest discover -s scaffolded_demo/paper-to-story/tests -v
```

Generates `harnesses/<name>.py`, `cli.py`, `SKILL.md`, `scripts/run.sh`, `sample_input.md`, and `tests/test_<name>.py` — ready to produce provenance-verified `story.json` packages compatible with `story_variations.py`.

---

## Global Agent Skill (`universal-variation-factory`)

Included in [`skills/universal-variation-factory/`](skills/universal-variation-factory/):
- `SKILL.md` — unified agent instructions across Visual Looks, World Physics, 12-Genre Audio, 6-Profile Stories, and Custom Harness Scaffolding.
- `scripts/run.sh` — portable subcommand router (`visual`, `world`, `audio`, `story`, `scaffold`, `test`).

---

## Running Verification Tests

```bash
# Run Audio, Story, Harness Scaffolder & Skill unit tests
python3 -m unittest discover -s tests -p "test_audio_and_story.py" -v

# Run all unit tests across the entire factory
python3 -m unittest discover -s tests -v

# Run scaffolded demo harness tests
python3 -m unittest discover -s scaffolded_demo/paper-to-story/tests -v
```
