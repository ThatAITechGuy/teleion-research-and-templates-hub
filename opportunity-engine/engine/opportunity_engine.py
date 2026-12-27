#!/usr/bin/env python3
"""Teleion High-Leverage Opportunity x Situation x Use-Case Engine.

Pure Python 3 standard library CLI and library for scoring, filtering,
BM25 situation-matching, validating, and exporting the 54-card strategic
opportunity matrix across 8 arenas.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Sequence

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "opportunities_54.json"

ARENAS: tuple[str, ...] = (
    "Teleion Labs Platform & Intel Ecosystem Wedges",
    "Ultra-Realistic Faceless Cinema & Pre-Feb-1-2027 YouTube YPP Surge",
    "Hyperreal Adaptive Quadtree, Neural PBR & WebGPU/VR Developer Tools",
    "Content-to-Story Vertical Factories & B2B Explainer Automation",
    "Autonomous MAP-Elites Creative & Research Swarms",
    "Local-First Mac Ops, Disk-Rescue & Private Org Brain Kits",
    "High-Intent Niche B2B / Trades / AI-Infra Decision Intelligence",
    "Immediate Calendar Deadlines, Grants, Competitions & Partnerships",
)

REQUIRED_STRING_FIELDS: tuple[str, ...] = (
    "id",
    "arena",
    "title",
    "situation",
    "opportunity",
    "teleion_intel_synergy",
    "first_hour_action",
)

REQUIRED_LIST_FIELDS: tuple[str, ...] = (
    "use_cases",
    "assets_reused",
    "avoidable_antipatterns",
    "tags",
)

SCORE_FIELDS: tuple[str, ...] = (
    "impact_1_10",
    "leverage_1_10",
    "speed_to_ship_1_10",
    "asset_readiness_1_10",
)

STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "how", "i", "in", "into", "is", "it", "my", "of", "on", "or",
    "our", "that", "the", "their", "this", "to", "us", "vs", "we", "what",
    "when", "where", "which", "who", "why", "with", "you", "your",
})

# Domain synonym expansion for high-recall situation matching
DOMAIN_SYNONYMS: dict[str, tuple[str, ...]] = {
    "youtube": ("ypp", "watch", "shorts", "channel", "monetization", "faceless"),
    "ypp": ("youtube", "watch", "monetization", "feb", "2027", "channel"),
    "monetization": ("ypp", "youtube", "revenue", "ads", "shorts"),
    "tts": ("diegetic", "voiceover", "antipattern", "audio", "foley"),
    "disk": ("offload", "rclone", "storage", "backup", "mac", "rescue"),
    "storage": ("r2", "rclone", "disk", "offload", "cloudflare", "backup"),
    "mac": ("macos", "rclone", "launchagent", "disk", "local"),
    "vr": ("vr180", "stereo", "dibr", "3d", "sbs", "disocclusion"),
    "stereo": ("vr", "vr180", "dibr", "3d", "depth"),
    "marble": ("world", "labs", "discontinuation", "shutdown", "jan", "webgl2"),
    "drivalia": ("auto", "bank", "mobility", "dec", "poc", "automotive"),
    "mobility": ("drivalia", "auto", "vehicle", "fleet", "damage"),
    "nar": ("nxt", "real", "estate", "mls", "brokerage", "speaker"),
    "realtor": ("nar", "nxt", "mls", "real", "estate", "brokerage"),
    "mls": ("real", "estate", "brokerage", "idx", "addendum", "nar"),
    "singapore": ("tourism", "sta", "hospitality", "accelerator", "cohort"),
    "qdrant": ("vector", "inactivity", "delete", "zilliz", "vectorize"),
    "zilliz": ("vector", "qdrant", "milvus", "trial", "vectorize"),
    "vector": ("qdrant", "zilliz", "vectorize", "weaviate", "pinecone", "database"),
    "pool": ("skimmer", "paythepoolman", "trades", "field", "service"),
    "skimmer": ("pool", "paythepoolman", "zenbooker", "field", "service"),
    "payroll": ("onpay", "square", "gusto", "patriot", "smb", "employee"),
    "avatar": ("heygen", "synthesia", "credits", "video", "translation"),
    "heygen": ("synthesia", "credits", "avatar", "translation", "video"),
    "quadtree": ("surfel", "anisotropic", "mtf", "webgl2", "vcycle", "shimmer"),
    "siren": ("pbr", "neural", "shader", "colab", "t4", "polyhaven"),
    "pbr": ("siren", "polyhaven", "material", "photoreal", "shader", "gltf"),
    "comfyui": ("workflow", "nodes", "trellis", "marigold", "mov2mov"),
    "swarm": ("map", "elites", "pareto", "evolutionary", "mutation", "overnight"),
    "colab": ("gpu", "t4", "l4", "cu", "3341", "distillation"),
    "gpu": ("colab", "t4", "l4", "cu", "shader", "training"),
    "phonk": ("fernwater", "audio", "stems", "race", "asphalt", "music"),
    "story": ("storyboard", "harness", "trailer", "newspaper", "book", "article"),
    "github": ("repo", "pr", "sanitizer", "showcase", "trailer", "feed"),
    "intel": ("teleion", "bits", "graph", "edges", "wanted", "org", "brain"),
    "org": ("brain", "mcp", "private", "local", "49", "jsonl"),
    "mcp": ("org", "brain", "local", "jsonl", "private"),
    "multilingual": ("spanish", "tagalog", "taglish", "japanese", "es", "tl", "jp"),
    "spanish": ("es", "multilingual", "latam", "prompt"),
    "tagalog": ("tl", "taglish", "ofw", "dmw", "philippines"),
    "lowpoly": ("photoreal", "fractal", "antipattern", "ssim", "aces"),
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def compute_composite_score(card: dict[str, Any]) -> float:
    """Compute transparent 0..100 composite priority score without saturation clipping.

    Formula:
      base = (0.34*impact + 0.28*leverage + 0.20*speed + 0.18*readiness) * 9.6
      urgency_bonus = 4.0 if deadline_urgent else 0.0
      score = round(base + urgency_bonus, 2)
    """
    base = (
        0.34 * float(card["impact_1_10"])
        + 0.28 * float(card["leverage_1_10"])
        + 0.20 * float(card["speed_to_ship_1_10"])
        + 0.18 * float(card["asset_readiness_1_10"])
    ) * 9.6
    urgency_bonus = 4.0 if bool(card.get("deadline_urgent", False)) else 0.0
    return round(base + urgency_bonus, 2)


def _stem(tok: str) -> str:
    if len(tok) <= 3:
        return tok
    if tok.endswith("ies") and len(tok) > 4:
        return tok[:-3] + "y"
    if tok.endswith("ing") and len(tok) > 5:
        return tok[:-3]
    if tok.endswith("ed") and len(tok) > 4:
        return tok[:-2]
    if tok.endswith("s") and not tok.endswith("ss") and len(tok) > 3:
        return tok[:-1]
    return tok


def tokenize(text: str, *, expand_synonyms: bool = False) -> list[str]:
    """Tokenize free text into normalized terms with optional domain expansion."""
    raw = _TOKEN_RE.findall(text.lower())
    tokens: list[str] = []
    for tok in raw:
        if tok in STOPWORDS:
            continue
        tokens.append(tok)
        st = _stem(tok)
        if st != tok:
            tokens.append(st)
        if expand_synonyms:
            for syn in DOMAIN_SYNONYMS.get(tok, ()):
                tokens.append(syn)
            for syn in DOMAIN_SYNONYMS.get(st, ()):
                tokens.append(syn)
    return tokens


def load_opportunities(path: Path | str = DEFAULT_DATA_PATH) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load the JSON dataset and return (metadata, opportunities_list)."""
    file_path = Path(path)
    payload = json.loads(file_path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return {}, payload
    meta = {k: v for k, v in payload.items() if k != "opportunities"}
    cards = payload.get("opportunities", [])
    return meta, cards


def validate_opportunities(cards: Sequence[dict[str, Any]]) -> list[str]:
    """Validate schema, counts, arenas, scores, and actionability. Returns list of errors."""
    errors: list[str] = []
    if len(cards) != 54:
        errors.append(f"Expected exactly 54 opportunity cards, found {len(cards)}")

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    arena_counts: Counter[str] = Counter()
    valid_arenas = set(ARENAS)

    for idx, card in enumerate(cards, start=1):
        cid = str(card.get("id", f"<missing-{idx}>"))
        if cid in seen_ids:
            errors.append(f"Duplicate card id: {cid}")
        seen_ids.add(cid)

        title = str(card.get("title", "")).strip()
        if title.lower() in seen_titles:
            errors.append(f"Duplicate card title on {cid}: {title}")
        seen_titles.add(title.lower())

        for f in REQUIRED_STRING_FIELDS:
            val = card.get(f)
            if not isinstance(val, str) or len(val.strip()) < 8 and f != "id":
                errors.append(f"{cid}: field '{f}' must be a non-empty descriptive string")

        arena = card.get("arena", "")
        if arena not in valid_arenas:
            errors.append(f"{cid}: unknown arena '{arena}'")
        else:
            arena_counts[arena] += 1

        for f in REQUIRED_LIST_FIELDS:
            val = card.get(f)
            if not isinstance(val, list) or len(val) == 0:
                errors.append(f"{cid}: field '{f}' must be a non-empty list")
            elif f == "use_cases" and not (2 <= len(val) <= 3):
                errors.append(f"{cid}: 'use_cases' must contain 2-3 workflows, got {len(val)}")
            elif any(not isinstance(item, str) or not item.strip() for item in val):
                errors.append(f"{cid}: field '{f}' contains blank or non-string item")

        for sf in SCORE_FIELDS:
            val = card.get(sf)
            if not isinstance(val, int) or not (1 <= val <= 10):
                errors.append(f"{cid}: score '{sf}' must be an integer 1..10, got {val!r}")

        if all(isinstance(card.get(sf), int) for sf in SCORE_FIELDS):
            expected = compute_composite_score(card)
            actual = card.get("composite_priority_score")
            if not isinstance(actual, (int, float)) or abs(float(actual) - expected) > 0.01:
                errors.append(
                    f"{cid}: composite_priority_score={actual!r} does not match formula {expected}"
                )

        est_h = card.get("estimated_hours_to_mvp")
        if not isinstance(est_h, (int, float)) or est_h <= 0:
            errors.append(f"{cid}: estimated_hours_to_mvp must be > 0, got {est_h!r}")

        deadline = card.get("deadline_date")
        if deadline is not None:
            if not isinstance(deadline, str):
                errors.append(f"{cid}: deadline_date must be YYYY-MM-DD or null")
            else:
                try:
                    date.fromisoformat(deadline)
                except ValueError:
                    errors.append(f"{cid}: invalid ISO deadline_date '{deadline}'")

    for arena in ARENAS:
        c = arena_counts[arena]
        if not (6 <= c <= 8):
            errors.append(f"Arena '{arena}' has {c} cards (expected 6..8)")

    return errors


def rank_opportunities(
    cards: Sequence[dict[str, Any]],
    *,
    sort_by: str = "composite",
) -> list[dict[str, Any]]:
    """Return deterministically sorted opportunities."""
    if sort_by == "deadline":
        return sorted(
            cards,
            key=lambda c: (
                0 if c.get("deadline_date") else 1,
                c.get("deadline_date") or "9999-12-31",
                -float(c["composite_priority_score"]),
                c["id"],
            ),
        )
    if sort_by == "impact":
        return sorted(
            cards,
            key=lambda c: (-int(c["impact_1_10"]), -float(c["composite_priority_score"]), c["id"]),
        )
    if sort_by == "speed":
        return sorted(
            cards,
            key=lambda c: (
                -int(c["speed_to_ship_1_10"]),
                float(c["estimated_hours_to_mvp"]),
                -float(c["composite_priority_score"]),
                c["id"],
            ),
        )
    if sort_by == "readiness":
        return sorted(
            cards,
            key=lambda c: (-int(c["asset_readiness_1_10"]), -float(c["composite_priority_score"]), c["id"]),
        )
    return sorted(
        cards,
        key=lambda c: (
            -float(c["composite_priority_score"]),
            -int(c["impact_1_10"]),
            -int(c["leverage_1_10"]),
            c["id"],
        ),
    )


def filter_opportunities(
    cards: Sequence[dict[str, Any]],
    *,
    arena: str | None = None,
    max_hours: float | None = None,
    deadline_urgent: bool = False,
    min_leverage: int | None = None,
) -> list[dict[str, Any]]:
    """Filter cards by arena substring, max MVP hours, urgency, or leverage."""
    out: list[dict[str, Any]] = []
    arena_q = arena.strip().lower() if arena else None
    for card in cards:
        if arena_q and arena_q not in card["arena"].lower():
            continue
        if max_hours is not None and float(card["estimated_hours_to_mvp"]) > max_hours:
            continue
        if deadline_urgent and not bool(card.get("deadline_urgent", False)):
            continue
        if min_leverage is not None and int(card["leverage_1_10"]) < min_leverage:
            continue
        out.append(card)
    return out


def _build_weighted_field_tokens(card: dict[str, Any]) -> list[tuple[str, float, list[str]]]:
    return [
        ("title", 3.0, tokenize(card["title"])),
        ("tags", 2.4, tokenize(" ".join(card.get("tags", [])))),
        ("situation", 2.5, tokenize(card["situation"])),
        ("opportunity", 2.0, tokenize(card["opportunity"])),
        ("use_cases", 1.8, tokenize(" ".join(card["use_cases"]))),
        ("assets_reused", 1.7, tokenize(" ".join(card["assets_reused"]))),
        ("teleion_intel_synergy", 1.5, tokenize(card["teleion_intel_synergy"])),
        ("arena", 1.4, tokenize(card["arena"])),
        ("avoidable_antipatterns", 1.2, tokenize(" ".join(card["avoidable_antipatterns"]))),
        ("first_hour_action", 1.2, tokenize(card["first_hour_action"])),
    ]


def match_situation(
    query: str,
    cards: Sequence[dict[str, Any]],
    *,
    top_k: int = 5,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[dict[str, Any]]:
    """Field-weighted BM25 + domain-alias situation matcher.

    Returns a list of dicts:
      { "card": <card>, "match_score": float, "bm25_score": float, "matched_terms": list[str] }
    """
    q_direct = set(tokenize(query, expand_synonyms=False))
    q_expanded = set(tokenize(query, expand_synonyms=True))
    if not q_expanded:
        ranked = rank_opportunities(cards)[:top_k]
        return [
            {
                "card": c,
                "match_score": float(c["composite_priority_score"]),
                "bm25_score": 0.0,
                "matched_terms": [],
            }
            for c in ranked
        ]

    n_docs = len(cards)
    doc_fields: list[list[tuple[str, float, Counter[str], int]]] = []
    df: Counter[str] = Counter()
    doc_lengths: list[float] = []

    for card in cards:
        fields_raw = _build_weighted_field_tokens(card)
        seen_in_doc: set[str] = set()
        parsed_fields: list[tuple[str, float, Counter[str], int]] = []
        total_len = 0.0
        for fname, weight, toks in fields_raw:
            cnt = Counter(toks)
            parsed_fields.append((fname, weight, cnt, len(toks)))
            total_len += len(toks)
            seen_in_doc.update(cnt.keys())
        for t in seen_in_doc:
            df[t] += 1
        doc_fields.append(parsed_fields)
        doc_lengths.append(max(1.0, total_len))

    avg_dl = sum(doc_lengths) / max(1, n_docs)

    results: list[dict[str, Any]] = []
    for idx, card in enumerate(cards):
        bm25 = 0.0
        direct_hits: set[str] = set()
        syn_hits: set[str] = set()
        dl = doc_lengths[idx]

        # Build weighted term frequency across fields
        weighted_tf: dict[str, float] = {}
        for _, weight, cnt, _ in doc_fields[idx]:
            for term, freq in cnt.items():
                weighted_tf[term] = weighted_tf.get(term, 0.0) + weight * freq

        for qterm in q_expanded:
            tf = weighted_tf.get(qterm, 0.0)
            if tf <= 0.0:
                continue
            doc_freq = df.get(qterm, 0)
            idf = math.log(1.0 + (n_docs - doc_freq + 0.5) / (doc_freq + 0.5))
            # Direct query terms weigh 1.0; expanded domain aliases weigh 0.45
            q_weight = 1.0 if qterm in q_direct else 0.45
            denom = tf + k1 * (1.0 - b + b * (dl / avg_dl))
            bm25 += q_weight * idf * ((tf * (k1 + 1.0)) / denom)
            if qterm in q_direct:
                direct_hits.add(qterm)
            else:
                syn_hits.add(qterm)

        # Phrase bonus when consecutive direct tokens appear in title or situation
        q_clean = " ".join(_TOKEN_RE.findall(query.lower()))
        title_sit = f"{card['title']} {card['situation']}".lower()
        phrase_bonus = 0.0
        words = [w for w in q_clean.split() if w not in STOPWORDS]
        for i in range(len(words) - 1):
            bigram = f"{words[i]} {words[i + 1]}"
            if bigram in title_sit:
                phrase_bonus += 2.2

        # Small priority tie-breaker so high-leverage/ready cards win close matches
        priority_tiebreak = 0.015 * float(card["composite_priority_score"])
        total_score = bm25 + phrase_bonus + (priority_tiebreak if (direct_hits or syn_hits) else 0.0)

        if direct_hits or syn_hits:
            matched_display = sorted(direct_hits) + [t for t in sorted(syn_hits) if t not in direct_hits]
            results.append({
                "card": card,
                "match_score": round(total_score, 3),
                "bm25_score": round(bm25 + phrase_bonus, 3),
                "matched_terms": matched_display[:10],
            })

    results.sort(
        key=lambda r: (
            -r["match_score"],
            -float(r["card"]["composite_priority_score"]),
            r["card"]["id"],
        )
    )
    return results[:top_k]


def export_markdown_playbook(
    cards: Sequence[dict[str, Any]],
    output_path: Path | str,
    meta: dict[str, Any] | None = None,
) -> Path:
    """Export a comprehensive executive Markdown playbook from the JSON matrix."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = meta or {}

    ranked = rank_opportunities(cards)
    urgent = rank_opportunities(
        [c for c in cards if c.get("deadline_urgent")], sort_by="deadline"
    )
    avg_composite = sum(float(c["composite_priority_score"]) for c in cards) / max(1, len(cards))
    quick_wins = [c for c in cards if float(c["estimated_hours_to_mvp"]) <= 6.0]

    lines: list[str] = []
    lines.append("# Teleion Opportunity × Situation × Use-Case Executive Playbook")
    lines.append("")
    lines.append(
        f"> **Generated From:** `data/opportunities_54.json` · **Cards:** `{len(cards)}` across `{len(ARENAS)}` Arenas · "
        f"**Average Priority Score:** `{avg_composite:.2f}/100` · **Urgent Calendar Deadlines:** `{len(urgent)}` · "
        f"**Quick Wins (<= 6h MVP):** `{len(quick_wins)}`"
    )
    lines.append("")
    if meta.get("reference_date"):
        lines.append(f"- **Reference Date:** `{meta['reference_date']}`")
    if meta.get("compute_budget"):
        lines.append(f"- **Verified Compute Reserve:** `{meta['compute_budget']}`")
    if meta.get("scoring_formula"):
        lines.append(f"- **Scoring Formula:** `{meta['scoring_formula']}`")
    lines.append("")

    # 1. Immediate Deadline Strip
    lines.append("## 1. Urgent Calendar Deadlines (Dec 31, 2026 -> Feb 1, 2027)")
    lines.append("")
    lines.append("| Deadline | ID | Opportunity | Composite | Est. MVP | First-Hour Action |")
    lines.append("|---|---|---|---:|---:|---|")
    for c in urgent:
        dl = c.get("deadline_date") or "Immediate"
        fha = c["first_hour_action"].replace("|", "\\|")
        if len(fha) > 110:
            fha = fha[:107] + "..."
        lines.append(
            f"| **{dl}** | `{c['id']}` | **{c['title']}** | `{c['composite_priority_score']:.2f}` | "
            f"`{c['estimated_hours_to_mvp']}h` | {fha} |"
        )
    lines.append("")

    # 2. Top 15 Ranked Priority Queue
    lines.append("## 2. Top-15 Ranked Priority Execution Queue")
    lines.append("")
    lines.append("| Rank | ID | Arena | Opportunity | Impact | Lev | Speed | Ready | Score |")
    lines.append("|---:|---|---|---|---:|---:|---:|---:|---:|")
    for i, c in enumerate(ranked[:15], start=1):
        arena_short = c["arena"].split("&")[0].strip()
        lines.append(
            f"| {i} | `{c['id']}` | {arena_short} | **{c['title']}** | "
            f"{c['impact_1_10']} | {c['leverage_1_10']} | {c['speed_to_ship_1_10']} | "
            f"{c['asset_readiness_1_10']} | **{c['composite_priority_score']:.2f}** |"
        )
    lines.append("")

    # 3. Arena Summary Matrix
    lines.append("## 3. 8-Arena Portfolio Coverage")
    lines.append("")
    lines.append("| # | Arena | Cards | Avg Score | Urgent | Top Opportunity |")
    lines.append("|---:|---|---:|---:|---:|---|")
    for idx, arena in enumerate(ARENAS, start=1):
        acards = [c for c in cards if c["arena"] == arena]
        aavg = sum(float(c["composite_priority_score"]) for c in acards) / max(1, len(acards))
        aurg = sum(1 for c in acards if c.get("deadline_urgent"))
        atop = rank_opportunities(acards)[0] if acards else None
        top_str = f"`{atop['id']}` {atop['title']} ({atop['composite_priority_score']:.2f})" if atop else "-"
        lines.append(f"| {idx} | **{arena}** | {len(acards)} | `{aavg:.2f}` | {aurg} | {top_str} |")
    lines.append("")

    # 4. Complete 54-Card Breakdown by Arena
    lines.append("## 4. Complete 54 Opportunity × Situation × Use-Case Cards")
    lines.append("")
    for idx, arena in enumerate(ARENAS, start=1):
        lines.append(f"### Arena {idx}: {arena}")
        lines.append("")
        acards = rank_opportunities([c for c in cards if c["arena"] == arena])
        for c in acards:
            dl_badge = f" · **DEADLINE: `{c['deadline_date']}`**" if c.get("deadline_date") else ""
            lines.append(
                f"#### `{c['id']}` — {c['title']} (`Score: {c['composite_priority_score']:.2f}/100`{dl_badge})"
            )
            lines.append("")
            lines.append(
                f"- **Scores:** Impact `{c['impact_1_10']}/10` · Leverage `{c['leverage_1_10']}/10` · "
                f"Speed `{c['speed_to_ship_1_10']}/10` · Readiness `{c['asset_readiness_1_10']}/10` · "
                f"Est. MVP `{c['estimated_hours_to_mvp']}h`"
            )
            lines.append(f"- **Situation:** {c['situation']}")
            lines.append(f"- **Asymmetric Opportunity:** {c['opportunity']}")
            lines.append("- **Concrete Use Cases:**")
            for uc in c["use_cases"]:
                lines.append(f"  - {uc}")
            lines.append(f"- **Assets Reused:** {', '.join(f'`{a}`' for a in c['assets_reused'])}")
            lines.append(f"- **Teleion Intel / Org Brain Synergy:** {c['teleion_intel_synergy']}")
            lines.append(
                f"- **Avoidable Antipatterns:** {' | '.join(c['avoidable_antipatterns'])}"
            )
            lines.append(f"- **First-Hour Action:** `{c['first_hour_action']}`")
            lines.append("")

    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _print_ranked(cards: Sequence[dict[str, Any]], limit: int) -> None:
    subset = cards[:limit]
    print(f"Showing {len(subset)} of {len(cards)} opportunities:\n")
    for idx, c in enumerate(subset, start=1):
        dl = f" [DEADLINE {c['deadline_date']}]" if c.get("deadline_date") else ""
        print(
            f"{idx:2d}. [{c['id']}] {c['title']} — Score {c['composite_priority_score']:.2f}{dl}\n"
            f"    Arena: {c['arena']} | MVP: {c['estimated_hours_to_mvp']}h | "
            f"I:{c['impact_1_10']} L:{c['leverage_1_10']} S:{c['speed_to_ship_1_10']} R:{c['asset_readiness_1_10']}\n"
            f"    First-Hour: {c['first_hour_action']}\n"
        )


def _print_matches(query: str, matches: Sequence[dict[str, Any]]) -> None:
    print(f'Situation Match Results for: "{query}" ({len(matches)} matches)\n')
    for idx, m in enumerate(matches, start=1):
        c = m["card"]
        dl = f" [DEADLINE {c['deadline_date']}]" if c.get("deadline_date") else ""
        terms = ", ".join(m["matched_terms"]) if m["matched_terms"] else "priority fallback"
        print(
            f"{idx}. [{c['id']}] {c['title']} (Match: {m['match_score']:.2f} | Priority: {c['composite_priority_score']:.2f}){dl}\n"
            f"   Matched Terms: {terms}\n"
            f"   Situation: {c['situation']}\n"
            f"   Assets Reused: {', '.join(c['assets_reused'])}\n"
            f"   Use Cases: {' ; '.join(c['use_cases'])}\n"
            f"   Dodge Antipatterns: {' ; '.join(c['avoidable_antipatterns'])}\n"
            f"   First-Hour Action: {c['first_hour_action']}\n"
        )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Teleion Opportunity x Situation x Use-Case Scoring & Matcher Engine"
    )
    parser.add_argument(
        "--data",
        default=str(DEFAULT_DATA_PATH),
        help="Path to opportunities JSON dataset (default: data/opportunities_54.json)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=None,
        help="Show top N ranked opportunities",
    )
    parser.add_argument(
        "--situation",
        type=str,
        default=None,
        help="Free-text situation query for BM25 opportunity matching",
    )
    parser.add_argument(
        "--arena",
        type=str,
        default=None,
        help="Filter by arena name or substring",
    )
    parser.add_argument(
        "--max-hours",
        type=float,
        default=None,
        help="Filter to opportunities with estimated_hours_to_mvp <= N",
    )
    parser.add_argument(
        "--min-leverage",
        type=int,
        default=None,
        help="Filter to opportunities with leverage_1_10 >= N",
    )
    parser.add_argument(
        "--deadline-urgent",
        action="store_true",
        help="Filter to urgent calendar deadline opportunities",
    )
    parser.add_argument(
        "--sort",
        choices=("composite", "deadline", "impact", "speed", "readiness"),
        default="composite",
        help="Sort mode for ranked listing",
    )
    parser.add_argument(
        "--export-markdown",
        type=str,
        default=None,
        help="Export full executive Markdown playbook to target path",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate dataset schema, counts, arenas, and score formulas",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON output",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    meta, cards = load_opportunities(args.data)

    if args.validate:
        errors = validate_opportunities(cards)
        if args.json:
            print(json.dumps({"ok": not errors, "count": len(cards), "errors": errors}, indent=2))
        elif errors:
            print(f"[FAIL] {len(errors)} validation errors:")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"[PASS] Validated {len(cards)} opportunities across {len(ARENAS)} arenas (0 errors).")
        return 0 if not errors else 2

    if args.export_markdown:
        out_path = export_markdown_playbook(cards, args.export_markdown, meta=meta)
        if args.json:
            print(json.dumps({"exported": str(out_path), "cards": len(cards)}, indent=2))
        else:
            print(f"[OK] Exported {len(cards)}-card Markdown playbook to {out_path}")
        if not args.situation and args.top is None:
            return 0

    filtered = filter_opportunities(
        cards,
        arena=args.arena,
        max_hours=args.max_hours,
        deadline_urgent=args.deadline_urgent,
        min_leverage=args.min_leverage,
    )

    if args.situation:
        top_k = args.top if args.top is not None else 5
        matches = match_situation(args.situation, filtered, top_k=top_k)
        if args.json:
            print(json.dumps({"query": args.situation, "matches": matches}, indent=2, ensure_ascii=False))
        else:
            _print_matches(args.situation, matches)
        return 0

    sort_mode = "deadline" if (args.deadline_urgent and args.sort == "composite") else args.sort
    ranked = rank_opportunities(filtered, sort_by=sort_mode)
    limit = args.top if args.top is not None else len(ranked)
    if args.json:
        print(json.dumps({"count": len(ranked[:limit]), "opportunities": ranked[:limit]}, indent=2, ensure_ascii=False))
    else:
        _print_ranked(ranked, limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
