---
name: book-chapter-to-story
description: >-
  Adapt a book chapter (plain text or Project Gutenberg eBook) into a dramatic
  episode storyboard with scene/character/dialogue extraction, computed tension
  curve, visual metaphors, voice and ambient audio map, 3 hook variants,
  narration/caption scripts, and an interactive HTML storyboard viewer. Use when
  turning fiction or nonfiction book chapters into visual episodes or animatics.
---

# Book-Chapter-to-Story Harness Skill

Use this skill to transform a book chapter (including raw Project Gutenberg `.txt`
downloads) into a structured visual adaptation package.

- **Repository:** `https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab`

## Workflow

1. Run the harness script and choose the chapter number (`--chapter`, default `1`):
   ```bash
   ./scripts/run.sh \
     --input /path/to/book.txt \
     --chapter 1 \
     --out /path/to/output-dir \
     --source-url "https://www.gutenberg.org/ebooks/35"
   ```
   Or invoke directly:
   ```bash
   python3 "$HOME/projects/story-harnesses/story_cli.py" book-chapter-to-story \
     --input <book.txt> --chapter 1 --out <output-dir>
   ```
2. What the harness extracts automatically:
   - Strips Project Gutenberg header/footer boilerplate while capturing `Title` and `Author`.
   - Isolates the target chapter (skipping Table of Contents listings) and segments scenes.
   - Identifies speaking cast, quoted dialogue, sensory/visual metaphors, lighting mood, and per-scene tension score (`0.0–1.0`).
   - Anchors every quoted line back to exact paragraph ranges in the chapter (`provenance.json`).
3. Verify outputs in `<output-dir>`:
   - Confirm `provenance.json` reports `"all_passed": true`.
   - Open `storyboard.html` to inspect the tension curve, cast badges, hooks, and audio ambience map.
   - Use `shot-list.csv`, `narration.md`, and `captions.en.srt` for voiceover and animatic assembly.
