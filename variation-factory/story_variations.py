#!/usr/bin/env python3
"""
6-Profile Multi-Platform Story Variation Transformer.

Transforms any source-verified StoryPackage JSON into 6 platform-, aspect-,
and pacing-calibrated variations while preserving 100% claim provenance and
sanitizing any local filesystem paths:

  1. youtube_doc_16x9       — Documentary 16:9, measured authoritative pacing (145 WPM)
  2. viral_short_9x16       — Vertical 9:16 Reels/Shorts/TikTok, <=2.2s hook (175 WPM)
  3. technical_deep_dive    — Engineer explainer with verified metric/architecture callouts (135 WPM)
  4. archival_broadcast     — 4:3 dated lower-thirds + Ken Burns archival zoom-boxes (130 WPM)
  5. cinematic_teaser       — 2.39:1 <=30s high-tension trailer cut with dramatic audio swells (150 WPM)
  6. social_carousel_thread — 4:5 exact 10-slide carousel + X/Bluesky/LinkedIn thread + alt-text
"""

from __future__ import annotations

import argparse
import copy
import html
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_PROFILES_PATH = ROOT_DIR / "recipes" / "story_6_profiles.json"

_LOCAL_HOME_RE = re.compile(r"(?:/Users/[^/\s\"']+|/home/[^/\s\"']+|[A-Za-z]:\\Users\\[^\\\s\"']+)")


def sanitize_path_str(val: str) -> str:
    """Strip any user-home absolute path prefix to prevent local path / PII leaks."""
    if not val:
        return val
    cleaned = _LOCAL_HOME_RE.sub("", val).lstrip("/\\")
    # Collapse common project prefixes to repo-relative portable path
    for marker in ("examples/inputs/", "inputs/", "outputs/"):
        idx = cleaned.find(marker)
        if idx >= 0:
            return cleaned[idx:]
    if "/" in cleaned or "\\" in cleaned:
        return Path(cleaned).name
    return cleaned


def load_profiles(path: Optional[Path | str] = None) -> List[Dict[str, Any]]:
    p = Path(path) if path else DEFAULT_PROFILES_PATH
    data = json.loads(p.read_text(encoding="utf-8"))
    return data["profiles"]


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", text or ""))


def spoken_duration_s(text: str, wpm: float, min_s: float = 1.6, pad_s: float = 0.45) -> float:
    wc = max(1, word_count(text))
    return round(max(min_s, (wc / float(wpm)) * 60.0 + pad_s), 2)


def _trim_to_words(text: str, max_words: int) -> str:
    words = (text or "").strip().split()
    if len(words) <= max_words:
        return (text or "").strip()
    cut = " ".join(words[:max_words]).rstrip(",;:-")
    if cut and cut[-1] not in ".!?":
        cut += "."
    return cut


def _punchy_hook_line(pkg: Dict[str, Any], max_words: int = 6) -> str:
    """Derive an ultra-punchy verified opener strictly from existing claims/title (zero invented facts)."""
    claims = pkg.get("claims", [])
    title = pkg.get("title", "Verified Brief").strip()
    if claims:
        c0 = claims[0]
        nums = c0.get("numeric_values", [])
        text = c0.get("text", "")
        # Look for a percentage or crisp headline metric directly in verified claim 0
        m_pct = re.search(r"\b(\d+(?:\.\d+)?)\s*percent\b", text, re.I)
        if m_pct:
            short_title = " ".join(title.split()[:2])
            return f"{short_title}: just {m_pct.group(1)} percent."
        if nums:
            return _trim_to_words(text, max_words)
    return _trim_to_words(pkg.get("logline") or title, max_words)


def _format_srt_ts(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hh, rem = divmod(ms, 3_600_000)
    mm, rem = divmod(rem, 60_000)
    ss, msec = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{msec:03d}"


def _format_vtt_ts(seconds: float) -> str:
    return _format_srt_ts(seconds).replace(",", ".")


def _wrap_caption(text: str, max_chars: int) -> str:
    words = (text or "").split()
    lines: List[str] = []
    cur: List[str] = []
    cur_len = 0
    for w in words:
        add = len(w) + (1 if cur else 0)
        if cur and cur_len + add > max_chars:
            lines.append(" ".join(cur))
            cur = [w]
            cur_len = len(w)
        else:
            cur.append(w)
            cur_len += add
    if cur:
        lines.append(" ".join(cur))
    return "\n".join(lines[:3])


def build_captions(shots: List[Dict[str, Any]], max_chars: int = 56) -> Tuple[str, str]:
    srt_blocks: List[str] = []
    vtt_blocks: List[str] = ["WEBVTT", ""]
    for idx, shot in enumerate(shots, start=1):
        t_in = float(shot["in_s"])
        t_out = float(shot["out_s"])
        body = _wrap_caption(shot.get("narration", ""), max_chars=max_chars)
        srt_blocks.append(f"{idx}\n{_format_srt_ts(t_in)} --> {_format_srt_ts(t_out)}\n{body}\n")
        vtt_blocks.append(f"{_format_vtt_ts(t_in)} --> {_format_vtt_ts(t_out)}\n{body}\n")
    return "\n".join(srt_blocks), "\n".join(vtt_blocks)


def build_narration_md(var_pkg: Dict[str, Any]) -> str:
    vp = var_pkg["variation_profile"]
    lines = [
        f"# {var_pkg['title']} — {vp['name']}",
        "",
        f"- **Profile**: `{vp['id']}` ({vp['platform']})",
        f"- **Aspect / Resolution**: `{vp['aspect_ratio']}` (`{vp['resolution'][0]}x{vp['resolution'][1]}`)",
        f"- **Target Pacing**: `{vp['target_wpm']} WPM` · **Total Duration**: `{var_pkg['total_duration_s']}s`",
        f"- **Safe Zone**: top `{vp['safe_zone']['top_pct']}%`, bottom `{vp['safe_zone']['bottom_pct']}%`, left `{vp['safe_zone']['left_pct']}%`, right `{vp['safe_zone']['right_pct']}%`",
        f"- **Source Provenance**: {var_pkg['provenance'].get('attribution', '')} (`{var_pkg['provenance'].get('verified_claim_count', 0)}/{var_pkg['provenance'].get('total_claim_count', 0)}` claims verified)",
        "",
        "## Shot-by-Shot Timed Script",
        "",
    ]
    for s in var_pkg["shots"]:
        lines.append(
            f"### Shot {s['shot_number']:02d} — {s['label']} (`{s['in_s']:.2f}s` → `{s['out_s']:.2f}s`, `{s['duration_s']:.2f}s`)"
        )
        lines.append(f"- **Camera**: {s['camera_move']}")
        lines.append(f"- **Visual**: {s['visual_treatment']}")
        if s.get("sound_cues"):
            lines.append(f"- **Audio Cues**: {'; '.join(s['sound_cues'])}")
        lt = s.get("lower_third")
        if lt:
            date_part = f" [{lt.get('date_label')}]" if lt.get("date_label") else ""
            lines.append(f"- **Lower-Third ({lt.get('style', '')})**: {lt.get('line1', '')} — {lt.get('line2', '')}{date_part}")
        lines.append(f"- **Narration**: {s['narration']}")
        lines.append("")
    return "\n".join(lines)


def _build_carousel_and_thread(pkg: Dict[str, Any], profile: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], str]:
    """Generate exact 10-slide visual carousel metadata + X/Bluesky/LinkedIn thread markdown."""
    title = pkg.get("title", "Story")
    logline = pkg.get("logline", "")
    claims = pkg.get("claims", [])
    prov = pkg.get("provenance", {})
    attribution = prov.get("attribution", "Verified Source")
    source_url = prov.get("source_url", "")
    sz = profile["safe_zone"]

    slides: List[Dict[str, Any]] = []
    # Slide 1: Cover Hook
    first_metric = ""
    if claims and claims[0].get("numeric_values"):
        m_pct = re.search(r"\b\d+(?:\.\d+)?\s*percent\b", claims[0]["text"], re.I)
        first_metric = m_pct.group(0).upper() if m_pct else str(claims[0]["numeric_values"][-1])
    slides.append(
        {
            "slide_number": 1,
            "role": "cover_hook",
            "headline": title,
            "body": logline or (claims[0]["text"] if claims else title),
            "metric_callout": first_metric,
            "source_citation": attribution,
            "claim_ids": [claims[0]["claim_id"]] if claims else [],
            "safe_zone": sz,
            "alt_text": f"Cover slide titled '{title}'. {logline} Headline metric: {first_metric or 'verified data'}. Source: {attribution}.",
        }
    )

    # Slides 2..9: 8 Evidence / Claim Cards (padded gracefully if fewer than 8 claims)
    for idx in range(8):
        slide_num = idx + 2
        if idx < len(claims):
            c = claims[idx]
            nums = c.get("numeric_values", [])
            dates = c.get("date_mentions", [])
            callout = dates[0] if dates else (nums[0] if nums else f"FACT {idx + 1:02d}")
            locator = c.get("anchor", {}).get("locator", f"Section {idx + 1}")
            headline = f"{idx + 1:02d}. Verified Finding ({locator})"
            body = c["text"]
            cids = [c["claim_id"]]
        else:
            beat = pkg.get("beats", [{}])[min(idx, max(0, len(pkg.get("beats", [])) - 1))]
            callout = f"BEAT {idx + 1:02d}"
            locator = "Summary"
            headline = beat.get("title", f"Key Point {idx + 1}")
            body = beat.get("summary", logline)
            cids = list(beat.get("claim_ids", []))
        slides.append(
            {
                "slide_number": slide_num,
                "role": "verified_claim",
                "headline": headline,
                "body": body,
                "metric_callout": str(callout),
                "source_citation": f"{attribution} · {locator}",
                "claim_ids": cids,
                "safe_zone": sz,
                "alt_text": f"Slide {slide_num} of 10 ({headline}): {body} Highlighted callout: {callout}. Citation: {attribution}.",
            }
        )

    # Slide 10: Provenance & CTA Card
    sha_short = str(prov.get("source_sha256", ""))[:16]
    slides.append(
        {
            "slide_number": 10,
            "role": "provenance_outro",
            "headline": "Verified Provenance & Sources",
            "body": f"{prov.get('verified_claim_count', len(claims))}/{prov.get('total_claim_count', len(claims))} claims anchored verbatim to original source spans. License: {prov.get('source_license', 'Public Domain')}.",
            "metric_callout": f"{prov.get('verified_claim_count', len(claims))}/{prov.get('total_claim_count', len(claims))} VERIFIED",
            "source_citation": source_url or attribution,
            "claim_ids": [c["claim_id"] for c in claims],
            "safe_zone": sz,
            "alt_text": f"Closing provenance slide listing {attribution}, license {prov.get('source_license', 'Public Domain')}, and SHA-256 digest prefix {sha_short}.",
        }
    )

    # Build Thread Markdown for X (<=280 chars), Bluesky (<=300 chars), LinkedIn
    def _cap_post(prefix: str, text: str, limit: int) -> str:
        raw = f"{prefix}{text}".strip()
        if len(raw) <= limit:
            return raw
        return raw[: limit - 1].rstrip() + "…"

    x_posts = [
        _cap_post(f"{s['slide_number']}/10 ", f"{s['headline']}: {s['body']}", 276)
        for s in slides
    ]
    bsky_posts = [
        _cap_post(f"[{s['slide_number']}/10] ", f"{s['body']} ({s['metric_callout']})", 295)
        for s in slides
    ]
    linkedin_bullets = "\n".join(f"• {s['body']}" for s in slides[1:6])
    thread_md = "\n".join(
        [
            f"# {title} — Social Carousel & Multi-Platform Thread",
            "",
            f"- **Slides**: `10` (`4:5` · `1080x1350`)",
            f"- **Source**: {attribution}",
            f"- **URL**: {source_url}",
            "",
            "## X (Twitter) Thread (<= 280 chars/post)",
            "",
            *[f"**Post {i + 1}** ({len(p)} chars)\n> {p}\n" for i, p in enumerate(x_posts)],
            "## Bluesky Thread (<= 300 chars/post)",
            "",
            *[f"**Skeet {i + 1}** ({len(p)} chars)\n> {p}\n" for i, p in enumerate(bsky_posts)],
            "## LinkedIn Carousel Caption",
            "",
            f"{title} — {logline}",
            "",
            "Key verified data points from the carousel:",
            linkedin_bullets,
            "",
            f"Source: {attribution} ({source_url})",
            "",
            "## Accessible Slide Alt-Text (10/10 Slides)",
            "",
            *[f"- **Slide {s['slide_number']:02d}**: {s['alt_text']}" for s in slides],
            "",
        ]
    )
    return slides, thread_md


def transform_story_for_profile(
    source_pkg: Dict[str, Any],
    profile: Dict[str, Any],
) -> Tuple[Dict[str, Any], Optional[List[Dict[str, Any]]], Optional[str]]:
    """Transform a StoryPackage dict into a calibrated single-profile variation."""
    pkg = copy.deepcopy(source_pkg)
    pid = profile["id"]
    wpm = float(profile["target_wpm"])
    sz = profile["safe_zone"]
    claims_by_id = {c["claim_id"]: c for c in pkg.get("claims", [])}
    beats_by_id = {b["beat_id"]: b for b in pkg.get("beats", [])}

    # Sanitize provenance paths to guarantee zero local home-dir leaks
    prov = pkg.setdefault("provenance", {})
    if "source_path" in prov:
        prov["source_path"] = sanitize_path_str(str(prov["source_path"]))
    pub_date = str(pkg.get("metadata", {}).get("pub_date", "")) or "Verified Record"

    # Select & reorder hooks to lead with preferred strategy
    pref_strat = profile["preferred_hook_strategy"]
    hooks = sorted(
        pkg.get("hooks", []),
        key=lambda h: (0 if h.get("strategy") == pref_strat else 1, h.get("variant_id", "")),
    )
    if pid == "viral_short_9x16" and hooks:
        punch = _punchy_hook_line(pkg, max_words=5)
        hooks[0]["spoken_line"] = punch
        hooks[0]["duration_s"] = min(float(profile["hook_max_duration_s"]), spoken_duration_s(punch, wpm, min_s=1.4, pad_s=0.25))
    pkg["hooks"] = hooks

    orig_shots = list(pkg.get("shots", []))
    target_shots = int(profile.get("target_shots", len(orig_shots)))

    # Select shots based on profile pacing goals
    if pid == "cinematic_teaser":
        # Choose top tension beats while preserving narrative chronology
        scored = sorted(
            enumerate(orig_shots),
            key=lambda pair: float(beats_by_id.get(pair[1].get("beat_id", ""), {}).get("tension_score", 0.5)),
            reverse=True,
        )
        keep_idx = sorted([0] + [idx for idx, _ in scored if idx != 0][: max(1, target_shots - 1)])
        selected = [copy.deepcopy(orig_shots[i]) for i in keep_idx]
    elif pid == "viral_short_9x16":
        keep_idx = sorted(set([0, len(orig_shots) - 1] + list(range(1, min(len(orig_shots) - 1, target_shots - 1)))))
        selected = [copy.deepcopy(orig_shots[i]) for i in keep_idx[:target_shots]]
    elif pid == "social_carousel_thread":
        selected = [copy.deepcopy(s) for s in orig_shots]
    else:
        selected = [copy.deepcopy(s) for s in orig_shots[:target_shots]]

    carousel_slides: Optional[List[Dict[str, Any]]] = None
    thread_md: Optional[str] = None
    if pid == "social_carousel_thread":
        carousel_slides, thread_md = _build_carousel_and_thread(pkg, profile)
        # Align 10 shots 1-to-1 with 10 carousel slides
        selected = []
        for s in carousel_slides:
            selected.append(
                {
                    "shot_number": s["slide_number"],
                    "beat_id": f"SLIDE-{s['slide_number']:02d}",
                    "label": s["headline"],
                    "in_s": 0.0,
                    "out_s": 0.0,
                    "duration_s": 0.0,
                    "camera_move": "Static Editorial Card (4:5)",
                    "visual_treatment": f"Slide {s['slide_number']}/10 · Callout: {s['metric_callout']}",
                    "action": s["alt_text"],
                    "narration": s["body"],
                    "sound_cues": ["Slide swipe cue (optional muted loop)"],
                    "lower_third": {
                        "line1": s["headline"],
                        "line2": s["metric_callout"],
                        "date_label": pub_date,
                        "source_credit": s["source_citation"],
                        "style": profile["lower_third_style"],
                    },
                    "asset_ref": f"SLIDE-{s['slide_number']:02d}",
                    "frame_svg": "",
                    "claim_ids": s["claim_ids"],
                    "metadata": {"slide_role": s["role"], "alt_text": s["alt_text"]},
                }
            )

    # Retime and tailor every shot
    new_shots: List[Dict[str, Any]] = []
    cursor = 0.0
    max_total = float(profile.get("max_total_duration_s", 120.0))

    for i, s in enumerate(selected, start=1):
        narration = str(s.get("narration", "")).strip()
        cids = list(s.get("claim_ids", []))
        claim = claims_by_id.get(cids[0]) if cids else None

        if pid == "viral_short_9x16":
            if i == 1:
                narration = _punchy_hook_line(pkg, max_words=5)
                dur = min(2.2, spoken_duration_s(narration, wpm, min_s=1.4, pad_s=0.22))
            else:
                narration = _trim_to_words(narration, 17)
                dur = min(7.5, spoken_duration_s(narration, wpm, min_s=2.4, pad_s=0.25))
            s["camera_move"] = f"{profile['camera_directive_prefix']} — {s.get('camera_move', 'Cut')}"
            s["visual_treatment"] = f"9:16 vertical crop with centered kinetic captions inside safe-zone"
            s["sound_cues"] = ["SFX: quick retention pop"] if i > 1 else ["SFX: instant hook riser + sub hit"]
        elif pid == "cinematic_teaser":
            narration = _trim_to_words(narration, 11 if i > 1 else 8)
            dur = min(5.4, spoken_duration_s(narration, wpm, min_s=2.8, pad_s=0.55))
            s["camera_move"] = f"{profile['camera_directive_prefix']} — {s.get('camera_move', 'Push')}"
            s["visual_treatment"] = "2.39:1 anamorphic letterbox grade with high-contrast title card"
            trailer_cues = [
                "Music: deep sub-braam opener (-12 dB)",
                "SFX: tension string riser swell",
                "Music: percussion pulse accelerates",
                "SFX: hard silence drop before reveal",
                "Music: cinematic chord swell & resonance tail",
            ]
            s["sound_cues"] = [trailer_cues[min(i - 1, len(trailer_cues) - 1)]]
        elif pid == "technical_deep_dive":
            nums = claim.get("numeric_values", []) if claim else []
            loc = claim.get("anchor", {}).get("locator", "Primary Source") if claim else "Source"
            dur = spoken_duration_s(narration, wpm, min_s=4.0, pad_s=0.75)
            s["camera_move"] = f"{profile['camera_directive_prefix']} — {s.get('camera_move', 'Zoom')}"
            s["visual_treatment"] = f"16:9 technical blueprint + callout overlay [{', '.join(nums[:4]) or 'metrics'}]"
            s.setdefault("metadata", {})["technical_callouts"] = {
                "verified_numbers": nums,
                "source_locator": loc,
            }
            s["sound_cues"] = list(s.get("sound_cues", [])) or ["SFX: subtle telemetry lock"]
        elif pid == "archival_broadcast":
            dur = spoken_duration_s(narration, wpm, min_s=4.5, pad_s=0.8)
            # Deterministic Ken Burns archival pan/zoom box
            kb_x = round(0.06 + ((i - 1) % 3) * 0.08, 2)
            kb_y = round(0.08 + ((i - 1) % 2) * 0.08, 2)
            s["camera_move"] = f"Ken Burns Archival slow zoom (1.00x -> 1.14x @ [{kb_x},{kb_y}])"
            s["visual_treatment"] = "4:3 archival broadcast plate with dated chyron lower-third"
            s.setdefault("metadata", {})["ken_burns_zoom_box"] = {
                "x": kb_x,
                "y": kb_y,
                "w": 0.78,
                "h": 0.78,
                "zoom_start": 1.0,
                "zoom_end": 1.14,
            }
            # Enforce dated lower-third on EVERY archival shot
            dates = claim.get("date_mentions", []) if claim else []
            date_lbl = dates[0] if dates else (s.get("lower_third") or {}).get("date_label") or pub_date
            s["lower_third"] = {
                "line1": pkg.get("title", "Archival Record"),
                "line2": f"{s.get('label', 'Archive Plate')} · Verified Source",
                "date_label": date_lbl,
                "source_credit": prov.get("attribution", ""),
                "style": "archival",
            }
        elif pid == "social_carousel_thread":
            dur = spoken_duration_s(narration, wpm, min_s=3.5, pad_s=0.5)
        else:  # youtube_doc_16x9
            dur = spoken_duration_s(narration, wpm, min_s=4.0, pad_s=0.6)
            if s.get("lower_third"):
                s["lower_third"]["style"] = "documentary"

        in_s = round(cursor, 2)
        out_s = round(cursor + dur, 2)
        cursor = out_s

        s["shot_number"] = i
        s["in_s"] = in_s
        s["out_s"] = out_s
        s["duration_s"] = round(out_s - in_s, 2)
        s["narration"] = narration
        s.setdefault("metadata", {})["safe_zone"] = sz
        s["metadata"]["aspect_ratio"] = profile["aspect_ratio"]
        s["metadata"]["resolution"] = profile["resolution"]
        new_shots.append(s)

    # Enforce hard runtime ceiling (e.g. <= 30.0s for cinematic_teaser, <= 48.0s for viral_short)
    if cursor > max_total and new_shots:
        ratio = max_total / cursor
        cursor = 0.0
        for s in new_shots:
            scaled = max(1.4, round(s["duration_s"] * ratio, 2))
            if pid == "viral_short_9x16" and s["shot_number"] == 1:
                scaled = min(2.2, scaled)
            s["in_s"] = round(cursor, 2)
            s["out_s"] = round(cursor + scaled, 2)
            s["duration_s"] = round(s["out_s"] - s["in_s"], 2)
            cursor = s["out_s"]
        # Final micro-trim on last shot if rounding nudged over max_total
        if cursor > max_total:
            overshoot = round(cursor - max_total, 2)
            last = new_shots[-1]
            last["duration_s"] = round(max(1.2, last["duration_s"] - overshoot), 2)
            last["out_s"] = round(last["in_s"] + last["duration_s"], 2)
            cursor = last["out_s"]

    # Build profile-tailored audio map
    ap = profile["audio_profile"]
    audio_map = [
        {
            "cue_type": "music",
            "timestamp_s": 0.0,
            "duration_s": round(cursor, 2),
            "description": ap["music_mood"],
            "level_db": ap["music_level_db"],
        }
    ]
    if pid == "cinematic_teaser":
        mid_t = round(cursor * 0.55, 2)
        drop_t = round(cursor * 0.78, 2)
        audio_map.extend(
            [
                {"cue_type": "sfx", "timestamp_s": 0.0, "duration_s": 1.6, "description": "Sub-bass trailer braam impact", "level_db": -10.0},
                {"cue_type": "music", "timestamp_s": mid_t, "duration_s": round(max(1.0, drop_t - mid_t), 2), "description": "Dramatic tension swell (strings + brass riser)", "level_db": -12.0},
                {"cue_type": "pause", "timestamp_s": drop_t, "duration_s": 0.65, "description": "Hard silence drop before climax line", "level_db": -60.0},
            ]
        )
    elif pid == "viral_short_9x16":
        audio_map.append(
            {"cue_type": "sfx", "timestamp_s": 0.0, "duration_s": 0.6, "description": "High-retention hook whoosh + pop", "level_db": -12.0}
        )

    pkg["shots"] = new_shots
    pkg["audio_map"] = audio_map
    pkg["total_duration_s"] = round(cursor, 2)
    pkg["variation_profile"] = {
        "id": pid,
        "name": profile["name"],
        "platform": profile["platform"],
        "aspect_ratio": profile["aspect_ratio"],
        "resolution": profile["resolution"],
        "target_wpm": profile["target_wpm"],
        "tone": profile["tone"],
        "hook_duration_s": new_shots[0]["duration_s"] if new_shots else 0.0,
        "total_duration_s": round(cursor, 2),
        "shot_count": len(new_shots),
        "safe_zone": sz,
        "lower_third_style": profile["lower_third_style"],
        "provenance_verified": bool(prov.get("all_claims_verified", True)),
        "verified_claims": int(prov.get("verified_claim_count", len(pkg.get("claims", [])))),
    }
    return pkg, carousel_slides, thread_md


def _render_comparison_html(
    source_pkg: Dict[str, Any],
    variations: List[Dict[str, Any]],
    carousel_slides: Optional[List[Dict[str, Any]]],
    thread_md: Optional[str],
) -> str:
    title = html.escape(str(source_pkg.get("title", "Story Variations")))
    logline = html.escape(str(source_pkg.get("logline", "")))
    prov = source_pkg.get("provenance", {})
    attribution = html.escape(str(prov.get("attribution", "Verified Source")))
    source_url = html.escape(str(prov.get("source_url", "")))
    sha = html.escape(str(prov.get("source_sha256", ""))[:20])
    v_count = int(prov.get("verified_claim_count", len(source_pkg.get("claims", []))))
    t_count = int(prov.get("total_claim_count", len(source_pkg.get("claims", []))))

    payload = {
        "variations": [
            {
                "profile": v["variation_profile"],
                "shots": v["shots"],
                "audio_map": v["audio_map"],
            }
            for v in variations
        ],
        "carousel_slides": carousel_slides or [],
        "thread_md": thread_md or "",
    }
    embedded_json = json.dumps(payload).replace("</", "<\\/")

    table_rows = []
    for v in variations:
        vp = v["variation_profile"]
        sz = vp["safe_zone"]
        table_rows.append(
            f"<tr>"
            f"<td><code>{html.escape(vp['id'])}</code></td>"
            f"<td>{html.escape(vp['platform'])}</td>"
            f"<td><strong>{html.escape(vp['aspect_ratio'])}</strong> <small>({vp['resolution'][0]}×{vp['resolution'][1]})</small></td>"
            f"<td>{vp['target_wpm']} WPM</td>"
            f"<td>{vp['hook_duration_s']:.2f}s</td>"
            f"<td>{vp['total_duration_s']:.1f}s</td>"
            f"<td>{vp['shot_count']}</td>"
            f"<td>T:{sz['top_pct']:.0f}% B:{sz['bottom_pct']:.0f}% L:{sz['left_pct']:.0f}% R:{sz['right_pct']:.0f}%</td>"
            f"</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — 6-Profile Multi-Platform Story Variations</title>
<style>
  :root {{
    --bg: #080b12; --panel: #101726; --panel2: #161f33; --border: #25324d;
    --text: #e6eefc; --muted: #8ea0c0; --cyan: #22d3ee; --emerald: #10b981;
    --amber: #f59e0b; --violet: #a855f7;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: radial-gradient(circle at 20% 0%, #17223b 0%, var(--bg) 55%); color: var(--text); font-family: var(--sans); line-height: 1.5; }}
  a {{ color: var(--cyan); text-decoration: none; }}
  .topbar {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; padding:14px 24px; border-bottom:1px solid var(--border); background:rgba(10,14,24,0.92); position:sticky; top:0; z-index:20; }}
  .topbar h1 {{ font-size:1.05rem; letter-spacing:0.03em; }}
  .topbar small {{ color:var(--muted); font-family:var(--mono); font-size:0.75rem; }}
  .nav {{ display:flex; gap:10px; flex-wrap:wrap; font-size:0.82rem; }}
  .nav a {{ padding:5px 10px; border-radius:6px; border:1px solid var(--border); background:var(--panel); color:var(--text); }}
  .nav a.active {{ border-color:var(--cyan); color:var(--cyan); }}
  .wrap {{ max-width:1380px; margin:0 auto; padding:22px 22px 60px; display:grid; gap:18px; }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:14px; padding:18px 20px; }}
  .hdr {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:12px; }}
  .title {{ font-family:var(--mono); font-size:0.82rem; color:var(--cyan); text-transform:uppercase; letter-spacing:0.08em; font-weight:700; }}
  .pill {{ font-family:var(--mono); font-size:0.72rem; padding:3px 9px; border-radius:999px; background:var(--panel2); border:1px solid var(--border); color:var(--emerald); }}
  table {{ width:100%; border-collapse:collapse; font-size:0.83rem; }}
  th, td {{ text-align:left; padding:9px 10px; border-bottom:1px solid var(--border); }}
  th {{ color:var(--muted); font-family:var(--mono); font-size:0.72rem; text-transform:uppercase; }}
  code {{ font-family:var(--mono); color:var(--cyan); font-size:0.8rem; }}
  .tabs {{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px; }}
  .tab {{ cursor:pointer; padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:var(--panel2); color:var(--text); font-size:0.82rem; font-weight:600; }}
  .tab.active {{ border-color:var(--cyan); background:rgba(34,211,238,0.16); color:#fff; }}
  .split {{ display:grid; grid-template-columns: 360px 1fr; gap:18px; align-items:start; }}
  @media (max-width: 960px) {{ .split {{ grid-template-columns: 1fr; }} }}
  .frame-stage {{ background:#050810; border:1px solid var(--border); border-radius:12px; padding:16px; display:flex; flex-direction:column; align-items:center; gap:10px; }}
  .aspect-box {{ position:relative; background:linear-gradient(135deg, #16233d, #0c1322); border:2px solid var(--cyan); border-radius:6px; overflow:hidden; max-width:100%; }}
  .safe-rect {{ position:absolute; border:1.5px dashed var(--amber); background:rgba(245,158,11,0.08); display:flex; flex-direction:column; justify-content:space-between; padding:8px; }}
  .safe-lbl {{ font-family:var(--mono); font-size:0.62rem; color:var(--amber); text-transform:uppercase; }}
  .safe-lt {{ background:rgba(8,11,18,0.86); border-left:3px solid var(--cyan); padding:5px 7px; font-size:0.68rem; color:#fff; }}
  .shot-list {{ display:grid; gap:9px; }}
  .shot-item {{ background:var(--panel2); border:1px solid var(--border); border-radius:10px; padding:11px 13px; cursor:pointer; }}
  .shot-item.selected {{ border-color:var(--cyan); }}
  .shot-top {{ display:flex; justify-content:space-between; gap:8px; font-family:var(--mono); font-size:0.75rem; color:var(--cyan); margin-bottom:4px; }}
  .shot-nar {{ font-size:0.88rem; color:var(--text); margin-bottom:4px; }}
  .shot-meta {{ font-size:0.74rem; color:var(--muted); }}
  .slide-grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap:12px; }}
  .slide-card {{ background:linear-gradient(160deg, #131d33, #0b1120); border:1px solid var(--border); border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:7px; }}
  .slide-num {{ font-family:var(--mono); font-size:0.72rem; color:var(--amber); }}
  .slide-metric {{ font-family:var(--mono); font-size:0.82rem; color:var(--cyan); font-weight:700; }}
  pre {{ background:#060911; border:1px solid var(--border); border-radius:10px; padding:14px; font-family:var(--mono); font-size:0.76rem; color:#cbd5e1; max-height:300px; overflow:auto; white-space:pre-wrap; }}
</style>
</head>
<body>
<header class="topbar">
  <div>
    <h1>{title} — 6-Profile Story Variations</h1>
    <small>Pillar 2 · Multi-Platform Aspect, Pacing &amp; Safe-Zone Transformer · {v_count}/{t_count} Verified Claims</small>
  </div>
  <nav class="nav">
    <a href="../../index.html">Factory Hub</a>
    <a href="../../Look-Variations-Playground.html">Look Playground</a>
    <a href="../../World-Physics-Studio.html">World Physics</a>
    <a href="../../Audio-Variation-Deck.html">Audio Deck</a>
    <a href="variations_comparison.html" class="active">Story 6x</a>
  </nav>
</header>

<main class="wrap">
  <section class="card">
    <div class="hdr">
      <span class="title">Provenance &amp; Matrix Overview</span>
      <span class="pill">ALL {v_count}/{t_count} CLAIMS VERIFIED · SHA {sha}</span>
    </div>
    <p style="font-size:0.9rem; color:var(--muted); margin-bottom:12px;">
      <strong>Logline:</strong> {logline} &nbsp;|&nbsp; <strong>Source:</strong> {attribution}
      {f' &nbsp;|&nbsp; <a href="{source_url}" target="_blank" rel="noopener">Original Reference</a>' if source_url else ''}
    </p>
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr><th>Profile</th><th>Platform</th><th>Aspect / Res</th><th>Pacing</th><th>Hook</th><th>Total</th><th>Shots</th><th>Safe Zone</th></tr>
        </thead>
        <tbody>{''.join(table_rows)}</tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <div class="hdr">
      <span class="title">Interactive Platform Inspector &amp; Safe-Zone Preview</span>
      <span class="pill" id="activeSpec">SELECT A PROFILE</span>
    </div>
    <div class="tabs" id="profileTabs"></div>
    <div class="split">
      <div class="frame-stage">
        <div id="aspectBox" class="aspect-box"></div>
        <div id="safeNotes" style="font-size:0.76rem; color:var(--muted); text-align:center;"></div>
      </div>
      <div class="shot-list" id="shotList"></div>
    </div>
  </section>

  <section class="card">
    <div class="hdr">
      <span class="title">10-Slide Social Carousel &amp; Multi-Platform Thread</span>
      <span class="pill">4:5 · 1080×1350 · FULL ALT-TEXT</span>
    </div>
    <div class="slide-grid" id="slideGrid"></div>
    <h3 style="font-family:var(--mono); font-size:0.78rem; color:var(--cyan); margin:16px 0 8px;">X / BLUESKY / LINKEDIN THREAD EXPORT (thread.md)</h3>
    <pre id="threadPre"></pre>
  </section>
</main>

<script>
const DATA = {embedded_json};
let activeIdx = 0;
let activeShotIdx = 0;

function renderTabs() {{
  const el = document.getElementById("profileTabs");
  el.innerHTML = "";
  DATA.variations.forEach((v, idx) => {{
    const b = document.createElement("button");
    b.className = "tab" + (idx === activeIdx ? " active" : "");
    b.textContent = `${{v.profile.name}} (${{v.profile.aspect_ratio}})`;
    b.onclick = () => {{ activeIdx = idx; activeShotIdx = 0; renderInspector(); }};
    el.appendChild(b);
  }});
}}

function renderInspector() {{
  renderTabs();
  const v = DATA.variations[activeIdx];
  const p = v.profile;
  const sz = p.safe_zone;
  const shot = v.shots[activeShotIdx] || v.shots[0];
  document.getElementById("activeSpec").textContent = `${{p.aspect_ratio}} · ${{p.target_wpm}} WPM · ${{p.total_duration_s}}s`;

  const box = document.getElementById("aspectBox");
  const [rw, rh] = p.resolution;
  let w = 310, h = Math.round(310 * (rh / rw));
  if (h > 360) {{ h = 360; w = Math.round(360 * (rw / rh)); }}
  box.style.width = w + "px";
  box.style.height = h + "px";
  const ltText = shot.lower_third
    ? `${{shot.lower_third.line1}} — ${{shot.lower_third.date_label || shot.lower_third.line2}}`
    : shot.label;
  box.innerHTML = `
    <div class="safe-rect" style="top:${{sz.top_pct}}%; bottom:${{sz.bottom_pct}}%; left:${{sz.left_pct}}%; right:${{sz.right_pct}}%;">
      <div class="safe-lbl">SAFE ZONE (${{p.aspect_ratio}})</div>
      <div style="font-size:0.72rem; color:#e2e8f0; text-align:center; padding:4px;">${{shot.narration.slice(0, 110)}}${{shot.narration.length > 110 ? '…' : ''}}</div>
      <div class="safe-lt">${{ltText}}</div>
    </div>
  `;
  document.getElementById("safeNotes").textContent = sz.notes;

  const list = document.getElementById("shotList");
  list.innerHTML = "";
  v.shots.forEach((s, i) => {{
    const div = document.createElement("div");
    div.className = "shot-item" + (i === activeShotIdx ? " selected" : "");
    div.innerHTML = `
      <div class="shot-top">
        <span>SHOT ${{String(s.shot_number).padStart(2, '0')}} · ${{s.label}}</span>
        <span>${{s.in_s.toFixed(2)}}s → ${{s.out_s.toFixed(2)}}s (${{s.duration_s.toFixed(2)}}s)</span>
      </div>
      <div class="shot-nar">${{s.narration}}</div>
      <div class="shot-meta">Camera: ${{s.camera_move}} · Audio: ${{(s.sound_cues || []).join('; ')}}</div>
    `;
    div.onclick = () => {{ activeShotIdx = i; renderInspector(); }};
    list.appendChild(div);
  }});
}}

function renderCarousel() {{
  const grid = document.getElementById("slideGrid");
  grid.innerHTML = "";
  DATA.carousel_slides.forEach((s) => {{
    const card = document.createElement("div");
    card.className = "slide-card";
    card.innerHTML = `
      <div class="slide-num">SLIDE ${{String(s.slide_number).padStart(2, '0')}} / 10 · ${{s.role.toUpperCase()}}</div>
      <div class="slide-metric">${{s.metric_callout || ''}}</div>
      <strong style="font-size:0.88rem;">${{s.headline}}</strong>
      <p style="font-size:0.8rem; color:var(--muted);">${{s.body}}</p>
      <div style="font-size:0.7rem; color:#64748b; margin-top:auto;">ALT: ${{s.alt_text.slice(0, 95)}}…</div>
    `;
    grid.appendChild(card);
  }});
  document.getElementById("threadPre").textContent = DATA.thread_md;
}}

renderInspector();
renderCarousel();
</script>
</body>
</html>
"""


def generate_story_variations(
    input_path: Path | str,
    out_dir: Path | str,
    profiles_path: Optional[Path | str] = None,
) -> Dict[str, Any]:
    """Run all 6 platform variation profiles on a StoryPackage JSON and write outputs."""
    src_path = Path(input_path)
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    source_pkg = json.loads(src_path.read_text(encoding="utf-8"))
    # Sanitize source provenance once so comparison HTML & manifest are 100% portable
    if "provenance" in source_pkg and "source_path" in source_pkg["provenance"]:
        source_pkg["provenance"]["source_path"] = sanitize_path_str(str(source_pkg["provenance"]["source_path"]))

    profiles = load_profiles(profiles_path)
    variations: List[Dict[str, Any]] = []
    manifest_entries: List[Dict[str, Any]] = []
    carousel_slides_out: Optional[List[Dict[str, Any]]] = None
    thread_md_out: Optional[str] = None

    for prof in profiles:
        var_pkg, slides, thread_md = transform_story_for_profile(source_pkg, prof)
        variations.append(var_pkg)
        pid = prof["id"]
        p_dir = out_root / pid
        p_dir.mkdir(parents=True, exist_ok=True)

        (p_dir / "story_variation.json").write_text(json.dumps(var_pkg, indent=2) + "\n", encoding="utf-8")
        (p_dir / "narration.md").write_text(build_narration_md(var_pkg), encoding="utf-8")
        srt_text, vtt_text = build_captions(var_pkg["shots"], max_chars=int(prof.get("caption_max_chars", 56)))
        (p_dir / "captions.en.srt").write_text(srt_text, encoding="utf-8")
        (p_dir / "captions.en.vtt").write_text(vtt_text, encoding="utf-8")

        extra_files: List[str] = []
        if slides is not None and thread_md is not None:
            carousel_slides_out = slides
            thread_md_out = thread_md
            (p_dir / "carousel_slides.json").write_text(json.dumps(slides, indent=2) + "\n", encoding="utf-8")
            (p_dir / "thread.md").write_text(thread_md, encoding="utf-8")
            extra_files.extend(["carousel_slides.json", "thread.md"])

        vp = var_pkg["variation_profile"]
        manifest_entries.append(
            {
                **vp,
                "dir": pid,
                "files": ["story_variation.json", "narration.md", "captions.en.srt", "captions.en.vtt", *extra_files],
            }
        )

    comparison_html = _render_comparison_html(source_pkg, variations, carousel_slides_out, thread_md_out)
    (out_root / "variations_comparison.html").write_text(comparison_html, encoding="utf-8")

    manifest = {
        "schema_version": "1.0.0",
        "source_story_id": source_pkg.get("story_id", ""),
        "source_title": source_pkg.get("title", ""),
        "source_attribution": source_pkg.get("provenance", {}).get("attribution", ""),
        "source_sha256": source_pkg.get("provenance", {}).get("source_sha256", ""),
        "profile_count": len(manifest_entries),
        "comparison_html": "variations_comparison.html",
        "profiles": manifest_entries,
    }
    (out_root / "variations_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="6-Profile Multi-Platform Story Variation Transformer")
    parser.add_argument("--input", required=True, help="Path to source StoryPackage JSON (story.json / story_package.json)")
    parser.add_argument("--out", required=True, help="Output directory for 6 variations + variations_comparison.html")
    parser.add_argument("--profiles", default=str(DEFAULT_PROFILES_PATH), help="Path to story_6_profiles.json")
    args = parser.parse_args(argv)

    manifest = generate_story_variations(args.input, args.out, profiles_path=args.profiles)
    print(
        f"Generated {manifest['profile_count']} platform story variations for '{manifest['source_title']}' -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
