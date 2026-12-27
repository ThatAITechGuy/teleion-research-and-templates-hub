# macOS Workstation & Teleion System Setup Snapshot (Sanitized)

- **Snapshot Date (UTC):** `2026-12-27`
- **Sanitization Guarantee:** Zero API keys, zero OAuth tokens, zero passwords, zero personal emails, zero private Google Drive IDs/URLs. All absolute home paths are parameterized as `$HOME`.
- **Host OS & Architecture:** macOS `27.2.1` (Build `26B131`, `arm64` Apple Silicon)

---

## 1. Core CLI Toolchain

| Tool | Version / Status | Install Location / Notes |
|---|---|---|
| **Python 3** | `Python 3.15.0` (default) | `/opt/homebrew/bin/python3` (Homebrew also has `python@3.9`, `python@3.10`, `python@3.14`, `python@3.15`) |
| **Node.js** | Workspace-local portable builds (no global PATH `node`) | Portable `darwin-arm64` bundles in project `.tools/` dirs (`v24.22.2`, `v24.22.3`, `v26.13.0`); install via `brew install node` on a fresh machine |
| **FFmpeg** | `9.0.2` (Apple clang 15, x264/x265/svt-av1/dav1d/libvpx/libvmaf/opus/lame) | `/opt/homebrew/bin/ffmpeg` |
| **rclone** | `v1.75.2` (`darwin 27.2.1`, 64-bit) | `/opt/homebrew/bin/rclone` |
| **GitHub CLI (`gh`)** | `2.108.0` (`2026-12-16`) | `/opt/homebrew/bin/gh` |
| **Git** | `2.50.1` | `/opt/homebrew/bin/git` |
| **Homebrew** | `7.0.22` | `/opt/homebrew/bin/brew` |

### Key Homebrew Packages

- **Core Dev & Infra Formulae:** `gh`, `git`, `libgit2`, `go`, `rust`, `llvm`, `cmake`, `meson`, `ninja`, `pkgconf`, `terraform`, `cloudflared`, `bore-cli`, `jq`, `ripgrep`, `tree`, `wget`, `exiftool`, `sqlite`, `protobuf`, `z3`, `opencode-v2`
- **Python & Media Formulae:** `python@3.9`, `python@3.10`, `python@3.14`, `python@3.15`, `ffmpeg`, `rclone`, `x264`, `x265`, `svt-av1`, `dav1d`, `libvpx`, `libvmaf`, `opus`, `lame`, `mpg123`, `sdl2-compat`, `sdl3`, `openssl@3`, `openssl@4`, `zstd`, `lz4`, `brotli`, `xz`
- **Desktop & CLI Casks:** `antigravity`, `antigravity-cli`, `codex`, `zcode`, `visual-studio-code`, `blender`, `docker-desktop`, `gcloud-cli`

> **Homebrew Git Push Tip (macOS):** Homebrew's system `gitconfig` sets `credential.helper=osxkeychain` and defaults `http.postBuffer` to `1 MiB`, which can cause curl HTTP 401 rewind failures on larger HTTPS packs. Configure repo-local `http.postBuffer=104857600`, `http.version=HTTP/1.1`, and pass `-c credential.helper= -c credential.https://github.com.helper=!/opt/homebrew/bin/gh auth git-credential` when pushing.

---

## 2. Configured `rclone` Remotes (`rclone listremotes` Only)

> **Security Note:** Remote names below come strictly from `rclone listremotes`. `rclone.conf` is NEVER read or committed; recreate credentials interactively with `rclone config` (and configure a personal Google Cloud OAuth `client_id` for `gdrive:` to avoid shared-client Drive quota throttling).

| Remote Name | Intended Role |
|---|---|
| `gdrive:` | Primary Google Drive archive & media offload remote (`media-offload`, `mac-drive-sync`) |
| `laptop-s3:` | S3-compatible object storage backup remote |
| `awsbackup:` | Secondary AWS backup remote |

---

## 3. macOS LaunchAgents (`$HOME/Library/LaunchAgents/*.plist`)

> Parameterized credential-free `.plist.template` definitions for core Teleion daemons live in `templates/launchagents/` (`com.teleion.mac-drive-sync.plist.template`, `com.teleion.media-offload.plist.template`, `com.teleion.intel-local-brain.plist.template`).

| Plist Filename | Label | Schedule / Trigger | Loaded (`launchctl`) | Sanitized Purpose |
|---|---|---|---|---|
| `ai.teleion.kaggle.trace-promotion.once.plist` | `ai.teleion.kaggle.trace-promotion.once` | `RunAtLoad=True` (one-shot) | Loaded (exit `1`) | Runs `$HOME/projects/omni-kaggle-testbed/long_edit/publish_trace_study.py promotion` |
| `com.omninode.kaggle-weight-campaign.plist` | `com.omninode.kaggle-weight-campaign` | `RunAtLoad=True`, `KeepAlive=True` | Running | Runs `$HOME/projects/omni-kaggle-testbed/long_edit/campaign_controller.py` |
| `com.omninode.kaggle-weight-comparisons.plist` | `com.omninode.kaggle-weight-comparisons` | `RunAtLoad=True`, every `43200s` (12h) | Loaded (exit `78`) | Runs `$HOME/projects/omni-kaggle-testbed/long_edit/campaign_comparisons.py` |
| `com.omninode.kaggle-weight-external.plist` | `com.omninode.kaggle-weight-external` | `RunAtLoad=True`, every `120s` | Loaded (exit `78`) | Runs `$HOME/projects/omni-kaggle-testbed/long_edit/campaign_external_supervisor.py` |
| `com.taylor.mac-drive-sync.plist` | `com.taylor.mac-drive-sync` | `RunAtLoad=False`, every `1800s` (30m) | Loaded (idle `0`) | Periodic Drive sync & cache reclaim via `$HOME/projects/mac-drive-sync/syncctl run` |
| `com.taylor.media-offload.plist` | `com.taylor.media-offload` | `RunAtLoad=True`, every `600s` (10m) | Loaded (idle `0`) | Verified heavy-media Drive offload via `$HOME/projects/media-offload/offload.py run` |
| `com.teleion.media-offload-nov6-phase1.plist` | `com.teleion.media-offload-nov6-phase1` | `RunAtLoad=True`, `KeepAlive=True` | Not active | Historical Nov 6 frame offload worker under `omni-kaggle-testbed/Drive-Archive/` |
| `com.teleion.research-binary-archive-20261122.plist` | `com.teleion.research-binary-archive-20261122` | `RunAtLoad=True`, every `180s` | Loaded (idle `0`) | Research binary archival worker under `omni-kaggle-testbed/verification/` |
| `local.herma.history-contributor.plist` | `local.herma.history-contributor` | `RunAtLoad=True`, every `60s` | Loaded (idle `0`) | Runs `$HOME/projects/herma-history-2026-11-01/scheduled_worker.py` |
| `local.teleon.server.plist` | `local.teleon.server` | `RunAtLoad=True`, `KeepAlive=True` | Running | Local Teleon work-intake HTTP server (`server.py --open --port`) |
| `local.teleon.tunnel.plist` | `local.teleon.tunnel` | `RunAtLoad=True`, `KeepAlive=True` | Running | Local `cloudflared` quick tunnel forwarding `http://127.0.0.1:8788` |
| `com.brave.keystone.agent.plist` | `com.brave.keystone.agent` | Browser vendor updater | System/vendor | Brave browser update agent |
| `com.brave.keystone.xpcservice.plist` | `com.brave.keystone.xpcservice` | Browser vendor updater | System/vendor | Brave browser update XPC service |
| `com.google.GoogleUpdater.wake.plist` | `com.google.GoogleUpdater.wake` | Every `3600s` | System/vendor | Google software updater wake task |
| `com.google.keystone.agent.plist` | `com.google.keystone.agent` | Browser vendor updater | System/vendor | Google Keystone update agent |
| `com.google.keystone.xpcservice.plist` | `com.google.keystone.xpcservice` | Browser vendor updater | System/vendor | Google Keystone XPC service |

---

## 4. Installed AGY Skills (`$HOME/.gemini/config/skills/`)

| # | Skill Name | Purpose |
|---:|---|---|
| 1 | `article-to-story` | Convert web articles/essays into source-verified documentary `StoryPackage` bundles and HTML storyboard viewers |
| 2 | `book-chapter-to-story` | Adapt book chapters (plain text / Project Gutenberg) into dramatic episode storyboards with tension curves and audio maps |
| 3 | `github-project-to-story` | Convert GitHub repositories into Problem -> Architecture -> Benchmark -> Live Demo developer explainer storyboards |
| 4 | `github-teleion-publisher` | Audit, sanitize, stage, and publish Teleion local workspaces, curated repos, open PRs, and `graph/items.jsonl` Intel feeds |
| 5 | `neural-scene-look-vr` | Operate and extend `$HOME/Neural-Scene-Lab/` across Prism reconstruction, 10-Look Factory, DIBR VR Stereo 3D, and Colab GPU training |
| 6 | `newspaper-to-story` | Convert historical/modern newspaper articles or OCR scans into archival documentary storyboards with Ken Burns zoom boxes |
| 7 | `phonk-multilayer-studio` | Produce and QA procedural phonk stems, 60-minute continuous films, Fernwater v2, Full Race HUD/minimap videos, plates, and GLSL presets |
| 8 | `teleion-intel-contributor` | Research, verify, deduplicate, PII-firewall, and publish public bits & typed Graph Weaver edges to `intel.teleionlabs.com` with isolated Tier 1 local Org Brain |

---

## 5. Installed Codex Skills (`$HOME/.codex/skills/`)

| # | Skill Name | Category | Structure |
|---:|---|---|---|
| 1 | `apply-for-startup-credits` | Startup Credits | `SKILL.md`, `agents/` |
| 2 | `categorize-startup-perks` | Startup Credits | `SKILL.md`, `agents/`, `references/`, `scripts/` |
| 3 | `discover-startup-credits` | Startup Credits | `SKILL.md`, `agents/` |
| 4 | `pursue-startup-credits` | Startup Credits | `SKILL.md`, `agents/` |
| 5 | `reconcile-startup-credits` | Startup Credits | `SKILL.md`, `agents/`, `references/`, `scripts/` |
| 6 | `venture-campaign` | Venture Studio | `agents/`, `references/`, `scripts/` |
| 7 | `venture-company` | Venture Studio | `agents/`, `references/`, `scripts/` |
| 8 | `venture-knowledge` | Venture Studio | `agents/`, `scripts/` |
| 9 | `venture-research` | Venture Studio | `agents/`, `references/`, `scripts/` |
| 10 | `venture-scenarios` | Venture Studio | `agents/`, `scripts/` |
| 11 | `venture-studio` | Venture Studio | `agents/`, `references/`, `scripts/` |

*(Plus Codex-managed internal `.system/` directory.)*

---

## 6. Local Workspace Inventory Map (45 Audited Workspaces: 44 User Projects + Publisher Factory)

All local workspaces under `$HOME/projects/*` (40 directories) and top-level `$HOME/*` (5 directories), cross-checked against `PORTFOLIO_MANIFEST.json` and mapped to their public release repo, private backup repo, or active mirror target.

| # | Workspace | Path | Disposition | Target Repository | Private Mirror / Backup Notes |
|---:|---|---|---|---|---|
| 1 | `agent-operations-blueprint-2026-11-14` | `$HOME/projects/agent-operations-blueprint-2026-11-14` | `curated_public` | `teleion-burn-tokens-for-good-lab` | Public sanitized release (`.venv`, `.zip` excluded) |
| 2 | `agy-intel-loop` | `$HOME/projects/agy-intel-loop` | `curated_public` | `teleion-mac-ops-and-backup-kit` | Public sanitized release (`state/` excluded) |
| 3 | `alpha-101` | `$HOME/projects/alpha-101` | `curated_private` | `teleion-trading-and-osint-private` | Local post-offload directory skeleton; cross-ref `equity-research-signal-kit` & `stock-research` |
| 4 | `alpha-radar` | `$HOME/projects/alpha-radar` | `curated_private` | `teleion-trading-and-osint-private` | Local post-offload skeleton (only logs & >2 MiB `.gz` raw cache remain locally) |
| 5 | `baltor` | `$HOME/projects/baltor` | `existing_repo_sync` | `teleion-active-git-mirrors-private` | Existing public repos synced + clean local code/docs mirrored privately (artifacts excluded) |
| 6 | `burn-tokens-for-good-lab` | `$HOME/projects/burn-tokens-for-good-lab` | `curated_public` | `teleion-burn-tokens-for-good-lab` | Public sanitized release |
| 7 | `game-rendering-lexicon` | `$HOME/projects/game-rendering-lexicon` | `curated_public` | `teleion-game-rendering-lexicon` | Public sanitized release |
| 8 | `generation-research-2026-12-27` | `$HOME/projects/generation-research-2026-12-27` | `curated_public` | `teleion-public-data-and-story-lab` | Public sanitized release (`.zip` excluded) |
| 9 | `github-teleion-publisher` | `$HOME/projects/github-teleion-publisher` | `curated_public` | `teleion-research-and-templates-hub` | Master sanitizer, inventory, public & private backup publisher factory |
| 10 | `herma-history-2026-11-01` | `$HOME/projects/herma-history-2026-11-01` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/JSON archive (`.zip` & Drive links excluded) |
| 11 | `herma-history-worker` | `$HOME/projects/herma-history-worker` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized task scripts/docs/JSON archive (logs excluded) |
| 12 | `knowledge-distillation-2026-12-25` | `$HOME/projects/knowledge-distillation-2026-12-25` | `curated_public` | `teleion-research-and-templates-hub` | Public sanitized syntheses (raw chats/screenshots excluded) |
| 13 | `lumen-arcade-2026-11-06` | `$HOME/projects/lumen-arcade-2026-11-06` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs (`.tools/` Node bundle & `.openai/` excluded) |
| 14 | `mac-drive-sync` | `$HOME/projects/mac-drive-sync` | `curated_public` | `teleion-mac-ops-and-backup-kit` | Public sanitized release (`state/` & `config.json` excluded) |
| 15 | `media-offload` | `$HOME/projects/media-offload` | `curated_public` | `teleion-mac-ops-and-backup-kit` | Public sanitized release (`state/` excluded) |
| 16 | `motion-lab-2026-11-07` | `$HOME/projects/motion-lab-2026-11-07` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/specs (`.zip`, media, venvs, `node_modules` excluded) |
| 17 | `motion-lab-2026-11-08` | `$HOME/projects/motion-lab-2026-11-08` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/specs (`.zip`, media, venvs excluded) |
| 18 | `motion-lab-2026-11-08-studio` | `$HOME/projects/motion-lab-2026-11-08-studio` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/specs (`.zip`, media excluded) |
| 19 | `my-ml-platform` | `$HOME/projects/my-ml-platform` | `curated_private` | `teleion-trading-and-osint-private` | Local post-offload directory skeleton (`credentials/` & `venv/` strictly excluded) |
| 20 | `omni-kaggle-testbed` | `$HOME/projects/omni-kaggle-testbed` | `existing_repo_sync` | `teleion-active-git-mirrors-private` | Core labs & research scripts mirrored privately (venvs, `.tools/`, smoke dumps, `.zip` excluded) |
| 21 | `omnilayer-studio` | `$HOME/projects/omnilayer-studio` | `curated_public` | `teleion-omnilayer-look-studio` | Public sanitized release |
| 22 | `omnilayer-video-studio` | `$HOME/projects/omnilayer-video-studio` | `unmapped_review` | `teleion-legacy-labs-archive-private` | Active standalone git repo; review against `teleion-omnilayer-look-studio` |
| 23 | `opencode-osint-v2` | `$HOME/projects/opencode-osint-v2` | `curated_private` | `teleion-trading-and-osint-private` | Local post-offload directory skeleton |
| 24 | `phonk-studio` | `$HOME/projects/phonk-studio` | `curated_public` | `teleion-phonk-cinema-studio` | Public sanitized release (renders/WAV/MP4 excluded) |
| 25 | `research-operations` | `$HOME/projects/research-operations` | `curated_private` | `teleion-private-recovery-vault` | Sanitized code/markdown from `2026-10-22` snapshot |
| 26 | `story-harnesses` | `$HOME/projects/story-harnesses` | `curated_public` | `teleion-public-data-and-story-lab` | Public sanitized release |
| 27 | `teleion-fabric-layers` | `$HOME/projects/teleion-fabric-layers` | `existing_repo_sync` | `teleion-active-git-mirrors-private` | Active branch `feature/trace-guided-weight-edits` (5 commits ahead of `origin/main`) mirrored privately |
| 28 | `teleion-gallery-cinema-2026-11-09` | `$HOME/projects/teleion-gallery-cinema-2026-11-09` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/JSON (media & logs excluded) |
| 29 | `teleion-generation` | `$HOME/projects/teleion-generation` | `curated_public` | `teleion-public-data-and-story-lab` | Public sanitized release (`atlas/search/` & `.zip` excluded) |
| 30 | `teleion-intel-loop` | `$HOME/projects/teleion-intel-loop` | `curated_public` | `teleion-mac-ops-and-backup-kit` | Public sanitized release (`snapshots/`, `staged/` excluded) |
| 31 | `teleion-research` | `$HOME/projects/teleion-research` | `curated_public` | `teleion-research-and-templates-hub` | Public research queue, draft reviewer & public labs (`state/`, `private/` excluded) |
| 32 | `teleion-social-batch-2026-11-09` | `$HOME/projects/teleion-social-batch-2026-11-09` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/JSON (media & Drive links excluded) |
| 33 | `teleion-variant-lab-2026-11-09` | `$HOME/projects/teleion-variant-lab-2026-11-09` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/JSON (media & logs excluded) |
| 34 | `teleion-visual-studies-2026-11-06` | `$HOME/projects/teleion-visual-studies-2026-11-06` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/JSON (`renders/`, `.blend`, media, `.zip` excluded) |
| 35 | `teleion-volume-two-2026-11-06` | `$HOME/projects/teleion-volume-two-2026-11-06` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized code/docs/JSON (`renders/`, `.blend`, media excluded) |
| 36 | `teleion-worker` | `$HOME/projects/teleion-worker` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized worker & challenge code/docs/manifests (`.venv*`, `.tools/`, renders, receipts excluded) |
| 37 | `teleon-work-intake` | `$HOME/projects/teleon-work-intake` | `curated_private` | `teleion-private-recovery-vault` | Sanitized root Python/docs (`Runtime/` & `.sqlite*` strictly excluded) |
| 38 | `tensorart-library-2026-11-08` | `$HOME/projects/tensorart-library-2026-11-08` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized scripts/docs/metadata (image libraries & Drive links excluded) |
| 39 | `work-review-2026-10-19` | `$HOME/projects/work-review-2026-10-19` | `curated_private` | `teleion-private-recovery-vault` | Local post-offload directory skeleton (`before/`, `recovery/`, `research/`) |
| 40 | `work-review-2026-10-25` | `$HOME/projects/work-review-2026-10-25` | `curated_private` | `teleion-private-recovery-vault` | Sanitized scripts/reports/recovered-runtime (session dumps, `.sqlite`, `.tar.gz` excluded) |
| 41 | `Neural-Scene-Lab` | `$HOME/Neural-Scene-Lab` | `curated_public` | `teleion-neural-scene-lab` | Public sanitized release (`.zip`, `.mp4`, `node_modules` excluded) |
| 42 | `Grokbot-Lab-20261227` | `$HOME/Grokbot-Lab-20261227` | `curated_public` | `teleion-grokbot-harness-lab` | Public 157-card sanitized experiment lab |
| 43 | `Grokbot-Recovery-20261226` | `$HOME/Grokbot-Recovery-20261226` | `curated_private` | `teleion-private-recovery-vault` | Non-private scripts & docs ONLY (`private/`, symlinks, `Open.html` strictly excluded) |
| 44 | `file-forge` | `$HOME/file-forge` | `curated_private` | `teleion-legacy-labs-archive-private` | Sanitized config/CLI/docs (`.db*`, `.pid`, `.lock`, `.gz` excluded) |
| 45 | `cpsh_screen` | `$HOME/cpsh_screen` | `curated_private` | `teleion-trading-and-osint-private` | Local post-offload directory skeleton (only `.DS_Store` present locally) |
