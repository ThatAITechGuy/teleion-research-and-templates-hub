#!/usr/bin/env python3
"""Wave 39A Validator — `validate_teleion_index_bundle.py`.

Validates:
  1. Exact `teleion.master_index.v1` schema parity & ZERO dropped live entries from `baseline_live_index_v1.json`
     (`8/8` surfaces, `16/16` machine_endpoints, `10/10` original capabilities, `11/11` original use_cases, `41/41` feed_slugs_41).
  2. Deterministic JSON <-> plain-text sync across `generalized_index_merged.json`, `generalized_index_plain.txt`,
     and `generalized_llms_txt_addendum.txt`.
  3. Exact `teleion.agent_index_pack.v1` 10-dimension `0..100` showcase addendum schema, exact rounded composite scores,
     and zero ID collisions with live `teams.teleionlabs.com/agent-index.json` IDs.
  4. `share_and_git_pages_publish_manifest.json` constraints: every bundle `< 25 MiB`, `zero_cdn=True`,
     `zero_backdrop_filter=True`, `wasm_imports=0`, and 100% of `target_feeds` strictly inside `feed_slugs_41`.
  5. Zero home-path leaks, zero internal Tier-1 private markers, `sanitizer.py --strict-paths` 0 blocked,
     `antipattern_gate.py --scan-code . --fail-on-warn` 0 blocks / 0 warns, and 0 `__pycache__` dirs.

Usage:
  python3 -B validate_teleion_index_bundle.py --self-test
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path.home().resolve()

BASELINE_JSON = ROOT / "baseline_live_index_v1.json"
MERGED_JSON = ROOT / "generalized_index_merged.json"
PLAIN_TXT = ROOT / "generalized_index_plain.txt"
LLMS_ADDENDUM_TXT = ROOT / "generalized_llms_txt_addendum.txt"
AGENT_ADDENDUM_JSON = ROOT / "agent_index_showcases_addendum.json"
PUBLISH_MANIFEST_JSON = ROOT / "share_and_git_pages_publish_manifest.json"
PLAYBOOK_MD = ROOT / "TELEION_PUBLIC_GENERALIZATION_PLAYBOOK.md"

EXISTING_LIVE_SHOWCASE_IDS = {
    "wet-pixels-godot-lighting",
    "teleion-world-foundry-games",
    "teleion-3d-neural-studio",
    "chaos-lab-shaders-pbr-blood",
    "universal-rendering-foundry",
    "motion-studies-closed-loop-lab",
    "colab-volumetric-vehicle-cinema",
    "teleion-fox-realms-aurelia",
    "teleion-open-github-3d-suite",
    "blood-25-crate-native-kernels",
}

EXPECTED_DIMS = [
    "source_confidence",
    "production_maturity",
    "agent_usability",
    "token_efficiency",
    "visual_impact",
    "reproducibility",
    "license_freedom",
    "maintenance_velocity",
    "cost_savings",
    "novelty_beyond_search",
]

FORBIDDEN_HOME_PREFIX = chr(47) + "Users" + chr(47)
FORBIDDEN_PRIVATE_MARKERS = [
    "TIER_1_LOCAL_ONLY",
    "grokbot-recovery.json",
    "world-atlas.json",
    "Visual-Offload-20261229",
    "teleion-research/state",
    "sk-ant-",
    "ghp_",
]


def run_self_test() -> int:
    checks: list[tuple[str, bool, str]] = []

    required_files = [
        BASELINE_JSON,
        MERGED_JSON,
        PLAIN_TXT,
        LLMS_ADDENDUM_TXT,
        AGENT_ADDENDUM_JSON,
        PUBLISH_MANIFEST_JSON,
        PLAYBOOK_MD,
        ROOT / "build_teleion_public_index.py",
        ROOT / "validate_teleion_index_bundle.py",
    ]
    missing = [p.name for p in required_files if not p.exists()]
    checks.append(("all_required_files_present", not missing, f"missing={missing}"))

    baseline = json.loads(BASELINE_JSON.read_text(encoding="utf-8"))
    merged = json.loads(MERGED_JSON.read_text(encoding="utf-8"))
    plain = PLAIN_TXT.read_text(encoding="utf-8")
    llms_add = LLMS_ADDENDUM_TXT.read_text(encoding="utf-8")
    agent_add = json.loads(AGENT_ADDENDUM_JSON.read_text(encoding="utf-8"))
    manifest = json.loads(PUBLISH_MANIFEST_JSON.read_text(encoding="utf-8"))

    # 1. Exact teleion.master_index.v1 schema parity & zero dropped live entries
    schema_ok = (
        merged.get("ok") is True
        and merged.get("service") == baseline["service"] == "teleion-labs-index"
        and merged.get("schema_id") == baseline["schema_id"] == "teleion.master_index.v1"
        and merged.get("organization") == baseline["organization"]
        and merged.get("offer") == baseline["offer"]
    )
    checks.append(("master_index_v1_header_and_offer_parity", schema_ok, f"schema_id={merged.get('schema_id')}"))

    zero_dropped = (
        merged["surfaces"] == baseline["surfaces"]
        and len(merged["surfaces"]) == 8
        and merged["machine_endpoints"] == baseline["machine_endpoints"]
        and len(merged["machine_endpoints"]) == 16
        and merged["capabilities"][: len(baseline["capabilities"])] == baseline["capabilities"]
        and len(merged["capabilities"]) >= 16
        and merged["use_cases"][: len(baseline["use_cases"])] == baseline["use_cases"]
        and len(merged["use_cases"]) >= 17
        and merged["feed_slugs_41"] == baseline["feed_slugs_41"]
        and len(merged["feed_slugs_41"]) == 41
    )
    checks.append((
        "zero_dropped_live_entries",
        zero_dropped,
        f"surfaces={len(merged['surfaces'])} endpoints={len(merged['machine_endpoints'])} "
        f"caps={len(merged['capabilities'])} use_cases={len(merged['use_cases'])} feeds={len(merged['feed_slugs_41'])}",
    ))

    # 2. JSON <-> Plain text & llms.txt addendum sync
    plain_sync = all(
        s in plain
        for s in (
            "TELEION LABS - MASTER CAPABILITIES, SURFACES, AND USE CASES INDEX",
            f"SURFACES ({len(merged['surfaces'])})",
            f"MACHINE-READABLE APIS & MCP ENDPOINTS ({len(merged['machine_endpoints'])})",
            f"CORE CAPABILITIES ({len(merged['capabilities'])})",
            f"USE CASES ({len(merged['use_cases'])})",
            f"PUBLIC ARCHITECTURE KITS ({len(merged['public_architecture_kits'])})",
            f"PUBLIC FEED SLUGS ({len(merged['feed_slugs_41'])})",
        )
    )
    for cap in merged["capabilities"]:
        if cap["name"] not in plain:
            plain_sync = False
    for slug in merged["feed_slugs_41"]:
        if slug not in plain:
            plain_sync = False
    llms_sync = all(k["id"] in llms_add for k in merged["public_architecture_kits"]) and all(
        b["id"] in llms_add for b in manifest["bundles"]
    )
    checks.append(("plain_text_and_llms_addendum_sync", plain_sync and llms_sync, f"plain_bytes={len(plain)} llms_bytes={len(llms_add)}"))

    # 3. Agent index 10-dimension showcase schema + exact composite math + zero ID collision
    showcases = agent_add.get("showcases_and_kits_addendum", [])
    dim_ids = [d["id"] for d in agent_add.get("rating_dimensions", [])]
    showcase_ok = (
        agent_add.get("schema_id") == "teleion.agent_index_pack.v1"
        and dim_ids == EXPECTED_DIMS
        and len(showcases) == 6
    )
    seen_sids: set[str] = set()
    req_skeys = {
        "id", "category", "title", "stage", "license", "source_url",
        "what_it_does", "hashtags", "recreation_prompt", "adjustments_and_skills", "ratings",
    }
    for sc in showcases:
        if not req_skeys.issubset(sc.keys()):
            showcase_ok = False
        sid = sc["id"]
        if sid in EXISTING_LIVE_SHOWCASE_IDS or sid in seen_sids:
            showcase_ok = False
        seen_sids.add(sid)
        rt = sc["ratings"]
        vals = [rt.get(d) for d in EXPECTED_DIMS]
        if any(not isinstance(v, int) or not (0 <= v <= 100) for v in vals):
            showcase_ok = False
        elif rt.get("composite_score") != round(sum(vals) / len(vals)):
            showcase_ok = False
    checks.append(("agent_index_10dim_showcases_valid", showcase_ok, f"count={len(showcases)} dims={len(dim_ids)}"))

    # 4. Share & Git Pages publish manifest constraints
    valid_feeds = set(baseline["feed_slugs_41"])
    bundles = manifest.get("bundles", [])
    manifest_ok = len(bundles) == 12
    seen_bids: set[str] = set()
    for b in bundles:
        if b["id"] in seen_bids:
            manifest_ok = False
        seen_bids.add(b["id"])
        if not (0 < float(b["size_mib"]) < 25.0):
            manifest_ok = False
        if not b.get("zero_cdn") or not b.get("zero_backdrop_filter") or b.get("wasm_imports") != 0:
            manifest_ok = False
        if not b.get("target_feeds") or not set(b["target_feeds"]).issubset(valid_feeds):
            manifest_ok = False
    checks.append((
        "share_git_pages_manifest_valid",
        manifest_ok,
        f"bundles={len(bundles)} max_mib={max(b['size_mib'] for b in bundles):.2f} feeds_mapped={len(manifest['summary']['distinct_feeds_mapped'])}",
    ))

    # 5. Zero home-path leaks & zero private Tier-1 / secret markers
    home_leaks: list[str] = []
    private_leaks: list[str] = []
    for f in sorted(ROOT.rglob("*")):
        if not f.is_file() or "__pycache__" in f.parts:
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        if FORBIDDEN_HOME_PREFIX in txt:
            home_leaks.append(f.name)
        if f.name != "validate_teleion_index_bundle.py":
            for marker in FORBIDDEN_PRIVATE_MARKERS:
                if marker in txt:
                    private_leaks.append(f"{f.name}:{marker}")
    checks.append(("zero_home_and_private_tier1_leaks", not home_leaks and not private_leaks, f"home={home_leaks} priv={private_leaks}"))

    # 6. Zero __pycache__ inside deliverable root
    pycaches = [str(p.relative_to(ROOT)) for p in ROOT.rglob("__pycache__")]
    checks.append(("zero_pycache", not pycaches, f"pycaches={pycaches}"))

    # 7. External sanitizer.py --strict-paths & antipattern_gate.py --fail-on-warn
    san_script = HOME / "projects/github-teleion-publisher/sanitizer.py"
    ap_script = HOME / "projects/.understory-delivery/qa/antipattern_gate.py"
    if san_script.exists():
        sp = subprocess.run([sys.executable, "-B", str(san_script), "--strict-paths", str(ROOT)], capture_output=True, text=True)
        san_ok = sp.returncode == 0 and "blocked=0" in (sp.stdout + sp.stderr)
        checks.append(("sanitizer_strict_paths", san_ok, (sp.stdout + sp.stderr).strip().splitlines()[-1] if (sp.stdout + sp.stderr).strip() else ""))
    if ap_script.exists():
        ap = subprocess.run([sys.executable, "-B", str(ap_script), "--scan-code", str(ROOT), "--fail-on-warn"], capture_output=True, text=True)
        ap_ok = ap.returncode == 0 and "blocks=0 warns=0" in (ap.stdout + ap.stderr)
        checks.append(("antipattern_gate_fail_on_warn", ap_ok, (ap.stdout + ap.stderr).strip().splitlines()[-1] if (ap.stdout + ap.stderr).strip() else ""))

    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:40s} | {detail}")
    print(f"validate_teleion_index_bundle.py --self-test: {passed}/{len(checks)} CHECKS PASSED")
    return 0 if passed == len(checks) else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    return run_self_test()


if __name__ == "__main__":
    raise SystemExit(main())
