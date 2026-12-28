# Contributing to `awesome-gemini-videos`

Pull requests adding genuinely useful, live, reproducible projects, agent skills, prompts, or playtest/QA pipelines are warmly welcome!

## Submission Checklist
1. **Real & Accessible:** Link directly to a public GitHub repository (not a paywalled landing page or dead redirect) with clear documentation or runnable code.
2. **Add to `catalog.json` AND `README.md`:** Include `repo`, `url`, `category`, concise factual `summary`, relevant `tags`, and current `stars`.
3. **Run Local Verification Before Opening a PR:**
   ```bash
   python3 -m unittest discover -s tests -v
   python3 scripts/verify_catalog.py --live
   ```
4. **Craft Bar:** Prefer projects with reproducible builds, live playable demos/videos, clean prompts, or automated visual/audio QA guardrails (see [`QUALITY_RUBRIC.md`](QUALITY_RUBRIC.md)).
