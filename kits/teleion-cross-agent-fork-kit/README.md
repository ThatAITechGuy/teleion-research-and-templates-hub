# `teleion-cross-agent-fork-kit`

**Portable 8-namespace capability tagging, 1-command collision-free zero-copy fork scaffolder, and drop-in continuation packs for ChatGPT GPT Astra 6.3, Codex CLI, Claude Code, Gemini, and Antigravity (`MIT`, stdlib-only Python 3).**

- **Zero-Copy Sibling Forking:** Mounts parent projects read-only at `/parent/` (`request_queue_size=128`, HTTP `206` Range, exact `application/wasm`, traversal & dotfile `403` blocks) so agents never corrupt upstream repos or duplicate multi-GB binaries.
- **8 Orthogonal Tag Namespaces (`TAG_TAXONOMY.md`):** `#domain/*`, `#runtime/*`, `#style/*`, `#optics/*`, `#variation-axes/*`, `#fork-policy/*`, `#agent-origin/*`, `#output/*`.
- **Drop-In Multi-Agent Briefings (`agent_prompts/`):** Ready-to-paste pickup & fork packs for ChatGPT Astra (`20` concrete fork briefs), Codex CLI, Claude/Gemini/Antigravity, plus the **Frozen Reality Anchor + 7 Mutable Variation Axes** cookbook.
- **Public Generalization Playbook (`docs/TELEION_PUBLIC_GENERALIZATION_PLAYBOOK.md`):** Maps all kits cleanly to `index.teleionlabs.com`, `intel.teleionlabs.com`, `teams.teleionlabs.com`, `git.teleionlabs.com`, and `share.teleionlabs.com`.

## 60-Second Quickstart

```bash
# 1. Run standalone self-test (verifies tag queries, 6 safety refusals, zero-copy fork & HTTP 206 server)
python3 -B fork_teleion_variant.py --self-test

# 2. List tags and query projects
python3 -B fork_teleion_variant.py list-tags
python3 -B fork_teleion_variant.py query --tag '#domain/optics-qa' --tag '#optics/ap-r17-ar-glare-free'

# 3. Fork a project cleanly into an isolated sibling workspace
python3 -B fork_teleion_variant.py fork \
  --from sample_optical_studio \
  --agent astra-6.3 \
  --variant my-daylight-study \
  --style overcast_daylight \
  --out ./fork-my-daylight-study
```

## Teleion Labs Ecosystem

- **Teleion Labs Master Index:** <https://index.teleionlabs.com/> (`/index.json`, `/llms.txt`)
- **Teleion Labs Public Technical Intel:** <https://intel.teleionlabs.com/>
