#!/usr/bin/env python3
"""paper-to-story: Convert a Academic Research Paper (markdown,txt,tex) into a source-verified StoryPackage."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

HARNESS_NAME = "paper-to-story"
DOMAIN_LABEL = "Academic Research Paper"
SCHEMA_VERSION = "1.0.0"

_NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)?(?:%|x|ms|s|Hz|kHz|MB|GB|TB|km|m|ft)?\b")
_DATE_RE = re.compile(
    r"\b(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}|(?:19|20)\d{2})\b"
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "story"


def _estimate_duration(text: str, wpm: float = 145.0) -> float:
    words = max(1, len(re.findall(r"[A-Za-z0-9]+", text)))
    return round(max(3.2, (words / wpm) * 60.0 + 0.6), 2)


def _extract_sections(raw_text: str) -> Dict[str, Any]:
    lines = raw_text.splitlines()
    doc_title = ""
    sections: List[Dict[str, str]] = []
    cur_heading = "Overview"
    buf: List[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# ") and not doc_title:
            doc_title = stripped[2:].strip()
            continue
        if re.match(r"^##+\s+", stripped):
            if buf:
                sections.append({"heading": cur_heading, "body": "\n".join(buf).strip()})
                buf = []
            cur_heading = re.sub(r"^##+\s+", "", stripped).strip()
            continue
        buf.append(line)

    if buf:
        sections.append({"heading": cur_heading, "body": "\n".join(buf).strip()})

    if not doc_title:
        for line in lines:
            if line.strip():
                doc_title = line.strip().lstrip("# ").strip()[:90]
                break
    return {"title": doc_title or "Paper To Story Brief", "sections": sections}


def _extract_verified_claims(raw_text: str, source_id: str, source_url: str, max_claims: int = 8) -> List[Dict[str, Any]]:
    """Extract verbatim sentences anchored with exact char_start/char_end offsets in raw_text."""
    parsed = _extract_sections(raw_text)
    candidates: List[tuple[int, str, str, int, int]] = []
    search_cursor = 0

    for sec in parsed["sections"]:
        heading = sec["heading"]
        body = sec["body"]
        for m in re.finditer(r"[^\n.!?]+[.!?]", body):
            sent = m.group(0).strip()
            if len(sent) < 28 or sent.startswith("#") or sent.startswith("|"):
                continue
            idx = raw_text.find(sent, search_cursor)
            if idx < 0:
                idx = raw_text.find(sent)
            if idx < 0:
                continue
            search_cursor = idx + len(sent)
            nums = _NUM_RE.findall(sent)
            dates = _DATE_RE.findall(sent)
            score = len(nums) * 3 + len(dates) * 2 + (2 if any(k in heading.lower() for k in ("result", "abstract", "method", "finding", "metric")) else 1)
            candidates.append((score, heading, sent, idx, idx + len(sent)))

    # Keep top scored claims in original reading order
    top = sorted(candidates, key=lambda x: (-x[0], x[3]))[:max_claims]
    top.sort(key=lambda x: x[3])

    claims: List[Dict[str, Any]] = []
    for i, (_sc, heading, sent, start, end) in enumerate(top, start=1):
        exact_ok = raw_text[start:end] == sent
        nums = _NUM_RE.findall(sent)
        dates = _DATE_RE.findall(sent)
        cat = "metric" if nums else ("date" if dates else "fact")
        claims.append(
            {
                "claim_id": f"C-{i:02d}",
                "text": sent,
                "category": cat,
                "anchor": {
                    "source_id": source_id,
                    "locator": heading,
                    "quote_excerpt": sent,
                    "char_start": start,
                    "char_end": end,
                    "url": source_url,
                },
                "numeric_values": nums,
                "date_mentions": dates,
                "verified": exact_ok,
            }
        )
    return claims


def build_story_package(
    input_path: Path | str,
    source_url: str = "",
    source_license: str = "CC-BY-4.0",
    attribution: str = "",
) -> Dict[str, Any]:
    """Ingest a Academic Research Paper file and construct a verified StoryPackage dict."""
    in_path = Path(input_path)
    raw_bytes = in_path.read_bytes()
    raw_text = raw_bytes.decode("utf-8", errors="replace")
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    parsed = _extract_sections(raw_text)
    doc_title = parsed["title"]
    source_id = _slugify(doc_title)
    claims = _extract_verified_claims(raw_text, source_id=source_id, source_url=source_url, max_claims=8)
    if not claims:
        raise ValueError(f"No verifiable sentence claims extracted from {in_path.name}")

    c0 = claims[0]
    c1 = claims[min(1, len(claims) - 1)]
    c_last = claims[-1]

    hooks = [
        {
            "variant_id": "H-01",
            "strategy": "contrarian_metric",
            "title": "Lead With Measured Evidence",
            "spoken_line": c0["text"],
            "visual_opener": "Animated headline metric card locking onto primary verified measurement.",
            "duration_s": _estimate_duration(c0["text"]),
            "claim_ids": [c0["claim_id"]],
        },
        {
            "variant_id": "H-02",
            "strategy": "curiosity_gap",
            "title": "Frame The Core Question",
            "spoken_line": f"Why does {doc_title} matter? {c1['text']}",
            "visual_opener": "Split-frame problem setup revealing measured outcome after beat pause.",
            "duration_s": _estimate_duration(f"Why does {doc_title} matter? {c1['text']}"),
            "claim_ids": [c0["claim_id"], c1["claim_id"]],
        },
        {
            "variant_id": "H-03",
            "strategy": "visual_immersion",
            "title": "Enter Through Primary Artifact",
            "spoken_line": f"Step inside the source record: {c_last['text']}",
            "visual_opener": "Slow macro push-in over structured diagram and primary citation anchor.",
            "duration_s": _estimate_duration(f"Step inside the source record: {c_last['text']}"),
            "claim_ids": [c_last["claim_id"]],
        },
    ]

    phases = ["hook", "setup", "escalation", "pivot", "proof", "resolution"]
    tensions = [0.76, 0.48, 0.66, 0.82, 0.94, 0.62]
    beats: List[Dict[str, Any]] = []
    for idx, c in enumerate(claims[: len(phases)]):
        beats.append(
            {
                "beat_id": f"B-{idx + 1:02d}",
                "phase": phases[idx],
                "title": f"{c['anchor']['locator']} — {phases[idx].capitalize()}",
                "summary": c["text"][:140],
                "target_duration_s": _estimate_duration(c["text"]),
                "tension_score": tensions[idx],
                "claim_ids": [c["claim_id"]],
            }
        )

    shots: List[Dict[str, Any]] = []
    cursor = 0.0
    for idx, c in enumerate(claims, start=1):
        dur = _estimate_duration(c["text"])
        in_s = round(cursor, 2)
        out_s = round(cursor + dur, 2)
        cursor = out_s
        beat_id = f"B-{min(idx, len(beats)):02d}"
        date_lbl = c["date_mentions"][0] if c["date_mentions"] else ""
        shots.append(
            {
                "shot_number": idx,
                "beat_id": beat_id,
                "label": f"{c['anchor']['locator']} ({c['category'].capitalize()})",
                "in_s": in_s,
                "out_s": out_s,
                "duration_s": round(out_s - in_s, 2),
                "camera_move": "Measured technical push-in" if idx % 2 else "Annotated callout pan",
                "visual_treatment": f"Academic Research Paper structured card anchored to {c['anchor']['locator']}",
                "action": f"Display verified excerpt from {c['anchor']['locator']}.",
                "narration": c["text"],
                "sound_cues": ["Music: minimal analytical pulse (-20 dB)", "SFX: subtle citation lock tick"],
                "lower_third": {
                    "line1": doc_title,
                    "line2": f"{c['anchor']['locator']} · {c['claim_id']}",
                    "date_label": date_lbl,
                    "source_credit": attribution or in_path.name,
                    "style": "technical",
                },
                "asset_ref": f"A-{idx:02d}",
                "frame_svg": "",
                "claim_ids": [c["claim_id"]],
                "metadata": {"headline_metric": c["numeric_values"][0] if c["numeric_values"] else ""},
            }
        )

    verified_count = sum(1 for c in claims if c["verified"])
    failed_ids = [c["claim_id"] for c in claims if not c["verified"]]
    all_ok = verified_count == len(claims)

    return {
        "harness": HARNESS_NAME,
        "story_id": f"{HARNESS_NAME}-{source_id}",
        "title": doc_title,
        "subtitle": f"Verified Academic Research Paper Storyboard · {verified_count} Source-Anchored Claims",
        "logline": c0["text"],
        "source_title": doc_title,
        "generated_at": _utc_now_iso(),
        "total_duration_s": round(cursor, 2),
        "hooks": hooks,
        "beats": beats,
        "claims": claims,
        "shots": shots,
        "audio_map": [
            {
                "cue_type": "music",
                "timestamp_s": 0.0,
                "duration_s": round(cursor, 2),
                "description": "Clean analytical documentary pulse",
                "level_db": -20.0,
            }
        ],
        "assets": [
            {
                "asset_id": "A-01",
                "kind": "diagram",
                "path_or_url": in_path.name,
                "caption": f"Primary source artifact: {doc_title}",
                "credit": attribution or in_path.name,
                "license": source_license,
            }
        ],
        "provenance": {
            "source_path": in_path.name,
            "source_url": source_url,
            "source_sha256": sha256,
            "source_bytes": len(raw_bytes),
            "source_license": source_license,
            "attribution": attribution or f"{doc_title} (Academic Research Paper)",
            "ingested_at": _utc_now_iso(),
            "verified_claim_count": verified_count,
            "total_claim_count": len(claims),
            "all_claims_verified": all_ok,
            "failed_claim_ids": failed_ids,
        },
        "schema_version": SCHEMA_VERSION,
        "metadata": {
            "domain": DOMAIN_LABEL,
            "section_count": len(parsed["sections"]),
        },
    }


def export_package(pkg: Dict[str, Any], out_dir: Path | str) -> Dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    story_path = out / "story.json"
    prov_path = out / "provenance.json"
    narration_path = out / "narration.md"

    story_path.write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")
    prov_report = {
        "story_id": pkg["story_id"],
        "harness": pkg["harness"],
        "all_passed": bool(pkg["provenance"]["all_claims_verified"]),
        "verified_claim_count": pkg["provenance"]["verified_claim_count"],
        "total_claim_count": pkg["provenance"]["total_claim_count"],
        "source_sha256": pkg["provenance"]["source_sha256"],
        "failed_claim_ids": pkg["provenance"]["failed_claim_ids"],
    }
    prov_path.write_text(json.dumps(prov_report, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        f"# {pkg['title']}",
        "",
        f"> {pkg['subtitle']}",
        "",
        "## Hooks",
        "",
        *[f"- **{h['variant_id']} ({h['strategy']})**: {h['spoken_line']}" for h in pkg["hooks"]],
        "",
        "## Timed Shots",
        "",
        *[
            f"### Shot {s['shot_number']:02d} — {s['label']} (`{s['in_s']:.2f}s` → `{s['out_s']:.2f}s`)\n{s['narration']}\n"
            for s in pkg["shots"]
        ],
    ]
    narration_path.write_text("\n".join(md_lines), encoding="utf-8")
    return {
        "story_json": str(story_path),
        "provenance_json": str(prov_path),
        "narration_md": str(narration_path),
    }


def run_cli(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=f"{HARNESS_NAME}: {DOMAIN_LABEL} -> StoryPackage")
    parser.add_argument("--input", required=True, help="Path to source document")
    parser.add_argument("--out", required=True, help="Output directory for story.json + provenance.json")
    parser.add_argument("--source-url", default="", help="Optional canonical URL")
    parser.add_argument("--license", default="CC-BY-4.0", help="Source license label")
    parser.add_argument("--attribution", default="", help="Attribution string")
    args = parser.parse_args(argv)

    pkg = build_story_package(
        input_path=args.input,
        source_url=args.source_url,
        source_license=args.license,
        attribution=args.attribution,
    )
    outputs = export_package(pkg, args.out)
    print(
        f"[{HARNESS_NAME}] Exported {pkg['provenance']['verified_claim_count']}/{pkg['provenance']['total_claim_count']} "
        f"verified claims ({pkg['total_duration_s']}s) -> {outputs['story_json']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
