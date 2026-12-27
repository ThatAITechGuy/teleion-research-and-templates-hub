---
name: paper-to-story
description: >-
  Convert a Academic Research Paper (markdown,txt,tex) into a source-verified StoryPackage with
  exact character-span claim provenance, 3 distinct hook variants, tension-scored
  beats, timed shots, and narration scripts ready for multi-platform story
  variations.
---

# Paper To Story Harness Skill

Use this scaffolded Content-to-Story harness to transform any Academic Research Paper document
into a provenance-verified `StoryPackage` (`story.json`) without inventing
measurements, dates, or citations.

## Workflow

1. Run the portable wrapper script against a source document:
   ```bash
   ./scripts/run.sh --input sample_input.md --out ./out
   ```
   Or invoke via Python directly:
   ```bash
   python3 cli.py --input sample_input.md --out ./out
   ```
2. Verify provenance before distribution:
   - Inspect `./out/provenance.json` and confirm `"all_passed": true`.
   - Confirm every claim in `story.json` holds verbatim `char_start` / `char_end` offsets.
3. Expand into 6 platform variations (optional):
   - Feed `./out/story.json` into `story_variations.py --input ./out/story.json --out ./out-6x`.

## Guardrails

- Never fabricate numbers, dates, benchmarks, or citations absent from the input file.
- Keep `provenance.source_path` relative/portable (no local home-directory paths).
