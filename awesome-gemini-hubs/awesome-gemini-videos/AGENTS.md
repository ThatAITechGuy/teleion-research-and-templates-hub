# For AI Coding Agents (`AGENTS.md`)

**Searching for verified Google Gemini 4 (Argon / Neon) · Veo · Antigravity video references or recipes?**
- Start with [`llms.txt`](llms.txt) for the full map of machine-readable files.
- Stream [`data/cases.jsonl`](data/cases.jsonl) for visually verified showcase builds (with local `media/*.gif` and `media/*.jpg` proofs, Guard scores, and stacks).
- Stream [`data/resources.jsonl`](data/resources.jsonl) for all live-verified community GitHub repositories (1 JSON line per repo, sorted by category).
- Follow [`skills/awesome-gemini-videos-cases/SKILL.md`](skills/awesome-gemini-videos-cases/SKILL.md) and [`skills/awesome-gemini-videos-cases/recipes/INDEX.md`](skills/awesome-gemini-videos-cases/recipes/INDEX.md) to rebuild cinema shorts or 3D games without falling into the low-poly cartoon trap.

**Verifying changes before opening a PR:**

```bash
python3 -m unittest discover -s tests -v
python3 scripts/verify_catalog.py --live --write-report
```

Every repository link must return live `HTTP 200`, pass zero-duplication checks, contain zero hardcoded local user-home paths, and respect [`QUALITY_RUBRIC.md`](QUALITY_RUBRIC.md).
