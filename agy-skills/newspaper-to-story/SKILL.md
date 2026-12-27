---
name: newspaper-to-story
description: >-
  Convert a historical or modern newspaper article or OCR scan (including
  Chronicling America / Library of Congress public-domain front pages) into an
  archival documentary StoryPackage separating masthead, headline, dateline,
  verified facts, and direct archival quotes, complete with dated broadcast
  lower-thirds, Ken Burns zoom-box storyboard frames, and narration scripts.
  Use when adapting historical broadsheets or digitized newspapers into video.
---

# Newspaper-to-Story Harness Skill

Use this skill to transform digitized newspaper OCR text or Library of Congress
Chronicling America JSON payloads into archival broadcast storyboards.

- **Repository:** `https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab`

## Workflow

1. Run the harness against an OCR `.txt` file or metadata `.json` payload:
   ```bash
   ./scripts/run.sh \
     --input /path/to/newspaper.json \
     --out /path/to/output-dir \
     --source-url "https://chroniclingamerica.loc.gov/lccn/..."
   ```
   Or invoke directly:
   ```bash
   python3 "$HOME/projects/story-harnesses/story_cli.py" newspaper-to-story \
     --input <ocr.txt-or-json> --out <output-dir>
   ```
2. What the harness enforces:
   - Repairs line-break hyphenation and filters multi-column OCR margin noise using per-sentence cleanliness scoring.
   - Separates masthead, banner headline, dateline, wire facts, and verbatim archival quotations.
   - Attaches dated broadcast lower-thirds (explicit issue date + LCCN/archive credit) to every shot.
   - Computes normalized Ken Burns `zoom_box` coordinates (`x, y, w, h`) visualized on archival SVG plates (`frames/shot-*.svg`).
3. Verify outputs:
   - Confirm `provenance.json` has `"all_passed": true` and inspect `ocr_stats` in `story.json`.
   - Review `storyboard.html`, `shot-list.csv`, and `narration.md`.
