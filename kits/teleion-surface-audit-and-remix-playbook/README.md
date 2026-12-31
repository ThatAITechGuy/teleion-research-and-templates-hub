# Teleion Labs 8-Surface Audit & Intel Bit-Remix Playbook

Read-only live audit of all **8 production `teleionlabs.com` surfaces** (`teleionlabs.com`, `index.`, `brain.`, `feeds.`, `intel.`, `teams.`, `git.`, `share.`), submission onboarding review, Top 15 platform upgrade roadmap, **8 repeatable Intel Bit-Remixing & Cross-Breeding frameworks**, a drop-in schema-valid **`remix_muse_prompts_patch.json`** (`muse-13..18` + `6` `new_system_ideas`), and a zero-dependency Python scanner & remix generator CLI.

## Contents

- `TELEIONLABS_8_SURFACE_AUDIT_AND_RECOMMENDATIONS.md` — Full 8-surface HTTP/schema audit, live friction analysis (`/skill.md` 404s, `feed_slugs_41` vs `44` copy drift, `link` vs `source` search asymmetry), cross-links to all 6 Wave 41F `ThatAITechGuy` kits, and Top 15 ranked upgrades.
- `INTEL_BITS_REMIX_AND_BRAINSTORM_PLAYBOOK.md` — 8 repeatable remix frameworks + 12 concrete remixed bit & new-system brainstorms grounded in live `/items.json`, `/wanted.json` (`64` slots / `8` zero-supply blind spots), and `teams/muse-prompts.json`.
- `remix_muse_prompts_patch.json` — Additive, non-colliding `teleion.muse_daily_intel_prompts.v1` addendum adding 6 specialized Remix/Graph-Weaver/Bilingual/Zero-Supply Muse scouts (`muse-13..18`) and 6 new system categories.
- `teleion_surface_scanner_and_remixer.py` — Standalone zero-dependency Python 3 CLI (`--self-test` offline check, `--live --out live_surface_audit_and_remixes.json` read-only live scan).

## Quickstart

```bash
# Offline schema, collision & remix unit self-test
python3 -B teleion_surface_scanner_and_remixer.py --self-test

# Live read-only scan of all 8 Teleion Labs surfaces + remix generator
python3 -B teleion_surface_scanner_and_remixer.py --live --out live_surface_audit_and_remixes.json
```
