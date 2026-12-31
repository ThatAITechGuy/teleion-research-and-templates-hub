# Drop-In Pickup & Fork Briefing — Codex CLI

*Use this briefing when starting a fresh Codex CLI session inside `$HOME` so it honors `$HOME/.codex/AGENTS.md`, `$HOME/NORTH_STAR.md`, and `$HOME/GITHUB_PROFILES.md` without colliding with sibling studios or active uploads.*

---

## 1. Mandatory Pre-Flight Sequence (Run First!)

```bash
# 1. Confirm disk floor (>= 10 GiB free; abort heavy renders if < 5 GiB) & active daemons
df -h /
python3 -B "$HOME/projects/codex-triage-20261229/health_check.py"

# 2. Confirm STOP sentinel intact & zero competing heavy renderers
ls -la "$HOME/Documents/Visual-Offload-20261229/STOP"

# 3. Inspect available Teleion projects & Blood/Rust engines by tag
cd "$HOME/TELEION_CROSS_AGENT_FORK_SYSTEM"
python3 -B fork_teleion_variant.py list-tags
```

---

## 2. Codex CLI Operating Rules (Non-Negotiable)

1. **Read-Only Doctrine Files:** Honor `$HOME/.codex/AGENTS.md`, `$HOME/NORTH_STAR.md`, `$HOME/GITHUB_PROFILES.md`, and `$HOME/GEMINI.md` — **do NOT edit them** unless Taylor explicitly asks.
2. **No Duplicate Parallel Prompts:** Never spawn duplicate parallel Codex threads rooted in `$HOME`. Claim render jobs strictly through `$HOME/CODEX_ASTRA_HANDOFF_2026-12-30/run_astra_jobs.py` (`flock` serialized) or coordinate with the active baton holder (`@triage-ops` when an Antigravity swarm is running).
3. **Zero-Copy Sibling Forks Only:** Always fork into a new sibling directory via `fork_teleion_variant.py fork --agent codex ...` — never edit upstream `.git` repos in place and never duplicate multi-GB `.mp4`/`.glb`/`.hdr`/`.wasm` files.
4. **GitHub Profile Isolation (`$HOME/GITHUB_PROFILES.md`):** Never mutate `~/.gitconfig` during active pushes; always run `$HOME/projects/github-teleion-publisher/sanitizer.py --strict-paths` (`0` blocked) before staging or pushing, and confirm target GitHub account (`ThatAITechGuy`, `Amarel-Taylor-Scott`, `TeleionLabs`, `ta-amps`) explicitly with Taylor.
5. **Single Serialized Drive Queue:** Never launch `rclone copy/sync` directly to `gdrive:` — route all uploads through `$HOME/projects/codex-triage-20261229/serial_drive_queue.py`.
6. **Zero Partial ("Swiss-Cheese") Deletions:** Never delete individual untracked files inside active working directories.

---

## 3. Standard Codex Fork-and-Ship Loop

```bash
# Step 1: Pick a verified parent by tag
python3 -B "$HOME/TELEION_CROSS_AGENT_FORK_SYSTEM/fork_teleion_variant.py" \
  query --tag '#runtime/blood-wasm-zero-import' --tag '#domain/visual-3d'

# Step 2: Scaffold isolated sibling fork
python3 -B "$HOME/TELEION_CROSS_AGENT_FORK_SYSTEM/fork_teleion_variant.py" fork \
  --from w35b_atmosphere_ar_studio \
  --agent codex \
  --variant codex-golden-basilica \
  --style golden_hour_exterior \
  --out "$HOME/projects/fork-codex-golden-basilica"

# Step 3: Build your variation inside the fork (read FORK_VARIATION_BRIEF.md first)
# Mount parent assets from /parent/, optics from /optics-v3/, never copy heavy binaries.
# If compiling Blood v0.0.28: ALWAYS pass --db "$(mktemp -d /tmp/blood_db_XXXXXX)" and delete it on exit!
# If compiling Rust 1.100.1: use std-only `rustc --edition=2021 -O` & `rustc --test` (zero external crates).

# Step 4: Run all verification gates before declaring Definition of Shipped
cd "$HOME/projects/fork-codex-golden-basilica"
python3 -B verify_fork.py --self-test
python3 -B verify_fork.py --image renders/hero.png --style golden_hour_exterior
```

---

## 4. Key Shared Paths for Codex Reference

- **Tag Registry & Fork System:** `$HOME/TELEION_CROSS_AGENT_FORK_SYSTEM/`
- **Job Queue & Handoff:** `$HOME/CODEX_ASTRA_HANDOFF_2026-12-30/`
- **Physical Realism Playbook (`AP-R17`–`AP-R22`):** `$HOME/projects/phase36-physical-realism-thickness-refraction-styles-20261231/TELEION_PHYSICAL_REALISM_AP_R17_R22_PLAYBOOK.md`
- **Quality & Useful-Variables Contract (`QV-01`–`QV-12`):** `$HOME/projects/wave26-blood-creative-foundry-20261231/TELEION_QUALITY_AND_USEFUL_VARIABLES_CONTRACT.md`
- **Blood `v0.0.28` Compiler:** `$HOME/.cache/understory-blood/0.0.28/blood` (`$HOME/.cache/understory-blood/bin/wasm-ld`)
- **Node.js `v24` Runtime:** `$HOME/projects/teleion-generation/tools/node`
- **Playwright Python Venv (for Chrome Metal proofs):** `$HOME/Codex-Variants/.venv/bin/python`
- **Blender 5.3.1 Binary:** `/opt/homebrew/bin/blender`
- **Rust 1.100.1 Compiler:** `/opt/homebrew/bin/rustc`
