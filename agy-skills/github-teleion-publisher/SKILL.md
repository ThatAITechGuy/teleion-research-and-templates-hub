---
name: github-teleion-publisher
description: >-
  Audit, sanitize, stage, and publish Taylor's local workspaces, curated public
  repositories, open GitHub PRs, and `graph/items.jsonl` Intel feeds using
  `/Users/taylor/projects/github-teleion-publisher/`. Use when preparing repos for
  GitHub (`Amarel-Taylor-Scott`, `TeleionLabs`, or `ta-amps`), verifying secret/PII
  sanitization, merging open PRs, or running `publish_all.py`.
---

# GitHub & Teleion Labs Master Publisher Skill

Safely package, sanitize, and publish curated public repositories and `intel.teleionlabs.com` feeds from local workspaces with zero secret leaks and strict file-size caps.

## Workspace & Core Scripts (`/Users/taylor/projects/github-teleion-publisher/`)

- `sanitizer.py` — Pure-stdlib secret, PII, forbidden-path, symlink-escape, and binary-size gate. Blocks `sk-`, `ghp_`, `gho_`, `AIza`, `AKIA`, `xoxb-`, `hf_`, Bearer tokens, PEM keys, OAuth secrets, signed URLs, private Google Drive URLs, personal emails, DNC sheets, `atlas/search/30.json`, `private/`, `*.sqlite`, and files `> 15 MiB` (default cap `2.0 MiB`).
- `test_sanitizer.py` — 21 regression unit tests covering every secret pattern, forbidden path/filename, symlink escape, and size guardrail.
- `inventory_all.py` — Read-only portfolio auditor scanning 44 local workspaces, 358 existing GitHub repos (`github.json`), and open PRs to regenerate `PORTFOLIO_MANIFEST.json` and `PORTFOLIO_PUBLISH_PLAN.md`.
- `publish_all.py` — Dry-run-by-default orchestrator supporting `--github-owner`, `--repos`, `--merge-open-prs`, `--push-repos`, `--publish-intel`, `--max-file-mb`, and `--live`.
- `templates/` — Reusable `gitignore.teleion` and credential-free `__HOME__`-parameterized macOS `LaunchAgents` `.plist.template` files.

## Mandatory Safety Protocol

1. **Always run unit tests and `--dry-run` first.** Never pass `--live` without confirming `DRY_RUN_REPORT.json` has `0` sanitizer violations and `0` forbidden paths.
2. **Never combine `--live` and `--dry-run`** (CLI exits with code `2`).
3. **Respect the hard `15.0 MiB` file cap** (`--max-file-mb` defaults to `2.0`, ceiling `15.0`). Never commit rendered multi-GB MP4s, `.sqlite` databases, or `private/` directories to public GitHub.
4. **Verify GitHub auth before live mutations:** Run `gh auth status` (or `gh auth login`) before `--merge-open-prs` or `--push-repos --live`.
5. **Confirm target GitHub owner:** `--github-owner` accepts `Amarel-Taylor-Scott` (default), `TeleionLabs`, or `ta-amps`.

## Standard Workflow Commands

```bash
cd /Users/taylor/projects/github-teleion-publisher

# 1. Run all 21 sanitizer security unit tests
python3 -m unittest -v test_sanitizer.py

# 2. Refresh read-only portfolio inventory & publish plan
python3 inventory_all.py

# 3. Full end-to-end dry-run (file filter, sanitizer, review_draft.py, non-saving /bits/check)
python3 publish_all.py --dry-run

# 4. Inspect DRY_RUN_REPORT.json before any live action, then authenticate & execute:
gh auth login
python3 publish_all.py --merge-open-prs --live
python3 publish_all.py --github-owner Amarel-Taylor-Scott --push-repos --live
python3 publish_all.py --github-owner ta-amps --repos <comma-separated-list> --push-repos --live
python3 publish_all.py --github-owner Amarel-Taylor-Scott --publish-intel --live
```
