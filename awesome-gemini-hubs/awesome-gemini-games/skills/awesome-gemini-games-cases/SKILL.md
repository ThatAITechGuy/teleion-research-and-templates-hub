---
name: awesome-gemini-games-cases
description: >-
  Search live-verified Google Gemini 4 (Argon / Neon) · Google Antigravity game repositories, inspect visual
  real-asset GIF/photo proofs, and execute step-by-step reproducible anti-cartoon recipes
  from ThatAITechGuy/awesome-gemini-games.
---

# Awesome Gemini Games — Agent Skill (`awesome-gemini-games-cases`)

Use this skill when searching for verified Google Gemini 4 (Argon / Neon) · Google Antigravity game projects, tools,
skills, prompts, or step-by-step production recipes.

## Machine-Readable Files in This Repository

- `llms.txt` — Fast top-level index for LLM agents
- `data/cases.jsonl` — Featured visual showcase cases with verified `media/*.gif`, `media/*.jpg`, Guard scores, stacks, and recipe links (one JSON object per line)
- `data/resources.jsonl` — Every live-verified GitHub repository with exact stars, language, license, category, and tags (one JSON object per line)
- `recipes/INDEX.md` — Index of all 6 step-by-step rebuild recipes (`recipes/*.md`)
- `QUALITY_RUBRIC.md` — Quantitative `AP-R01`–`AP-R16` anti-cartoon, anti-blocky, and `-14 LUFS` cinema QA standards

## Quick Agent Search Commands

```bash
# Find highest-starred verified repositories in data/resources.jsonl
python3 -c "import json; rows=[json.loads(l) for l in open('data/resources.jsonl')]; print('\n'.join(f'{r["stars"]:6d}* {r["repo"]} — {r["summary"][:80]}' for r in sorted(rows, key=lambda x: -x['stars'])[:10]))"

# Verify 100% live HTTP 200 reachability and schema integrity
python3 scripts/verify_catalog.py --live
```

## Mandatory Quality Discipline When Rebuilding Any Recipe

1. Never default to boxy primitives (`AP-R13`), neon cartoon saturation (`OKLab P90 > 0.15`), or robotic OS TTS (`say`/`espeak`/`pyttsx3`).
2. Always capture and visually inspect 4 shots + 3 close-up macro crops before finishing.
3. Credit original repository authors and link directly to live source URLs.
