#!/usr/bin/env python3
"""
Teleion 5.57M-Record R2 Cold Lake Explorer & Federated Search CLI (MIT, Pure Stdlib).

Queries intel.teleionlabs.com's zero-egress Cloudflare R2 Cold Lake manifest
(`v2_multi_shard_fnv1a_256`, 22 shards, 1,431 packs, 5,568,274 searchable primitives,
0 D1 queries) and live federated search (`order_invariant_cross_tier_rrf_lsh`).

Usage:
  python3 -B cold_lake_explorer.py --self-test
  python3 -B cold_lake_explorer.py --manifest
  python3 -B cold_lake_explorer.py --search "cloudflare workers pricing" --limit 5
  python3 -B cold_lake_explorer.py --bucket "xbrl"
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = "TeleionColdLakeExplorer/1.0 (+https://teleionlabs.com)"
COLD_LAKE_URL = "https://intel.teleionlabs.com/cold-lake.json"
FED_SEARCH_URL = "https://intel.teleionlabs.com/federated-search.json"


def fnv1a_32(text: str) -> int:
    """Standard 32-bit FNV-1a hash matching Teleion v2_multi_shard_fnv1a_256."""
    h = 0x811C9DC5
    for byte in text.lower().strip().encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def fnv1a_bucket_256(token: str) -> int:
    return fnv1a_32(token) & 0xFF


def fetch_json(url: str, timeout: int = 18) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def summarize_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    shards = manifest.get("shards") or []
    unique_records = sum(int(s.get("searchable_records", 0)) for s in shards if not s.get("mirror_of_hot_tier"))
    total_packs = sum(int(s.get("pack_count", 0)) for s in shards)
    return {
        "schema_version": manifest.get("schema_version"),
        "index_version": manifest.get("index_version"),
        "storage_tier": manifest.get("storage_tier"),
        "d1_queries_used": manifest.get("d1_queries_used"),
        "shard_count": len(shards),
        "pack_count": total_packs,
        "unique_cold_records": unique_records,
        "hot_mirror_records": manifest.get("hot_mirror_records"),
        "searchable_coverage_pct": manifest.get("searchable_coverage_pct"),
        "top_shards": sorted(
            [{"prefix": s.get("prefix"), "records": int(s.get("searchable_records", 0)), "packs": int(s.get("pack_count", 0))} for s in shards],
            key=lambda x: x["records"],
            reverse=True,
        )[:6],
    }


def federated_search(query: str, limit: int = 5) -> dict[str, Any]:
    qs = urllib.parse.urlencode({"q": query, "limit": max(1, min(limit, 25))})
    data = fetch_json(f"{FED_SEARCH_URL}?{qs}")
    return {
        "ok": data.get("ok"),
        "query": query,
        "fusion_mode": data.get("fusion_mode"),
        "cold_rerank_mode": data.get("cold_rerank_mode"),
        "cold_d1_queries_used": data.get("cold_d1_queries_used"),
        "cold_shards_searched": len(data.get("cold_shards_searched") or []),
        "count": data.get("count"),
        "results": [
            {
                "id": r.get("id"),
                "title": r.get("title") or r.get("short"),
                "link": r.get("link"),
                "score": r.get("score") or r.get("rrf_score"),
                "tier": r.get("tier") or r.get("source_tier"),
            }
            for r in (data.get("results") or [])[:limit]
        ],
    }


def self_test() -> int:
    # 1. Deterministic FNV-1a-32 check (known test vector: "foobar" == 0xbf9cf968)
    assert fnv1a_32("foobar") == 0xBF9CF968, f"FNV-1a mismatch: {hex(fnv1a_32('foobar'))}"
    assert 0 <= fnv1a_bucket_256("xbrl") <= 255

    # 2. Live Cold Lake manifest check
    m = fetch_json(COLD_LAKE_URL)
    s = summarize_manifest(m)
    assert s["shard_count"] >= 20 and s["unique_cold_records"] >= 5_000_000
    assert s["d1_queries_used"] == 0

    # 3. Live zero-D1 federated search check
    r = federated_search("cloudflare workers", limit=3)
    assert r["ok"] is True and r["cold_d1_queries_used"] == 0 and r["cold_shards_searched"] >= 20

    print(
        json.dumps(
            {
                "self_test": "PASS",
                "fnv1a_foobar_hex": hex(fnv1a_32("foobar")),
                "shards": s["shard_count"],
                "unique_cold_records": s["unique_cold_records"],
                "d1_queries_used": s["d1_queries_used"],
                "sample_search_hits": len(r["results"]),
            }
        )
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Teleion 5.57M R2 Cold Lake Explorer CLI")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--manifest", action="store_true", help="Print summarized live Cold Lake shard manifest")
    ap.add_argument("--search", type=str, default="", help="Run live zero-D1 federated search")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--bucket", type=str, default="", help="Compute FNV-1a-256 shard bucket for a token")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if args.bucket:
        print(json.dumps({"token": args.bucket, "fnv1a_32_hex": hex(fnv1a_32(args.bucket)), "bucket_256": fnv1a_bucket_256(args.bucket)}))
        return 0
    if args.manifest:
        print(json.dumps(summarize_manifest(fetch_json(COLD_LAKE_URL)), indent=2))
        return 0
    if args.search:
        print(json.dumps(federated_search(args.search, limit=args.limit), indent=2))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
