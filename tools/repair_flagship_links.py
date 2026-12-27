"""Deterministic link-repair & integrity verifier for Amarel-Taylor-Scott/teleion-flagship-intel-bits.

Resolves all 1,434 unresolved connection target IDs across graph/connections.jsonl (24,764 edges)
and the 14 item shards (27,834 items) with zero fabricated entities:
  1. Adds the 2 omitted hub index nodes (ohh:index:pipelines -> 338 edges;
     infhub:cca-bibliography-index -> 793 edges) to part-14.jsonl (1,964 -> 1,966 rows, <= 1,990 cap).
  2. Rewrites 252 out-of-slice ietf:rfc<N> targets (262 edges) to canonical RFC Editor HTTPS URLs
     https://www.rfc-editor.org/rfc/rfc<N> (matching the existing 3,029 HTTPS URL targets).
  3. Rewrites 16 remaining out-of-shard targets (41 edges: 1 searchdir script, 3 SaaS pricing URLs,
     1 OSS SaaS GitHub repo, 11 Amarel-Taylor-Scott indie-code repo targets) to verified HTTPS URLs.

Usage:
  Dry-run against local snapshot (portfolio/private/data/feed-*.jsonl):
    python3 repair_flagship_links.py --snapshot-dir <WORKSPACE>/projects/teleion-research/portfolio/private/data --report-out report.json

  Apply to a clean git branch of teleion-flagship-intel-bits:
    python3 repair_flagship_links.py --repo-dir /path/to/teleion-flagship-intel-bits --apply
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

RFC_RE = re.compile(r"^ietf:rfc(\d+)$")

EXPLICIT_URL_MAP: dict[str, str] = {
    "searchdir:cli:4-quadrant-query-planner": (
        "https://github.com/Amarel-Taylor-Scott/teleion-flagship-intel-bits/"
        "blob/main/directories/agent-search-engines/query_planner.py"
    ),
    "saas:wave": "https://www.waveapps.com/pricing",
    "saas:housecall-pro": "https://www.housecallpro.com/pricing/",
    "saas:janeapp": "https://jane.app/pricing",
    "osssaas:supabase": "https://github.com/supabase/supabase",
    "indie-code:algoreel:algoreel-record": "https://github.com/Amarel-Taylor-Scott/algoreel",
    "indie-code:datareel:datareel-record": "https://github.com/Amarel-Taylor-Scott/datareel",
    "indie-code:mathreel:mathreel-record": "https://github.com/Amarel-Taylor-Scott/mathreel",
    "indie-code:physicsreel:physicsreel-record": "https://github.com/Amarel-Taylor-Scott/physicsreel",
    "indie-code:quizreel:quizreel-record": "https://github.com/Amarel-Taylor-Scott/quizreel",
    "indie-code:statreel:statreel-record": "https://github.com/Amarel-Taylor-Scott/statreel",
    "indie-code:web-animation:compose-clip": "https://github.com/Amarel-Taylor-Scott/web_animation",
    "indie-code:web-animation:record-scene": "https://github.com/Amarel-Taylor-Scott/web_animation",
    "indie-code:web-animation:render-loop": "https://github.com/Amarel-Taylor-Scott/web_animation",
    "indie-code:web-animation:voxel-saga": "https://github.com/Amarel-Taylor-Scott/web_animation",
    "indie-code:web-animation:voxel-world-series": "https://github.com/Amarel-Taylor-Scott/web_animation",
}


def build_missing_hub_nodes(ohh_pipeline_count: int, cca_bib_count: int) -> list[dict]:
    return [
        {
            "id": "ohh:index:pipelines",
            "title": f"Open Harness Hub Pipelines Catalog ({ohh_pipeline_count} YAML specs)",
            "text": (
                f"Catalog directory catalog/pipelines in Amarel-Taylor-Scott/open-harness-hub "
                f"holds {ohh_pipeline_count} individually indexed YAML pipeline specifications "
                f"covering regulated compliance, safety, inspection, and workflow execution."
            ),
            "link": "https://github.com/Amarel-Taylor-Scott/open-harness-hub/tree/main/catalog/pipelines",
            "kind": "list",
            "topic": "open harness hub pipelines",
            "level": 95,
            "at": "2026-12-27",
            "by": "flagship-systems",
            "short": f"Index of {ohh_pipeline_count} reusable pipeline YAML specs inside Open Harness Hub.",
            "categories": ["tools", "workflows"],
            "labels": ["open-harness-hub", "pipelines", "catalog-index"],
            "other_names": ["OHH pipelines"],
            "asked_as": [
                "list of open source AI agent pipelines in Open Harness Hub",
                "where are the pipeline specs in Open Harness Hub",
            ],
            "attributes": {
                "repository": "Amarel-Taylor-Scott/open-harness-hub",
                "component_type": "pipelines",
                "component_count": ohh_pipeline_count,
                "indexed_count": ohh_pipeline_count,
                "free": True,
                "lives": "link",
            },
            "connections": [
                {
                    "to": "ohh:catalog:overview",
                    "kind": "part_of",
                    "strength": 95,
                    "why": "pipelines sub-catalog of Open Harness Hub.",
                }
            ],
        },
        {
            "id": "infhub:cca-bibliography-index",
            "title": f"Common Capability Actions Primary Source Bibliography ({cca_bib_count} entries)",
            "text": (
                f"Master bibliography index aggregating {cca_bib_count} verified official "
                f"documentation, statutory, and standards references linked from "
                f"Amarel-Taylor-Scott/common-capability-actions."
            ),
            "link": "https://github.com/Amarel-Taylor-Scott/common-capability-actions",
            "kind": "list",
            "topic": "authoritative official documentation",
            "level": 95,
            "at": "2026-12-27",
            "by": "flagship-systems",
            "short": f"Hub index for {cca_bib_count} verified primary sources in common-capability-actions.",
            "categories": ["documentation", "tools", "development"],
            "labels": ["common-capability-actions", "bibliography", "catalog-index"],
            "other_names": ["CCA bibliography index"],
            "asked_as": [
                "where is the common-capability-actions primary source bibliography",
                "list of verified official documentation sources in common-capability-actions",
            ],
            "attributes": {
                "repository": "Amarel-Taylor-Scott/common-capability-actions",
                "indexed_count": cca_bib_count,
                "free": True,
                "lives": "link",
            },
            "connections": [],
        },
    ]


def load_graph(item_paths: list[Path], conn_path: Path):
    items: dict[str, dict] = {}
    shard_counts: dict[str, int] = {}
    for p in item_paths:
        n = 0
        with p.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                iid = obj.get("id")
                assert iid and iid not in items, f"Duplicate/missing ID in {p}: {iid}"
                items[iid] = obj
                n += 1
        shard_counts[p.name] = n
    conns = [json.loads(l) for l in conn_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return items, shard_counts, conns


def audit_edges(items: dict[str, dict], conns: list[dict]) -> dict:
    local_ok = 0
    url_ok = 0
    missing_from = 0
    missing_to = Counter()
    for c in conns:
        if c["from"] not in items:
            missing_from += 1
        dst = c["to"]
        if dst in items:
            local_ok += 1
        elif isinstance(dst, str) and dst.startswith("https://"):
            url_ok += 1
        else:
            missing_to[dst] += 1
    return {
        "total_items": len(items),
        "total_connections": len(conns),
        "local_ok": local_ok,
        "https_url_ok": url_ok,
        "missing_from": missing_from,
        "missing_to_edges": sum(missing_to.values()),
        "missing_to_distinct": len(missing_to),
        "remaining_unresolved_sample": missing_to.most_common(10),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot-dir", type=Path, help="Directory holding feed-items.jsonl, feed-part-*.jsonl, feed-connections.jsonl")
    ap.add_argument("--repo-dir", type=Path, help="Root of teleion-flagship-intel-bits checkout")
    ap.add_argument("--apply", action="store_true", help="Write repaired graph/part-14.jsonl & graph/connections.jsonl (only with --repo-dir)")
    ap.add_argument("--report-out", type=Path, help="Optional JSON summary output path")
    args = ap.parse_args()

    if args.snapshot_dir:
        item_paths = [args.snapshot_dir / "feed-items.jsonl"] + sorted(args.snapshot_dir.glob("feed-part-*.jsonl"))
        conn_path = args.snapshot_dir / "feed-connections.jsonl"
        part14_path = args.snapshot_dir / "feed-part-14.jsonl"
    elif args.repo_dir:
        gdir = args.repo_dir / "graph"
        item_paths = [gdir / "items.jsonl"] + sorted(gdir.glob("part-*.jsonl"))
        conn_path = gdir / "connections.jsonl"
        part14_path = gdir / "part-14.jsonl"
    else:
        raise SystemExit("Provide either --snapshot-dir or --repo-dir")

    items, shard_counts, conns = load_graph(item_paths, conn_path)
    before = audit_edges(items, conns)

    # Compute exact hub counts from current graph edges
    ohh_pipe_cnt = sum(1 for c in conns if c["to"] == "ohh:index:pipelines" and c["kind"] == "belongs_to")
    cca_bib_cnt = sum(1 for c in conns if c["to"] == "infhub:cca-bibliography-index" and c["kind"] == "belongs_to")
    new_nodes = build_missing_hub_nodes(ohh_pipe_cnt, cca_bib_cnt)

    repaired_items = dict(items)
    added_hubs = []
    for node in new_nodes:
        if node["id"] not in repaired_items:
            repaired_items[node["id"]] = node
            added_hubs.append(node)

    repaired_conns = []
    rewritten_counts = Counter()
    for c in conns:
        dst = c["to"]
        if dst in repaired_items or (isinstance(dst, str) and dst.startswith("https://")):
            repaired_conns.append(c)
            continue
        m = RFC_RE.match(dst)
        if m:
            c2 = dict(c)
            c2["to"] = f"https://www.rfc-editor.org/rfc/rfc{m.group(1)}"
            repaired_conns.append(c2)
            rewritten_counts["ietf_rfc_to_https"] += 1
        elif dst in EXPLICIT_URL_MAP:
            c2 = dict(c)
            c2["to"] = EXPLICIT_URL_MAP[dst]
            repaired_conns.append(c2)
            rewritten_counts["explicit_id_to_https"] += 1
        else:
            repaired_conns.append(c)
            rewritten_counts["unhandled"] += 1

    # Also append the 1 new internal edge from ohh:index:pipelines -> ohh:catalog:overview if not present
    hub_edge = {
        "from": "ohh:index:pipelines",
        "to": "ohh:catalog:overview",
        "kind": "part_of",
        "strength": 95,
        "why": "pipelines sub-catalog of Open Harness Hub.",
    }
    if not any(c["from"] == hub_edge["from"] and c["to"] == hub_edge["to"] for c in repaired_conns):
        repaired_conns.append(hub_edge)
        rewritten_counts["added_hub_parent_edge"] += 1

    after = audit_edges(repaired_items, repaired_conns)

    report = {
        "mode": "apply" if (args.apply and args.repo_dir) else "dry-run",
        "before": before,
        "actions": {
            "hub_nodes_added": [n["id"] for n in added_hubs],
            "edges_resolved_by_ohh_hub": sum(1 for c in conns if c["to"] == "ohh:index:pipelines"),
            "edges_resolved_by_cca_hub": sum(1 for c in conns if c["to"] == "infhub:cca-bibliography-index"),
            "edges_rewritten_ietf_to_https": rewritten_counts["ietf_rfc_to_https"],
            "edges_rewritten_explicit_to_https": rewritten_counts["explicit_id_to_https"],
            "added_hub_parent_edge": rewritten_counts["added_hub_parent_edge"],
            "unhandled": rewritten_counts["unhandled"],
        },
        "after": after,
    }

    if args.apply:
        if not args.repo_dir:
            raise SystemExit("--apply requires --repo-dir (never modifies private snapshots)")
        with part14_path.open("a", encoding="utf-8") as f:
            for node in added_hubs:
                f.write(json.dumps(node, ensure_ascii=False) + "\n")
        tmp_conn = conn_path.with_suffix(".jsonl.stage")
        with tmp_conn.open("w", encoding="utf-8") as f:
            for c in repaired_conns:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        tmp_conn.replace(conn_path)
        report["applied_sha256"] = {
            "part-14.jsonl": hashlib.sha256(part14_path.read_bytes()).hexdigest(),
            "connections.jsonl": hashlib.sha256(conn_path.read_bytes()).hexdigest(),
        }

    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert after["missing_from"] == 0 and after["missing_to_edges"] == 0, "Unresolved edges remain!"


if __name__ == "__main__":
    main()
