# GitHub & Teleion Labs Master Publishing Factory

Zero-PII, zero-secret, disk-safe staging and publishing pipeline for organizing Taylor's local workspaces, templates, setups, and idea banks onto **GitHub** and **`intel.teleionlabs.com`**.

## Files

- `sanitizer.py` — Pure-stdlib secret, PII, forbidden-path, symlink, and binary-size gate (blocks `sk-`, `ghp_`, `gho_`, `AIza`, `AKIA`, `xoxb-`, `hf_`, Bearer tokens, PEM private keys, OAuth secrets, signed URLs, private Google Drive links, personal emails, DNC sheets, `atlas/search/30.json`, `private/`, `*.sqlite`, and `>15 MiB` media).
- `test_sanitizer.py` — 21 unit tests covering every secret regex, forbidden path/filename, size cap, symlink escape, and zero-false-positive verification.
- `inventory_all.py` — Read-only portfolio auditor scanning all 44 local workspaces, templates, setups, ideas, the 358 existing GitHub repos (`github.json`), and the 7 open PRs to produce `PORTFOLIO_MANIFEST.json` and `PORTFOLIO_PUBLISH_PLAN.md`.
- `publish_all.py` — Safe-by-default (`--dry-run`) one-command publisher supporting `--github-owner <Amarel-Taylor-Scott|TeleionLabs|ta-amps>`, `--merge-open-prs`, `--push-repos`, `--publish-intel`, and `--live`.
- `templates/` — Reusable `.gitignore` (`gitignore.teleion`) and credential-free macOS `LaunchAgents` `.plist.template` files (`__HOME__` parameterized).

## Quick Start

```bash
cd /Users/taylor/projects/github-teleion-publisher

# 1. Run sanitizer unit tests
python3 -m unittest -v test_sanitizer.py

# 2. Rebuild portfolio catalog & publish plan (read-only)
python3 inventory_all.py

# 3. Run full end-to-end dry-run (file filter, sanitizer gate, review_draft.py, non-saving /bits/check)
python3 publish_all.py --dry-run

# 4. Once ready to publish live:
gh auth login
python3 publish_all.py --merge-open-prs --live
python3 publish_all.py --github-owner Amarel-Taylor-Scott --push-repos --live
python3 publish_all.py --github-owner Amarel-Taylor-Scott --publish-intel --live
```
