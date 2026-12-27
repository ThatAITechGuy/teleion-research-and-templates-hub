# Knowledge Distillation Repository (2026-12-25)

Permanent, secret-scrubbed synthesis of Taylor's engineering learnings, multi-harness AI chat sessions (Codex, OpenCode, Antigravity/Gemini, ZCode, and Skydive), creative production systems, and Desktop visual intelligence captures through December 25, 2026.

## Navigation Guide & File Index

| File | Purpose | Primary Audience / Use |
| --- | --- | --- |
| [README.md](./README.md) | Repository overview, file index, source provenance, and SHA-256 verification commands | Entry point for humans and future agents |
| [00_MASTER_SYNTHESIS_AND_FOUR_LEARNINGS.md](./00_MASTER_SYNTHESIS_AND_FOUR_LEARNINGS.md) | Executive distillation into 4 core strategic pillars, cross-harness comparison matrix, and immediate next actions | Strategic alignment & agent onboarding |
| [01_SCREENSHOT_VISUAL_INTELLIGENCE_INDEX.md](./01_SCREENSHOT_VISUAL_INTELLIGENCE_INDEX.md) | Complete structured catalog of all 38 Desktop PNG screenshots (9 Dec 3-18 baseline captures + 29 Dec 20-24 captures) with distribution mechanics and venture mappings | Viral creative research, product ideas, content swipe file |
| [02_CHAT_SESSIONS_CROSS_HARNESS_DISTILLATION.md](./02_CHAT_SESSIONS_CROSS_HARNESS_DISTILLATION.md) | Detailed synthesis across Codex, OpenCode, Antigravity/Gemini, ZCode, and Skydive: major threads, breakthroughs, recurring blockers with proven fixes, and active goals | Engineering memory & cross-harness continuity |
| [03_CREATIVE_VIDEO_AND_PHONK_PLAYBOOK.md](./03_CREATIVE_VIDEO_AND_PHONK_PLAYBOOK.md) | Production playbook combining `vidkit`, `video-lab`, `motion-lab`, `teleion-social-batch`, `lumen-arcade`, Muse V4/V5, and viral Dec 2026 formats, plus a bank of punchy 3-5 word Phonk-ready hooks | Short-form video factory, Phonk edits, faceless YouTube, newsletter funnels |
| [04_DISTILLATION_INDEX.json](./04_DISTILLATION_INDEX.json) | Clean machine-readable JSON index of the 4 learnings, all 38 screenshots, harness metrics, key projects, and Phonk hooks | Downstream automation, RAG ingestion, dashboard tooling |
| [SHA256SUMS.txt](./SHA256SUMS.txt) | Cryptographic SHA-256 checksums for every file in this repository | Integrity verification before backup or archival |

## Source Scope Analyzed

All synthesis in this repository is grounded strictly in verified local evidence:

1. **Desktop Screenshots (38 total PNGs):** Every `/Users/taylor/Desktop/Screenshot *.png` capture from 2026-12-03 through 2026-12-24 visually inspected directly (9 Dec 3-18 captures + 29 Dec 20-24 captures).
2. **Redacted Multi-Harness Exports (`/Users/taylor/projects/mac-drive-sync/state/agent_exports/`):**
   - **Codex:** `GOALS_EXPORT.md`, `THREADS_METADATA.csv` (385 threads, 20.26B tokens), `history.jsonl` (424 prompts), `AGENTS.md`, `CODEX_MEMORIES.json`, `CODEX_DIALOGUE_DIGEST.jsonl.gz` (59,578 entries across 383 threads), `automations/`, `skills/`, plus `/Users/taylor/Documents/Codex/2026-12-19/` and `2026-12-20/`.
   - **OpenCode:** `OPENCODE_LIVE_INVENTORY.json`, `OPENCODE_LIVE_SESSIONS.jsonl.gz` (426 real sessions, Oct 13 - Dec 22), and `OPENCODE_LIVE_DIALOGUE_DIGEST.jsonl.gz` (20,980 entries). Raw credential and account tables were never accessed.
   - **Antigravity / Gemini:** `CONVERSATION_SUMMARIES.json` (19 conversations), `ANTIGRAVITY_DIALOGUE_DIGEST.jsonl.gz` (112 digest entries), and brain artifact listings.
   - **ZCode:** `ZCODE_TASKS_AND_SESSIONS.json` (9 CLI sessions, 12 tasks, 4 projects, 2 autonomous research campaigns).
   - **Skydive:** `SKYDIVE_TASKS.jsonl.gz` (522 task rows), `SKYDIVE_HISTORY_DIGEST.jsonl.gz` (66,970 entries), and `/Users/taylor/Documents/Skydive/Knowledge Intake/`.
3. **Engineering, Research, and Creative Documentation:**
   - `/Users/taylor/projects/omni-kaggle-testbed/AGENTS.md`
   - `/Users/taylor/projects/baltor/video-lab/README.md`
   - `/Users/taylor/.zcode/workspace/859119fb-7413-498c-b812-8b479fa91f01/README.md` and source modules (`vidkit.py`, `render.py`, `story.py`, `diamond.py`, `arena_compare.py`)
   - `/Users/taylor/projects/motion-lab-2026-11-07/WORKING.txt`, `/Users/taylor/projects/motion-lab-2026-11-08-studio/RUNBOOK.txt`, and `/Users/taylor/projects/teleion-social-batch-2026-11-09/README.txt`
   - `/Users/taylor/projects/mac-drive-sync/state/reports/` (`COVERAGE_GAP_REPORT.md`, `KNOWLEDGE_CATALOG.md`, `STATUS.json`, `IMPROVEMENTS_CHANGELOG.md`, `THROUGHPUT_REPORT.md`, `AWS_S3_MIRROR_REPORT.md`)
   - `/Users/taylor/Archive-Exports/Work-Reviews/` (Oct 25-26 deep review, tenfold staging contracts, and hours campaign indexes)

## Security, Privacy, and Formatting Guarantees

- **Zero Secrets Verified:** Every generated file has been scanned using `/Users/taylor/projects/mac-drive-sync/mac_drive_sync/security.py` (`scan_text_for_secrets` and `redact_secrets`) with zero secret rule matches.
- **PII & Private Material Excluded:** No API keys, OAuth tokens, raw credential files, `Muse-private.xlsx`, personal lead lists, or named do-not-contact rosters are included.
- **Clean Markdown Hygiene:** Zero Unicode em dashes (`U+2014`) appear anywhere in this repository.
- **Non-Destructive Read-Only Distillation:** No Google Drive uploads, `rclone` operations, `catalog.sqlite` mutations, or file deletions were performed while building this repository.

## Integrity Verification

Run the following command from inside `/Users/taylor/projects/knowledge-distillation-2026-12-25/` to verify every artifact against its recorded SHA-256 digest:

```bash
cd /Users/taylor/projects/knowledge-distillation-2026-12-25
shasum -a 256 -c SHA256SUMS.txt
```

Every line must report `OK`.
