---
name: teleion-intel-contributor
description: >-
  Research, verify, deduplicate, PII-firewall, and publish public intelligence bits
  and typed Graph Weaver edges (`POST /bits` and `POST /bits/add`) to
  `intel.teleionlabs.com`, while maintaining a strictly isolated Tier 1 local Org
  Brain shelf. Use whenever contributing to `intel.teleionlabs.com`, running
  `/Users/taylor/projects/agy-intel-loop/`, checking `/wanted.json` or `/mine.json`,
  or weaving typed graph edges (`newer_than`, `disagrees_with`, `alternative_to`,
  `built_on`, `same_as`, `looks_like`, `sounds_like`).
---

# Teleion Intel Contributor & Dual-Tier Loop Skill

Operate the privacy-firewalled dual-tier `intel.teleionlabs.com` contribution loop without leaking PII, duplicating prior submissions, or colliding with sibling lanes.

## Workspace & Key Tools

- Dual-tier loop engine: `/Users/taylor/projects/agy-intel-loop/`
  - `intel_loop.py` — Tier 1 local private shelf indexer + Tier 2 staged/live runner (`--dry-run` default; `--live` explicit opt-in)
  - `pii_firewall.py` — Strict regex/URL/path firewall blocking tokens, emails, phones, SSNs, Drive links, Facebook group/numeric URLs, local paths, and restricted vaults
  - `dedup.py` — 3-source cross-workstream deduplicator (`teleion-research/Published.csv`, `teleion-generation/atlas/week/intel/status.json`, `Grokbot-Recovery-20261226/public/submitted.json`)
  - `graph_weaver.py` — Typed `POST /bits/add` edge & multilingual (`es`/`tl`) generator
  - `test_loop.py` — Full unit test suite
- Offline contributor checker: `/Users/taylor/projects/teleion-research/tools/contributor_review/review_draft.py`

## Live `intel.teleionlabs.com` Endpoints (`work.txt`)

- **4 Read/Discovery Routes:** `GET /items.json`, `GET /build-kit.json`, `GET /federated-search.json`, `GET /cold-lake.json`
- **Demand & Schema:** `GET /wanted.json`, `GET /todo.json`, `GET /schema.json`, `GET /work.txt`
- **Validation (No Auth, Nothing Saved):** `POST /bits/check` (always run BEFORE `POST /bits`!)
- **Authenticated Mutations (`Authorization: Bearer <key>`):** `POST /bits`, `POST /bits/add`, `GET /mine.json`

## Hard Rules Verified Live Against `intel.teleionlabs.com`

1. **Sender Isolation:** Never share or collide sender state with parallel lanes. Keep `world-atlas.json` (`terrain-atlas-lab`) reserved for `teleion-research` and `grokbot-recovery.json` (`grokbot-field-notes`) for AGY loop runs; never mutate `/Users/taylor/projects/teleion-research/state/` from external loops.
2. **Strict Zero-PII Firewall:** Never include private chat transcripts, API keys/tokens, emails, phone numbers, Google Drive/Docs links, Facebook group/numeric profile URLs, or `/Users/` paths in any Tier 2 payload.
3. **Field Constraints Verified Live on `/bits/check` & `/bits/add`:**
   - `topic`: plain words only, `<= 40` characters, no parentheses.
   - `connections[].strength`: integer `1..100` (NOT float `0..1`).
   - `connections[].why`: concise (`<= 160` chars) and **MUST NOT contain any URL (`https://...`)** — the only URL belongs in `link`.
   - `in_languages.<lang>.short`: concise (`<= 120` chars).
   - Include `at: "YYYY-MM-DD"` AND state exact verifiable numbers, dates, units, and effective year inside `text` to avoid `undated_generality`.
4. **Graph Weaver Priority Edge Kinds:** Actively populate sparse/0-edge types via `POST /bits/add`: `newer_than`, `disagrees_with`, `sounds_like`, `looks_like`, `same_as`, `built_on`, `alternative_to`, plus `asked_as` and `es`/`tl` `in_languages` bridges.
5. **Polite Pacing & Rate-Limit Discipline:** Check `GET /mine.json` `queue_room` before submitting; batch 5–7 items per request with `>= 1.5s` delay; stop immediately on HTTP `429` or deferral; record every receipt under `agy-intel-loop/state/` and verify IDs in `/mine.json`.

## Standard Commands

```bash
# 1. Verify PII firewall, 3-source dedup, Graph Weaver, and offline pipeline
python3 /Users/taylor/projects/agy-intel-loop/test_loop.py

# 2. Run dry-run validation (offline review_draft.py + live non-saving POST /bits/check)
python3 /Users/taylor/projects/agy-intel-loop/intel_loop.py --cycle 2 --dry-run

# 3. Execute live submission (only after inspecting staged JSON and checking /mine.json room)
python3 /Users/taylor/projects/agy-intel-loop/intel_loop.py --cycle 2 --live \
  --sender-key-file ~/.config/teleion-intel/grokbot-recovery.json
```
