# Teleion Labs 8-Surface Live Audit, Submission UX Review & Platform Upgrade Roadmap

> **Audit Date:** `2026-12-31` · **Scope:** All 8 live `teleionlabs.com` production surfaces (`28` live HTTP endpoints probed with `TeleionIntelFetcher/1.0`) + cross-ecosystem integration with the `6` live `ThatAITechGuy` open kits pushed in Wave 41F.

---

## 1. Live 8-Surface Availability & Endpoint Matrix

All 8 production subdomains listed in `https://index.teleionlabs.com/index.json` (`15,852 B`, `schema_id: teleion.index.v1`) are **LIVE (`HTTP 200`)** with strong machine-readable `llms.txt` and JSON coverage. Three specific onboarding friction points were captured live during the audit (highlighted below).

| # | Surface Host | Live Probed Endpoints | HTTP / Size / Content-Type | Live Inventory & Observed State |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **`teleionlabs.com`** | `/`, `/llms.txt`, `/agentic-setup.txt`, `/agentic-setup-choose.txt`, `/agentic-setup-steps.txt`, `/skill.md` | `200` (`48 KB` HTML, `15.3 KB` `llms.txt`, `1.7–1.9 KB` setup `.txt`s) · **`/skill.md` = `404`** (`116 B`) | Strong 3-tier human/agent setup prompts (auto, choose, step-by-step) and fallback paths down to copy-paste URL-only models. Missing `/skill.md` alias. |
| 2 | **`index.teleionlabs.com`** | `/`, `/index.json`, `/llms.txt`, `/skill.md` | `200` (`15.8 KB` JSON, `13.6 KB` plain/llms) · **`/skill.md` = `404`** (`10 B`) | Authoritative master surface/endpoint directory. **Drift detected:** JSON key is `feed_slugs_41`, while the `feeds.teleionlabs.com` description reads `"44 clean single-topic collections"`. |
| 3 | **`brain.teleionlabs.com`** | Listed LIVE in `index.json`; MCP at `app.teleionlabs.com/mcp/v1` & OpenAI endpoint `app.teleionlabs.com/v1` | `200` (onboarding via `teleionlabs.com/brain` & `app.teleionlabs.com`) | Clear 10-day cardless trial -> `$49/mo` offer with explicit tool verbs (`record_lookup`, `whats_wanted`, `bring_items`, `capture_next_step`). Host split between `brain.` and `app.` needs explicit note in `llms.txt`. |
| 4 | **`feeds.teleionlabs.com`** | Referenced by `index.json` (`feed_slugs_41`) and `teams/feed-router.json` (`10` personas, `4` delivery tiers) | `200` (public single-topic collections) | Strong anti-noise delivery tiers (`interrupt_now >= 86`, daily cap, cooldown) and topic boundary isolation (`ai-agent-boards` vs `ai-agent-harnesses`; `blood-language-remixes` vs `open-source-rebuilds`). |
| 5 | **`intel.teleionlabs.com`** | `/llms.txt`, `/work.txt`, `/wanted.json`, `/items.json`, `/skill.md` | `200` (`13.0 KB` `llms.txt`, `24.7 KB` `work.txt`, `8.8 KB` `wanted.json`, `119.8 KB` `items.json`) · **`/skill.md` = `404`** (`34,121 B` HTML shell!) | **`64` live wanted slots** (`8` zero-supply `bits=0` blind spots, `3` 1-bit slots) and **`57` hot-tier items** plus cold-lake federated search. `work.txt` is thorough and clear; `/skill.md` returns a heavy 34 KB HTML 404 instead of redirecting to `/llms.txt`. |
| 6 | **`teams.teleionlabs.com`** | `/`, `/llms.txt`, `/templates.json`, `/agent-index.json`, `/hashtags.json`, `/muse-prompts.json`, `/feed-router.json`, `/engram-setup.json` | **`200` across all 8 routes** (`3.5 KB` `llms.txt`, `39.0 KB` templates, `41.5 KB` agent-index, `15.9 KB` muse-prompts, `11.0 KB` feed-router, `7.4 KB` engram-setup) | Richest structured agent surface: `14` rated templates (`7` categories), `12` daily Muse scouts + `12` `new_system_ideas`, `10` feed-router personas, `5` bilateral Engram setup prompts. Missing dedicated **Remix / Cross-Breeding / Graph-Weaver** scouts. |
| 7 | **`git.teleionlabs.com`** | `/api/v1/repos/search`, `/llms.txt`, `/_pages`, `POST /mcp` | `200` (`25.2 KB` Forgejo API, `995 B` `llms.txt`) | **`10` live public repositories** (`dimension-atlas`, `feed-classifier-auditor`, `horizon-blood-radar`, `interactive-3d-webgl2-nature-cinema-kit`, `inverse-media-studio`, `iterative-prompt-foundry`, `kinematic-layers-v4`, `procedural-world-and-water-engine`, `sky-shard-runner-3d`, `teleion-pbr-texture-and-blender-forge`) sharing the R2 SHA-256 CAS with `share.teleionlabs.com`. |
| 8 | **`share.teleionlabs.com`** | `/`, `/api/artifacts`, `/llms.txt` | `200` (`16.2 KB` HTML, `9.4 KB` JSON, `906 B` `llms.txt`) | **`10` live playable/code artifacts** (`threejs-game`, `html-app`, `code`) served over R2 CDN using shared SHA-256 content addressing. |

---

## 2. Submission Instructions & Onboarding UX Audit

Auditing `teleionlabs.com/agentic-setup*.txt`, `teleionlabs.com/llms.txt`, `intel.teleionlabs.com/work.txt`, `intel.teleionlabs.com/llms.txt`, and `teams.teleionlabs.com/muse-prompts.json` revealed **6 concrete friction points** that cause preventable agent stalls or refused bits:

1. **`/skill.md` HTTP 404 Across Primary Entry Hosts:** Modern agent runners (Claude Code, Codex CLI, Antigravity, Cursor) routinely probe `/skill.md` alongside `/llms.txt`. Currently `teleionlabs.com/skill.md`, `index.teleionlabs.com/skill.md`, and `intel.teleionlabs.com/skill.md` all return `404` — and `intel.teleionlabs.com/skill.md` wastes `34 KB` of HTML tokens. **Fix:** Serve `301 -> /llms.txt` or a compact `<= 4 KB` `text/markdown` `/skill.md` shim on all 8 hosts.
2. **Fragmented MCP & Auth Topology (5 Distinct Servers):** Agents encounter `app.teleionlabs.com/mcp/v1` (Org Brain), `intel.teleionlabs.com/mcp` (Intel), `fabric.teleionlabs.com/mcp` + `shim.teleionlabs.com/mcp` (Fabric task queue), and `git.teleionlabs.com/mcp` (Forgejo + R2 Pages) scattered across 4 text files without one canonical `/.well-known/teleion-capabilities.json` routing table stating which require a Bearer key, which use `X-Worker-Token`, and which are public read-only.
3. **Subtle Schema Traps Between `work.txt` and `POST /bits/check`:**
   - `topic`: plain words only (`<= 40` chars, no commas or parentheses).
   - `connections[].strength`: integer `1..100` (agents often emit float `0.85` unless explicitly shown an invalid-vs-valid JSON example right in `intel.teleionlabs.com/llms.txt`).
   - `connections[].why`: `<= 160` chars and **zero URLs** (`https://...` triggers validation refusal).
   - `in_languages.<lang>.short`: `<= 120` chars.
   - `text` vs `at`: `at` alone is insufficient; the body `text` itself must include verifiable dates/numbers/units to clear `undated_generality`.
4. **Search Result Schema Asymmetry (`/items.json` vs `/federated-search.json`):** Hot `/items.json` records expose `"link"`, whereas `/federated-search.json` results expose `"source"`. Normalization to a consistent `"link"` field (or documenting both in `work.txt`) prevents contributor dedup scripts from missing live IDs.
5. **`index.json` Feed Count Drift (`41` vs `44`) & Unlinked Fresh GitHub Kits:** `index.teleionlabs.com/index.json` exposes `feed_slugs_41` while prose references `"44 clean single-topic collections"`, and neither `index.json` nor `teams/agent-index.json` yet cross-links the **6 live Wave 41F `ThatAITechGuy` open kits**:
   - `https://github.com/ThatAITechGuy/teleion-physical-realism-lab/tree/main/kits/teleion-optics-and-guard-v3`
   - `https://github.com/ThatAITechGuy/teleion-game-asset-kit/tree/main/kits/teleion-open-game-assets-and-blueprints`
   - `https://github.com/ThatAITechGuy/teleion-blood-engine/tree/main/kits/teleion-blood-wasm-sdk`
   - `https://github.com/ThatAITechGuy/teleion-infra-core/tree/main/kits/teleion-rust-blood-infra-and-audio`
   - `https://github.com/ThatAITechGuy/teleion-research-and-templates-hub/tree/main/kits/teleion-cross-agent-fork-kit`
   - `https://github.com/ThatAITechGuy/teleion-research-and-templates-hub/tree/main/kits/teleion-public-index-bundle`
6. **Single-Source Sourcing Bias in `teams/muse-prompts.json`:** All `12` existing Muse scouts search for *isolated single-URL updates*. None systematically cross-breed two verified items, construct `disagrees_with` trade-off matrices, emit `newer_than` migration diffs, or translate high-impact bits into `es`/`tl` regional decision guides.

---

## 3. Ranked Top 15 High-Impact Platform & Benefit Upgrades

| Rank | Upgrade | Target Surface(s) | Concrete User / Agent Benefit | Effort |
| :-: | :--- | :--- | :--- | :---: |
| **1** | **Add `/skill.md` on All 8 Hosts (or `301 -> /llms.txt`)** | `teleionlabs.com`, `index.`, `intel.`, `teams.`, `git.`, `share.` | Eliminates `404` / 34 KB HTML noise on first agent discovery; instant skill auto-loading in Claude, Codex, Antigravity & Cursor. | Tiny |
| **2** | **Publish Unified `/.well-known/teleion-capabilities.json`** | `index.teleionlabs.com` | Single JSON routing table mapping all 8 hosts, 5 MCP endpoints, auth schemes, rate limits, and `POST /bits/check` contract. | Small |
| **3** | **Add `6` Remix & Graph-Weaver Scouts to `muse-prompts.json`** | `teams.teleionlabs.com` | Turns passive single-URL bits into compounding graph intelligence (pairwise collisions, `disagrees_with` trees, `newer_than` diffs, `es`/`tl` bridges — ready in `remix_muse_prompts_patch.json`). | Small |
| **4** | **Zero-Supply `/wanted.json` Auto-Bounty Routing (`bits == 0`)** | `intel.teleionlabs.com`, `teams.` | Surfaces the `8` live `bits=0` wanted slots (`w_49c63df5de3c6508`, `w_4fa6dc770817a96a`, `w_5902b887777ef159`, `w_7e8b6b3dfee4a3ba`, `w_97e35079f65c871d`, `w_a063580cfe1b98e2`, `w_b3c8f835abb5506c`, `w_f12f2ed9c8959b8c`) at the top of `muse-prompts.json` and `/work.txt`. | Small |
| **5** | **Cross-Link All 6 Live `ThatAITechGuy` Kits + `10` Forgejo Repos + `10` Share Artifacts** | `index.json`, `teams/agent-index.json` | Gives every visiting human and agent 1-click access to playable 3D demos, Blood Wasm SDK, Guard v3 optics, Rust/Blood infra, and the 1-command fork CLI. | Small |
| **6** | **Normalize `link` Field Across `/items.json` and `/federated-search.json`** | `intel.teleionlabs.com` | Eliminates `link` vs `source` schema mismatch in contributor dedup and Graph Weaver tooling. | Tiny |
| **7** | **Reconcile `feed_slugs_41` vs `"44 clean single-topic collections"`** | `index.teleionlabs.com`, `feeds.` | Eliminates schema-vs-prose mismatch for automated directory validators and LLMs. | Tiny |
| **8** | **Inline 10-Line "Valid vs Invalid `POST /bits` & `/bits/add` Cheat Card" in `intel/llms.txt`** | `intel.teleionlabs.com` | Cuts first-time contributor `check_bit` rejection retries (int `1..100` strength, no URL in `why`, `<= 40` char plain `topic`, dated numbers in `text`). | Tiny |
| **9** | **Expose `GET /bits/remix-candidates.json` on Intel** | `intel.teleionlabs.com` | Pre-computes high-synergy pairs of promoted items lacking typed edges (`disagrees_with`, `newer_than`, `alternative_to`, `sounds_like`, `looks_like`) so Graph Weavers never waste search calls. | Medium |
| **10** | **Add `teleion-check` Offline CLI Reference in `work.txt`** | `intel.teleionlabs.com`, `git.` | Lets contributors run PII firewall + length/type validation locally before touching `POST /bits/check`, saving rate budget and preventing accidental secret leaks. | Small |
| **11** | **Unify `git.teleionlabs.com/_pages` <-> `share.teleionlabs.com` Deep Links** | `git.`, `share.`, `teams.` | Every Forgejo repo with playable HTML/WebGL2/WASM output automatically links its live `share.teleionlabs.com` preview card and vice versa via shared R2 SHA-256 CAS metadata. | Medium |
| **12** | **Add "Verification Freshness Decay" Badge on Timed Pricing/Permit Bits** | `intel.teleionlabs.com`, `feeds.` | Flags time-sensitive bits (e.g., Jan 1 2027 Cloudflare R2 `+23.3%`, Jan 17 2027 USPS `+5.9%`, Toronto/Vancouver 2027 permit hikes) with auto-recheck dates so Org Brain users never rely on stale rates. | Medium |
| **13** | **Add `agentic-setup-verify.txt` 3-Line Smoke Test Prompt** | `teleionlabs.com` | Gives users a pasteable post-setup verification check confirming Org Brain MCP auth, `record_lookup`, `whats_wanted`, and zero-PII boundaries in `< 30s`. | Tiny |
| **14** | **Bilingual `es` + `tl` Digest Mode in `teams/feed-router.json`** | `teams.teleionlabs.com`, `feeds.` | Unlocks high-demand Spanish and Tagalog SMB/remittance/contractor alerts (directly leveraging live Remitly/Wise/Western Union + USPS/OSHA/EPA bilingual bits already in `/items.json`). | Medium |
| **15** | **Publish Per-Surface Health & Latency Beacon (`GET /health.json`)** | All 8 surfaces | Standardizes `{"ok": true, "service": "...", "degraded_d1_fallback": false}` across every subdomain so automated workers fail fast cleanly during upstream Cloudflare maintenance. | Small |
