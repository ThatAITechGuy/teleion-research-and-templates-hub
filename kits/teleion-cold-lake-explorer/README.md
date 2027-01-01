# Teleion 5.57M R2 Cold Lake Explorer & Platform Patch Pack (MIT)

Zero-dependency Python CLI + standalone browser explorer for Teleion Labs' **`5,568,274`-record Cloudflare R2 Cold Lake** (`v2_multi_shard_fnv1a_256`, `22` shards, `1,431` packs, **`0` D1 queries**) and live federated search (`https://intel.teleionlabs.com/federated-search.json`).

## Included Files
- `cold_lake_explorer.py` — Pure-stdlib Python CLI (`--self-test`, `--manifest`, `--search "<query>"`, `--bucket "<token>"`) with standard FNV-1a-32 mod 256 shard bucketing.
- `Teleion-Cold-Lake-Explorer.html` — Offline-capable single-file browser UI visualizing all 22 R2 shards and querying live federated Hot+Cold search with zero external CDNs.
- `platform_patches/skill.md` — Drop-in canonical `https://teleionlabs.com/skill.md` fixing the `HTTP 404` agent discovery gap.
- `platform_patches/build_kit_seed_v2.json` — Ready-to-deploy patch seeding `/build-kit.json` `nogoods` (6 verified agent failure traps) & `code_contracts`, reconciling `index.json` (`12` hosts + unified feed slugs), and retiring the stale Ken Burns still-image todo.

## Quick Start
```bash
python3 -B cold_lake_explorer.py --self-test
python3 -B cold_lake_explorer.py --manifest
python3 -B cold_lake_explorer.py --search "cloudflare workers pricing" --limit 5
```
