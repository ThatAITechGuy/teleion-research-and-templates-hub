# Open PR Readiness & `teleion-flagship-intel-bits` 1,434 Broken-Link Repair Report

- **Audit Date:** `2026-12-27`
- **No Unilateral Merges / No Direct Push to `main`:** Read-only inspection + dry-run verified local repair tooling.

---

## 1. Status of All 5 Open S02 GitHub Pull Requests (+ 2 Sibling PRs)

All 7 open PRs were verified live on `2026-12-27` via the GitHub REST API (`mergeable`, `mergeable_state`, `head.sha`, `changed_files`) and live PR web pages (HTTP 200), cross-checked against `runs/day01/prs.json` and `discovery/checks/github-review.jsonl`:

| Origin | Repository & PR | Head SHA (Verified Live) | State / Mergeable | Files / Commits | CI / Workflow Status | Reviews / Comments | Merge Readiness |
|---|---|---|---|---:|---|---:|---|
| **S02 #1** | [`universal-domain-harness-and-intel-fleet#1`](https://github.com/Amarel-Taylor-Scott/universal-domain-harness-and-intel-fleet/pull/1) | `3efa22856d67` (matches `prs.json`) | `open` · `mergeable=True` (`clean`) | 24 files · 4 commits (+1,891 / -0) | **`verify`: completed / `success`** (live check-run confirmed) | 0 / 0 | **READY FOR USER REVIEW & MERGE** |
| **S02 #2** | [`worldsmith#1`](https://github.com/Amarel-Taylor-Scott/worldsmith/pull/1) | `b4470a538401` (matches `prs.json`) | `open` · `mergeable=True` (`clean`) | 5 files · 1 commit (+208 / -0) | No repo workflow configured (`[]`); 40-seed local determinism test verified | 0 / 0 | **READY FOR USER REVIEW & MERGE** |
| **S02 #3** | [`awesome-real-time-graphics#1`](https://github.com/Amarel-Taylor-Scott/awesome-real-time-graphics/pull/1) | `e06fbd589dbc` (matches `prs.json`) | `open` · `mergeable=True` (`clean`) | 17 files · 3 commits | No repo workflow configured (`[]`); C++ gallery + 6/6 WebGL context-loss tests verified locally | 0 / 0 | **READY FOR USER REVIEW & MERGE** |
| **S02 #4** | [`teleion-pbr-texture-and-blender-forge#1`](https://github.com/Amarel-Taylor-Scott/teleion-pbr-texture-and-blender-forge/pull/1) | `69b60e833509` (matches `prs.json`) | `open` · `mergeable=True` (`clean`) | 3 files · 1 commit | **GitHub Actions CI `success`** (47/47 unit tests green, run `52102837338`) | 0 / 0 | **READY FOR USER REVIEW & MERGE** |
| **S02 #5** | [`awesome-real-time-graphics#2`](https://github.com/Amarel-Taylor-Scott/awesome-real-time-graphics/pull/2) | `fde0beeda3f9` (matches `prs.json`) | `open` · `mergeable=True` (`clean`) | 3 files · 1 commit | No repo workflow configured (`[]`); 8/8 tests pass on Three.js r180 & r188 | 0 / 0 | **READY FOR USER REVIEW & MERGE** |
| *Sibling* | [`teleion-flagship-intel-bits#1`](https://github.com/Amarel-Taylor-Scott/teleion-flagship-intel-bits/pull/1) | `8621e9099ef8` | `open` · `mergeable=True` (`clean`) | 5 files · 4 commits | Docs/contribution guidance PR from `field-decisions` pass | — | Open, mergeable (`clean`) |
| *Sibling* | [`universal-domain-harness-and-intel-fleet#2`](https://github.com/Amarel-Taylor-Scott/universal-domain-harness-and-intel-fleet/pull/2) | `ebe97d76439f` | `open` · `mergeable=True` (`clean`) | 10 files · 1 commit | Permit matching & decision studies PR from `field-decisions` pass | — | Open, mergeable (`clean`) |

**Note on `awesome-real-time-graphics#1` and `#2`:** Both PRs are `mergeable=True` (`clean`) and touch separate directories (`map-motion` / `gallery` vs `video-reference-to-threejs`), so they will not conflict when merged in either order. Similarly, `universal-domain-harness-and-intel-fleet#1` and `#2` touch distinct paths (`docs/research-queue/` vs `docs/studies/field_decisions/`).

---

## 2. Forensic Audit of All `1,434` Unresolved Links in `teleion-flagship-intel-bits`

Audited against all 14 SHA-256-verified item shards (`graph/items.jsonl` + `graph/part-02.jsonl`..`part-14.jsonl` = **`27,834` items**) and `graph/connections.jsonl` (**`24,764` edges**):

- **Baseline Graph Integrity:**
  - `20,301` edges resolve to local item IDs
  - `3,029` edges resolve to external `https://` URLs
  - `0` edges have missing `from` IDs
  - **`1,434` edges (`5.79%`) fail to resolve**, pointing to **`270` distinct non-existent target IDs**.

### Exact 7-Bucket Root-Cause Breakdown (`100.0%` Accounted For)

| Bucket | Missing Target IDs | Broken Edges | % of Broken | Root Cause | Verified Deterministic Fix |
|---|---:|---:|---:|---|---|
| **1. `infhub:cca-bibliography-index`** | 1 | **793** | 55.3% | Omitted hub catalog index node referenced by 793 `infhub:*` bibliography entries (`belongs_to`). | Add 1 canonical hub node `infhub:cca-bibliography-index` to `graph/part-14.jsonl` (linking `Amarel-Taylor-Scott/common-capability-actions`). |
| **2. `ohh:index:pipelines`** | 1 | **338** | 23.6% | Every other OHH category (`adapters`, `benchmarks`, `datasets`, `harnesses`, `knowledge-packs`, `logic-packs`, `patterns`, `personas`, `processors`, `rubrics`, `rule-packs`, `tools`) has its `ohh:index:<cat>` node — `pipelines` was omitted (337 `belongs_to` + 1 `about`). | Add 1 canonical hub node `ohh:index:pipelines` to `graph/part-14.jsonl` (exact schema of `ohh:index:adapters`, plus `part_of -> ohh:catalog:overview`). |
| **3. `ietf:rfc<N>`** | 252 | **262** | 18.3% | `newer_than` edges pointing to older obsoleted RFCs outside the 1,200-RFC shard slice (`252/252` match `^ietf:rfc(\d+)$`). | Deterministically rewrite target to canonical RFC Editor URL `https://www.rfc-editor.org/rfc/rfc<N>` (matching the 3,029 existing HTTPS edges). |
| **4. `indie-code:*`** | 11 | **33** | 2.3% | `alternative_to` edges pointing to unindexed `*-record` (`algoreel`, `datareel`, `mathreel`, `physicsreel`, `quizreel`, `statreel`) and `web-animation` sub-modules. | Rewrite targets to verified canonical `https://github.com/Amarel-Taylor-Scott/<repo>` repository URLs. |
| **5. `saas:*`** | 3 | **6** | 0.4% | `alternative_to` edges to `saas:wave` (2), `saas:housecall-pro` (2), `saas:janeapp` (2) which are not in the 30-item `saas:*` slice. | Rewrite targets to verified canonical pricing HTTPS URLs (`waveapps.com`, `housecallpro.com`, `jane.app`). |
| **6. `osssaas:supabase`** | 1 | **1** | 0.1% | `osssaas:pocketbase alternative_to osssaas:supabase` (absent from 26-item `osssaas:*` slice). | Rewrite target to `https://github.com/supabase/supabase`. |
| **7. `searchdir:cli:4-quadrant-query-planner`** | 1 | **1** | 0.1% | `searchdir:tool:live-multilingual-probe part_of searchdir:cli:4-quadrant-query-planner` (`query_planner.py` exists in repo tree!). | Rewrite target to `https://github.com/Amarel-Taylor-Scott/teleion-flagship-intel-bits/blob/main/directories/agent-search-engines/query_planner.py`. |
| **TOTAL** | **270** | **1,434** | **100.0%** | — | **`0` remaining unresolved edges** |

---

## 3. Verified Dry-Run Output & Ready-to-Run PR Script

- **Repair Script:** [`repair_flagship_links.py`](file://<WORKSPACE>/projects/teleion-research/runs/flagship-link-repair/repair_flagship_links.py)
- **Verified Dry-Run Receipt:** [`dry-run-report.json`](file://<WORKSPACE>/projects/teleion-research/runs/flagship-link-repair/dry-run-report.json)
  - **Before:** `27,834` items · `24,764` edges (`20,301` local, `3,029` HTTPS, **`1,434` unresolved / `270` distinct missing IDs**)
  - **After:** `27,836` items (`part-14.jsonl`: 1,964 → 1,966 rows, <= 1,990 shard cap) · `24,765` edges (`21,433` local, `3,332` HTTPS, **`0` missing `from`, `0` missing `to`, `0` unhandled**)

### Applying as a Focused PR (Once `gh auth login` Is Authenticated)
```zsh
git clone https://github.com/Amarel-Taylor-Scott/teleion-flagship-intel-bits.git /tmp/flagship-repair
cd /tmp/flagship-repair
git checkout -b fix/resolve-1434-dangling-graph-links
python3 <WORKSPACE>/projects/teleion-research/runs/flagship-link-repair/repair_flagship_links.py \
  --repo-dir /tmp/flagship-repair --apply --report-out repair-report.json
# Update MANIFEST.json SHA-256 hashes for graph/part-14.jsonl & graph/connections.jsonl, verify diff, push branch & open PR!
```
