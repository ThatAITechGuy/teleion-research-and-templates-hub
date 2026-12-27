---
name: article-to-story
description: >-
  Convert a web article (HTML, Markdown, plain text, or live URL) into a
  source-verified documentary StoryPackage with 3 hook variants, narrative beat
  sheet, shot list JSON/CSV, timed narration script with SFX cues, SRT/VTT
  captions, vector storyboard frames, and an interactive HTML storyboard viewer.
  Use when turning journalism, NASA/science essays, or editorial articles into
  short documentary films or storyboards.
---

# Article-to-Story Harness Skill

Use this skill to turn any web article, editorial feature, or scientific report
into a source-anchored video storyboard without hallucinating numbers, dates, or
quotes.

- **Repository:** `https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab`

## Workflow

1. Run the executable wrapper script against a local HTML/Markdown/TXT file or URL:
   ```bash
   ./scripts/run.sh \
     --input /path/to/article.html \
     --out /path/to/output-dir \
     --source-url "https://example.org/article" \
     --license "Public Domain" \
     --attribution "Source Publication"
   ```
   Or invoke directly via Python:
   ```bash
   python3 "$HOME/projects/story-harnesses/story_cli.py" article-to-story \
     --input <path-or-url> --out <output-dir>
   ```
2. Verify provenance before publishing:
   - Open `<output-dir>/provenance.json` and confirm `"all_passed": true`.
   - Confirm every claim in `story.json` carries a valid `char_start` / `char_end` anchor and SHA-256 input digest.
3. Inspect deliverables in `<output-dir>`:
   - `storyboard.html` — interactive dark-mode storyboard with 3-way hook switcher, timeline scrubber, lower-third preview, and provenance table.
   - `hooks.md`, `beat-sheet.md`, `narration.md` — editorial scripts & pacing cues.
   - `shot-list.csv`, `shot-list.json` — production tables for editing/render pipelines.
   - `captions.en.srt`, `captions.en.vtt` — monotonic timed subtitles.
   - `frames/shot-01.svg` … `frames/shot-NN.svg` — deterministic 16:9 vector storyboard plates.

## Provenance Guardrails

- Never invent measurements, dates, or quotations absent from the ingested article.
- Always preserve the original capture/publication date in `LowerThird.date_label`.
- Re-run verification if editing `story.json` manually.
