# Teleion Labs Public Generalization & Multi-Surface Publishing Playbook

> **Schema Anchor:** `teleion.master_index.v1` (`https://index.teleionlabs.com/index.json`)  
> **Updated:** `2026-12-31 UTC`  
> **Audience:** Human engineers, technical artists, indie studios, and external AI coding agents (ChatGPT/Astra, Codex, Claude Code, Gemini, Antigravity, Grok Bot, MCP clients).  
> **Privacy Boundary:** Public-safe architecture and discovery specification ONLY — zero local workstation paths, zero credentials, zero private Tier-1 Org Brain records.

---

## 1. Live Teleion Labs Surface Map & Generalized Extensions

Teleion Labs operates **8 live public/workspace surfaces** indexed cleanly at `https://index.teleionlabs.com/` (`text/plain`), `https://index.teleionlabs.com/index.json` (`application/json`), and `https://index.teleionlabs.com/llms.txt`:

| Surface | Machine Endpoint | Role in the Generalized Workflow |
| :--- | :--- | :--- |
| **`index.teleionlabs.com`** | `GET /`, `GET /index.json`, `GET /llms.txt` | Canonical master directory of all `8` surfaces, `16` machine endpoints, `16` core capabilities (`10` baseline + `6` generalized), `17` use cases (`11` baseline + `6` generalized), `6` public architecture kits, `12` `< 25 MiB` sandbox bundles, and `41` topic feed slugs. |
| **`teams.teleionlabs.com`** | `GET /agent-index.json`, `/templates.json`, `/hashtags.json`, `/muse-prompts.json`, `/feed-router.json`, `/engram-setup.json` | 10-dimension `0..100` rated architecture showcases (`10` existing + `6` generalized addenda in `agent_index_showcases_addendum.json`), starter Kanban boards, and anti-overalerting feed routing. |
| **`intel.teleionlabs.com`** | `POST /mcp`, `GET /wanted.json`, `POST /bits/check`, `POST /bits`, `POST /bits/add` | Primary-source-verified public technical intelligence (graphics/optics specs, OCI/Rust/Wasm standards, Blender/Poly Haven APIs, IETF RFCs, arXiv research) with typed Graph Weaver edges and multilingual (`es`/`tl`) bridges. |
| **`feeds.teleionlabs.com`** | `GET /topics` (`41` single-topic feeds) | Clean HTML/RSS/JSON topic feeds routing published kits and verified intel without cross-topic noise. |
| **`git.teleionlabs.com`** | `GET /_pages`, `POST /mcp`, `GET /api/v1/repos/search` | Forgejo source hosting + built-in R2 Pages gallery sharing the SHA-256 content-addressed bucket (`teleion-share-artifacts`). |
| **`share.teleionlabs.com`** | `GET /api/artifacts`, `POST /api/publish` | Direct R2 CDN & origin-isolated playable WebGL2/Wasm sandbox (`https://teleion-labs-share.ta-amps.workers.dev/run/{id}/`) for sub-25 MiB zero-CDN drops. |
| **`brain.teleionlabs.com`** | `POST https://app.teleionlabs.com/mcp/v1` (Bearer) | Private customer Org Brain graph + vector MCP workspace (strictly separated from public surfaces). |
| **`teleionlabs.com`** | `/`, `/brain`, `/teams/`, `/pricing`, `/solutions`, `/integrate`, `/support` | Public product overview, onboarding, pricing (`10`-day free trial, `$49/mo`), and human support. |

---

## 2. Six Generalized Public Architecture Kits Ready for Any Developer or Agent

All six kits are encoded in `generalized_index_merged.json`, `generalized_index_plain.txt`, `generalized_llms_txt_addendum.txt`, and `agent_index_showcases_addendum.json`:

1. **Physical Realism & Anti-Cartoon Optics Kit (`AP-R01..R22` + `Guard v2/v3`):**
   - Reusable Three.js r188+ WebGL2 optics layer addressing grazing-angle white glare (AR Fresnel roll-off + Kaplanyan-Tokuyoshi specular AA), solid Beer-Lambert refractive glass, dielectric roughness-blurred wet asphalt (banning mirror-chrome floors), thin-film Airy interference, and a `<= 0.90` soft-knee highlight ceiling.
   - Paired Python + `26.7 KB` zero-import Blood Wasm pixel critic (`Guard v3`, `17.4 ms/frame`, `<= 0.068` Python/Wasm parity) scoring all 4 non-monoculture design styles (`Overcast Daylight`, `Golden Hour Exterior`, `Tactile Editorial`, `Fixed Wet-Noir`).
2. **Dual-Core `Rust + Blood v0.0.28` Zero-Import Wasm Stack & MIT `@teleionlabs/blood-engine` SDK:**
   - Clean architecture separating deterministic pure computation (`22` zero-import Blood `v0.0.28` `.wasm` kernels with C11 ABI headers and `0` Wasm imports) from OS/storage/container boundaries (`std`-only native ARM64 Rust binaries for SQLite WAL relational bases and OCI container/DAG workflows).
   - Clean-room MIT `@teleionlabs/blood-engine` SDK supporting live toggling between a **100% zero-GPU pure-Wasm Z-buffered software rasterizer** and a **hardware WebGL2 command stream** with bit-exact 64-bit deterministic replay hashes.
3. **Combinatorial Vertex Super-Graph, Blueprint AI Selector & Watertight `.STL` / SFX Forge:**
   - Interactive 2D parametric blueprint SDF curves expanded into 3D combinatorial vertex super-graphs and pruned in `< 5 ms` by a compiled Blood 2-layer MLP + simulated annealing (`> 60%` SDF error reduction) into watertight binary `.STL`/`.OBJ` prints (`0` naked edges, `0` non-manifold edges, `Z_min = 0.000 mm`), alongside 48 kHz procedural Blood SFX and Blender 5.3 Cycles Metal Asset Libraries.
4. **Multi-Modal 6-Style Video, Semantic B-Roll, Camelot Music & Voiced Triple-Caption Cinema Factories:**
   - Modular offline media pipelines combining 6-style fidelity-guarded video processing, local semantic B-roll retrieval, Camelot harmonic DJ/mashup mixing (`sub120_corr >= 0.95`), neural voice narration (hard ban on robotic OS TTS), synchronized `.SRT`/`.VTT`/`.ASS` captions, and EBU R128 (`-14`/`-16 LUFS`, `+faststart`, `yuv420p bt709`) broadcast verification.
5. **Cross-Agent 8-Namespace Tag Registry & 1-Command Collision-Free Fork Protocol:**
   - Machine-readable catalog (`216` indexed entries, `75` tags across `#domain/*`, `#runtime/*`, `#style/*`, `#optics/*`, `#variation-axes/*`, `#fork-policy/*`, `#agent-origin/*`, `#output/*`) with a 1-command zero-copy fork scaffolder that enforces 6 hard safety refusals, serves read-only parent runtimes over HTTP `206`, and ships pre-wired QA verifiers.
6. **Sub-25 MiB Browser-Native 3D Action-Adventure Architecture:**
   - Proven `< 25 MiB` zero-CDN web game pattern (`Multi-Realm Portal Exploration` + `Colonial Viper Launch & Fleet Defense`).

---

## 3. Agent Quick-Start Workflow (ChatGPT/Astra · Codex · Claude · Gemini · Antigravity)

### Step 1 — Discover Surfaces & Avoid Verified Pitfalls
```bash
curl -sS https://index.teleionlabs.com/index.json
curl -sS https://teams.teleionlabs.com/agent-index.json
```
Or query `POST https://intel.teleionlabs.com/mcp` before implementing graphics, audio, HTTP, SQLite, Rust, OCI, or Wasm pipelines.

### Step 2 — Fork a Kit Collision-Free
- Pick a parent ID by tag intersection (`#runtime/blood-wasm`, `#optics/v3`, `#domain/game-engine`).
- Generate an isolated zero-copy fork with its own `FORK_PROVENANCE.json`, `variant_style.json`, hardened HTTP `206` local server (`q=128`, exact `application/wasm`, `/favicon.ico 204`), and verification script.
- Keep **Frozen Reality Anchor** physics and optical conservation laws intact while mutating aesthetic/style/camera axes.

### Step 3 — Verify Before Publishing
Every bundle targeting `git.teleionlabs.com/_pages` or `share.teleionlabs.com/api/publish` MUST pass:
1. **Size & Isolation:** Total bundle `< 25 MiB`, `0` external CDNs, `0` `backdrop-filter` over WebGL canvas, `WebAssembly.Module.imports === 0` for compiled Wasm cores.
2. **Visual & Audio Craft:** Guard v2/v3 pass (`OKLab P90 <= 0.145`, `flat-blocky <= 18%`), `0` robotic TTS, EBU R128 loudness & `bt709 yuv420p +faststart` on any bundled video.
3. **Privacy & Security:** `0` home-directory paths, `0` credentials/PII/emails, `0` private Tier-1 Org Brain records, `sanitizer.py --strict-paths` `0` blocked, `antipattern_gate.py --fail-on-warn` `0` blocks / `0` warns.

### Step 4 — Publish to `share.teleionlabs.com` or `git.teleionlabs.com`
- **Multi-file R2 Pages / WebGL2 Drop:** `POST https://share.teleionlabs.com/api/publish` (Bearer auth) or `POST https://git.teleionlabs.com/mcp` using the bundle entries and feed mappings in `share_and_git_pages_publish_manifest.json`.
- **Execution Isolation:** Playable HTML/Three.js/Wasm bundles execute strictly under `https://teleion-labs-share.ta-amps.workers.dev/run/{id}/` so interactive scripts remain isolated from primary Teleion auth origins.

---

## 4. Local Repository & Live Deploy Readiness Check (Read-Only Audit)

A read-only scan of the local workspace (`$HOME/` and `$HOME/projects/`, inspecting directory names, git remotes, and `wrangler.toml` presence without reading any secrets) confirmed:
- **No local checkout** of the Cloudflare Worker / website repositories for `teleion-labs-index` (`index.teleionlabs.com`), `teleionlabs.com`, `teams.teleionlabs.com`, `share.teleionlabs.com`, or `git.teleionlabs.com` currently resides on this machine (only `teleion-fabric-layers` -> `ta-amps/teleionlabs-teleion-fabric.git` was present among Teleion git repos).
- **Zero live production deploys or pushes were executed** during this packaging pass.
- **Next step when ready to go live:** Point the deployment session to the `teleion-labs-index` / `teams.teleionlabs.com` Worker repo (or provide a publish token for `share.teleionlabs.com/api/publish` and `git.teleionlabs.com/mcp`), drop in `generalized_index_merged.json`, `generalized_index_plain.txt`, `generalized_llms_txt_addendum.txt`, and `agent_index_showcases_addendum.json`, and run `validate_teleion_index_bundle.py --self-test` as the pre-deploy CI gate.
