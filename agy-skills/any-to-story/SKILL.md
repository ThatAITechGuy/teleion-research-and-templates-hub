---
name: any-to-story
description: >-
  Universal source-to-story auto-router, 8-style visual & narrative style pack
  engine, dynamic insert-between-beat composer, and Multi-Hook A/B/C variation
  generator. Accepts ANY local file, GitHub repo directory, Markdown, HTML, JSON,
  CSV, or URL, auto-detects the source type, enforces strict anti-date-conflation
  validation, and outputs interactive Multi-Style & Multi-Hook comparison storyboards.
---

# Skill: `any-to-story`

## Purpose
Transform **any supported source** (local file, directory/GitHub repository, Markdown, HTML, JSON, CSV/TSV, or live URL) into one or more verified, date-locked Teleion video storyboards across **8 pluggable visual & narrative style packs** with **3 source-grounded A/B/C opening hook variants** (`curiosity_gap`, `contrarian_data`, `visual_cold_open`) and dynamic **insert-between-beat** custom layers.

## Auto-Detection Matrix
`any_to_story.py` inspects the input automatically (or respects `--source-type`):
- **Local Directory / Git Repo** (`.git`, `package.json`, `pyproject.toml`, `README.md`) -> `github_project` (`github-project-to-story`)
- **HTML / Editorial URL** -> `article` (`article-to-story`) or `newspaper` (`newspaper-to-story`) when dateline / DVIDS / Chronicling America / press-release cues are detected
- **Markdown / Plain Text** -> `book_chapter` (`book-chapter-to-story`) for multi-section/long-form prose, `newspaper` for dateline dispatches, or `article` for short briefs
- **JSON** -> preserves existing Teleion `story.json`, converts GitHub API metadata -> `github_project`, press metadata -> `newspaper`, or tabular/report JSON -> quantitative `article`
- **CSV / TSV** -> computes real row counts, numeric ranges/means, date spans, and top categoricals (zero fabricated metrics) -> quantitative `article`

## 8 Pluggable Visual & Narrative Style Packs (`style_packs.json` + `style_engine.py`)
1. `documentary_atlas` — Measured 16:9 pacing, map-to-ground zoom transitions, neutral factual lower-thirds.
2. `viral_short_hook` — Fast ~2.5s beat cuts, kinetic bold captions, vertical 9:16 safe-zone metadata (`1080x1920`), tension ramp.
3. `technical_explainer` — Problem -> Architecture -> Benchmark -> Demo beats, terminal/diagram plates, crisp monospace cards.
4. `investigative_timeline` — Date-locked chronology, contradiction callouts, evidence ledger cards, strict anti-date-conflation audit notes.
5. `cinematic_noir` — Moody slow builds, atmospheric sound-bed cues, stark high-contrast monochrome/amber typography, 2.39:1 letterbox cues.
6. `data_journalism` — Tabular KPI counters, chart/table beats, county/regional choropleth callouts, source-footer citations.
7. `archival_broadsheet` — Vintage headline pull-quotes, normalized Ken Burns zoom boxes, archival dateline cards.
8. `educational_visual` — Concept -> Analogy -> Worked Example -> Recap beats, clean pedagogical diagram overlays.

## Dynamic Layer Composition (`style_engine.py`)
- `apply_style_pack(story, style_id)` — Applies any of the 8 packs non-destructively with strict timing & date-lock preservation.
- `insert_beat_between(story, after_index, layer_spec, style_id=None)` — Dynamically inserts custom layers (`kpi_counter`, `contradiction_callout`, `ken_burns_pullquote`, `analogy_overlay`, `code_benchmark`, `transition_bumper`, `custom`) between any two beats while preserving `hook.payoff_beat_id`, contiguous timestamps, and anti-date-conflation locks.
- `mix_styles(story, beat_index_map)` — Transitions a single video cleanly across multiple style packs (recording explicit `style_transitions` and smart cross-style bridge cuts).

## Multi-Hook A/B/C Variation Engine (`hook_variants.py`)
Automatically generates **3 distinct, strictly source-grounded hooks** for every story:
- **A · `curiosity_gap`**: Open-loop question anchored in verified dates/facts resolving at `payoff_beat_id`.
- **B · `contrarian_data`**: Contrast-led claim spotlighting exact extracted figures, date spans, or file/test counts.
- **C · `visual_cold_open`**: Immediate sensory/artifact frame dropping viewers straight into live evidence with zero title friction.

## CLI Usage

Run from `story-harnesses/`:

### 1. Single Style Pack with Chosen Hook
```bash
python3 any_to_story.py \
  <input_file_or_repo> \
  --style-pack viral_short_hook \
  --hook contrarian_data \
  -o <out_dir>
```

### 2. Full 8-Style Matrix + Interactive Multi-Style & Multi-Hook Showcase HTML
```bash
python3 any_to_story.py \
  <source_1> [<source_2> ...] \
  --all-styles \
  -o <out_dir> \
  --showcase-html <out_dir>/style_matrix_showcase.html
```

### 3. Single Video Transitioning Across Multiple Visual Styles
```bash
python3 any_to_story.py \
  <input_file_or_repo> \
  --mix-styles "1:viral_short_hook,2:documentary_atlas,4:data_journalism,6:cinematic_noir" \
  -o <out_dir>
```

## Verification & Quality Guardrails
1. Every generated `story.json` is validated automatically against `validate_story.py --strict-warnings` (0 errors, 0 warnings).
2. Zero fabricated numbers or dates — all A/B/C hooks and CSV/JSON statistics are extracted verbatim from the source.
3. Anti-date-conflation invariants (`on_screen_label` capture years, composite-service caveats, and `date_lock_note` on year jumps) remain enforced across every style pack, mixed transition, and inserted beat.
4. Keep all generated HTML/JSON artifacts lightweight (`< 1.5 MB`), credential-free, and free of private local paths or personal URLs.
