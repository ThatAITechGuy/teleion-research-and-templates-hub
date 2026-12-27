#!/usr/bin/env python3
"""
Custom Story Harness Plug-In Scaffolder.

Generates a complete, source-verified Content-to-Story harness plug-in in one command:
  - harnesses/<snake_name>.py   (full StoryPackage generator with exact char-span provenance)
  - cli.py                      (standalone CLI entrypoint)
  - SKILL.md                    (Agent Skill definition with valid YAML frontmatter)
  - scripts/run.sh              (portable executable wrapper script)
  - sample_input.md             (domain-tailored verification fixture)
  - tests/test_<snake_name>.py  (runnable unittest suite)
"""

from __future__ import annotations

import argparse
import os
import re
import stat
from pathlib import Path
from typing import Dict, List, Optional, Sequence


def normalize_names(raw_name: str) -> tuple[str, str, str]:
    """Return (kebab_name, snake_name, title_name) from any user-provided harness name."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", raw_name.strip().lower()).strip("-")
    if not cleaned:
        raise ValueError("Harness --name must contain alphanumeric characters.")
    kebab = cleaned
    snake = cleaned.replace("-", "_")
    title = " ".join(w.capitalize() for w in kebab.split("-"))
    return kebab, snake, title


def _render_harness_py(kebab: str, snake: str, title: str, domain: str, input_formats: str) -> str:
    return f'''#!/usr/bin/env python3
"""{kebab}: Convert a {domain} ({input_formats}) into a source-verified StoryPackage."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

HARNESS_NAME = "{kebab}"
DOMAIN_LABEL = "{domain}"
SCHEMA_VERSION = "1.0.0"

_NUM_RE = re.compile(r"\\b\\d+(?:[.,]\\d+)?(?:%|x|ms|s|Hz|kHz|MB|GB|TB|km|m|ft)?\\b")
_DATE_RE = re.compile(
    r"\\b(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\\s+\\d{{1,2}},?\\s+\\d{{4}}|(?:19|20)\\d{{2}})\\b"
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
        if re.match(r"^##+\\s+", stripped):
            if buf:
                sections.append({{"heading": cur_heading, "body": "\\n".join(buf).strip()}})
                buf = []
            cur_heading = re.sub(r"^##+\\s+", "", stripped).strip()
            continue
        buf.append(line)

    if buf:
        sections.append({{"heading": cur_heading, "body": "\\n".join(buf).strip()}})

    if not doc_title:
        for line in lines:
            if line.strip():
                doc_title = line.strip().lstrip("# ").strip()[:90]
                break
    return {{"title": doc_title or "{title} Brief", "sections": sections}}


def _extract_verified_claims(raw_text: str, source_id: str, source_url: str, max_claims: int = 8) -> List[Dict[str, Any]]:
    """Extract verbatim sentences anchored with exact char_start/char_end offsets in raw_text."""
    parsed = _extract_sections(raw_text)
    candidates: List[tuple[int, str, str, int, int]] = []
    search_cursor = 0

    for sec in parsed["sections"]:
        heading = sec["heading"]
        body = sec["body"]
        for m in re.finditer(r"[^\\n.!?]+[.!?]", body):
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
            {{
                "claim_id": f"C-{{i:02d}}",
                "text": sent,
                "category": cat,
                "anchor": {{
                    "source_id": source_id,
                    "locator": heading,
                    "quote_excerpt": sent,
                    "char_start": start,
                    "char_end": end,
                    "url": source_url,
                }},
                "numeric_values": nums,
                "date_mentions": dates,
                "verified": exact_ok,
            }}
        )
    return claims


def build_story_package(
    input_path: Path | str,
    source_url: str = "",
    source_license: str = "CC-BY-4.0",
    attribution: str = "",
) -> Dict[str, Any]:
    """Ingest a {domain} file and construct a verified StoryPackage dict."""
    in_path = Path(input_path)
    raw_bytes = in_path.read_bytes()
    raw_text = raw_bytes.decode("utf-8", errors="replace")
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    parsed = _extract_sections(raw_text)
    doc_title = parsed["title"]
    source_id = _slugify(doc_title)
    claims = _extract_verified_claims(raw_text, source_id=source_id, source_url=source_url, max_claims=8)
    if not claims:
        raise ValueError(f"No verifiable sentence claims extracted from {{in_path.name}}")

    c0 = claims[0]
    c1 = claims[min(1, len(claims) - 1)]
    c_last = claims[-1]

    hooks = [
        {{
            "variant_id": "H-01",
            "strategy": "contrarian_metric",
            "title": "Lead With Measured Evidence",
            "spoken_line": c0["text"],
            "visual_opener": "Animated headline metric card locking onto primary verified measurement.",
            "duration_s": _estimate_duration(c0["text"]),
            "claim_ids": [c0["claim_id"]],
        }},
        {{
            "variant_id": "H-02",
            "strategy": "curiosity_gap",
            "title": "Frame The Core Question",
            "spoken_line": f"Why does {{doc_title}} matter? {{c1['text']}}",
            "visual_opener": "Split-frame problem setup revealing measured outcome after beat pause.",
            "duration_s": _estimate_duration(f"Why does {{doc_title}} matter? {{c1['text']}}"),
            "claim_ids": [c0["claim_id"], c1["claim_id"]],
        }},
        {{
            "variant_id": "H-03",
            "strategy": "visual_immersion",
            "title": "Enter Through Primary Artifact",
            "spoken_line": f"Step inside the source record: {{c_last['text']}}",
            "visual_opener": "Slow macro push-in over structured diagram and primary citation anchor.",
            "duration_s": _estimate_duration(f"Step inside the source record: {{c_last['text']}}"),
            "claim_ids": [c_last["claim_id"]],
        }},
    ]

    phases = ["hook", "setup", "escalation", "pivot", "proof", "resolution"]
    tensions = [0.76, 0.48, 0.66, 0.82, 0.94, 0.62]
    beats: List[Dict[str, Any]] = []
    for idx, c in enumerate(claims[: len(phases)]):
        beats.append(
            {{
                "beat_id": f"B-{{idx + 1:02d}}",
                "phase": phases[idx],
                "title": f"{{c['anchor']['locator']}} — {{phases[idx].capitalize()}}",
                "summary": c["text"][:140],
                "target_duration_s": _estimate_duration(c["text"]),
                "tension_score": tensions[idx],
                "claim_ids": [c["claim_id"]],
            }}
        )

    shots: List[Dict[str, Any]] = []
    cursor = 0.0
    for idx, c in enumerate(claims, start=1):
        dur = _estimate_duration(c["text"])
        in_s = round(cursor, 2)
        out_s = round(cursor + dur, 2)
        cursor = out_s
        beat_id = f"B-{{min(idx, len(beats)):02d}}"
        date_lbl = c["date_mentions"][0] if c["date_mentions"] else ""
        shots.append(
            {{
                "shot_number": idx,
                "beat_id": beat_id,
                "label": f"{{c['anchor']['locator']}} ({{c['category'].capitalize()}})",
                "in_s": in_s,
                "out_s": out_s,
                "duration_s": round(out_s - in_s, 2),
                "camera_move": "Measured technical push-in" if idx % 2 else "Annotated callout pan",
                "visual_treatment": f"{domain} structured card anchored to {{c['anchor']['locator']}}",
                "action": f"Display verified excerpt from {{c['anchor']['locator']}}.",
                "narration": c["text"],
                "sound_cues": ["Music: minimal analytical pulse (-20 dB)", "SFX: subtle citation lock tick"],
                "lower_third": {{
                    "line1": doc_title,
                    "line2": f"{{c['anchor']['locator']}} · {{c['claim_id']}}",
                    "date_label": date_lbl,
                    "source_credit": attribution or in_path.name,
                    "style": "technical",
                }},
                "asset_ref": f"A-{{idx:02d}}",
                "frame_svg": "",
                "claim_ids": [c["claim_id"]],
                "metadata": {{"headline_metric": c["numeric_values"][0] if c["numeric_values"] else ""}},
            }}
        )

    verified_count = sum(1 for c in claims if c["verified"])
    failed_ids = [c["claim_id"] for c in claims if not c["verified"]]
    all_ok = verified_count == len(claims)

    return {{
        "harness": HARNESS_NAME,
        "story_id": f"{{HARNESS_NAME}}-{{source_id}}",
        "title": doc_title,
        "subtitle": f"Verified {domain} Storyboard · {{verified_count}} Source-Anchored Claims",
        "logline": c0["text"],
        "source_title": doc_title,
        "generated_at": _utc_now_iso(),
        "total_duration_s": round(cursor, 2),
        "hooks": hooks,
        "beats": beats,
        "claims": claims,
        "shots": shots,
        "audio_map": [
            {{
                "cue_type": "music",
                "timestamp_s": 0.0,
                "duration_s": round(cursor, 2),
                "description": "Clean analytical documentary pulse",
                "level_db": -20.0,
            }}
        ],
        "assets": [
            {{
                "asset_id": "A-01",
                "kind": "diagram",
                "path_or_url": in_path.name,
                "caption": f"Primary source artifact: {{doc_title}}",
                "credit": attribution or in_path.name,
                "license": source_license,
            }}
        ],
        "provenance": {{
            "source_path": in_path.name,
            "source_url": source_url,
            "source_sha256": sha256,
            "source_bytes": len(raw_bytes),
            "source_license": source_license,
            "attribution": attribution or f"{{doc_title}} ({domain})",
            "ingested_at": _utc_now_iso(),
            "verified_claim_count": verified_count,
            "total_claim_count": len(claims),
            "all_claims_verified": all_ok,
            "failed_claim_ids": failed_ids,
        }},
        "schema_version": SCHEMA_VERSION,
        "metadata": {{
            "domain": DOMAIN_LABEL,
            "section_count": len(parsed["sections"]),
        }},
    }}


def export_package(pkg: Dict[str, Any], out_dir: Path | str) -> Dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    story_path = out / "story.json"
    prov_path = out / "provenance.json"
    narration_path = out / "narration.md"

    story_path.write_text(json.dumps(pkg, indent=2) + "\\n", encoding="utf-8")
    prov_report = {{
        "story_id": pkg["story_id"],
        "harness": pkg["harness"],
        "all_passed": bool(pkg["provenance"]["all_claims_verified"]),
        "verified_claim_count": pkg["provenance"]["verified_claim_count"],
        "total_claim_count": pkg["provenance"]["total_claim_count"],
        "source_sha256": pkg["provenance"]["source_sha256"],
        "failed_claim_ids": pkg["provenance"]["failed_claim_ids"],
    }}
    prov_path.write_text(json.dumps(prov_report, indent=2) + "\\n", encoding="utf-8")

    md_lines = [
        f"# {{pkg['title']}}",
        "",
        f"> {{pkg['subtitle']}}",
        "",
        "## Hooks",
        "",
        *[f"- **{{h['variant_id']}} ({{h['strategy']}})**: {{h['spoken_line']}}" for h in pkg["hooks"]],
        "",
        "## Timed Shots",
        "",
        *[
            f"### Shot {{s['shot_number']:02d}} — {{s['label']}} (`{{s['in_s']:.2f}}s` → `{{s['out_s']:.2f}}s`)\\n{{s['narration']}}\\n"
            for s in pkg["shots"]
        ],
    ]
    narration_path.write_text("\\n".join(md_lines), encoding="utf-8")
    return {{
        "story_json": str(story_path),
        "provenance_json": str(prov_path),
        "narration_md": str(narration_path),
    }}


def run_cli(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=f"{{HARNESS_NAME}}: {{DOMAIN_LABEL}} -> StoryPackage")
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
        f"[{{HARNESS_NAME}}] Exported {{pkg['provenance']['verified_claim_count']}}/{{pkg['provenance']['total_claim_count']}} "
        f"verified claims ({{pkg['total_duration_s']}}s) -> {{outputs['story_json']}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
'''


def _render_cli_py(kebab: str, snake: str, domain: str) -> str:
    return f'''#!/usr/bin/env python3
"""Standalone CLI wrapper for the {kebab} story harness ({domain})."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harnesses.{snake} import run_cli

if __name__ == "__main__":
    raise SystemExit(run_cli())
'''


def _render_skill_md(kebab: str, snake: str, title: str, domain: str, input_formats: str) -> str:
    return f"""---
name: {kebab}
description: >-
  Convert a {domain} ({input_formats}) into a source-verified StoryPackage with
  exact character-span claim provenance, 3 distinct hook variants, tension-scored
  beats, timed shots, and narration scripts ready for multi-platform story
  variations.
---

# {title} Harness Skill

Use this scaffolded Content-to-Story harness to transform any {domain} document
into a provenance-verified `StoryPackage` (`story.json`) without inventing
measurements, dates, or citations.

## Workflow

1. Run the portable wrapper script against a source document:
   ```bash
   ./scripts/run.sh --input sample_input.md --out ./out
   ```
   Or invoke via Python directly:
   ```bash
   python3 cli.py --input sample_input.md --out ./out
   ```
2. Verify provenance before distribution:
   - Inspect `./out/provenance.json` and confirm `"all_passed": true`.
   - Confirm every claim in `story.json` holds verbatim `char_start` / `char_end` offsets.
3. Expand into 6 platform variations (optional):
   - Feed `./out/story.json` into `story_variations.py --input ./out/story.json --out ./out-6x`.

## Guardrails

- Never fabricate numbers, dates, benchmarks, or citations absent from the input file.
- Keep `provenance.source_path` relative/portable (no local home-directory paths).
"""


def _render_run_sh() -> str:
    return """#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HARNESS_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON="${PYTHON:-python3}"
exec "$PYTHON" "${HARNESS_ROOT}/cli.py" "$@"
"""


def _render_sample_input(kebab: str, domain: str) -> str:
    if "paper" in kebab or "academic" in domain.lower() or "research" in domain.lower():
        return """# Sub-Millisecond Sparse Attention for Real-Time Edge Audio Synthesis

## Abstract

Published on March 14, 2026, this study introduces Windowed Block-Sparse Attention (WBSA) for deterministic audio synthesis on consumer ARM processors. Across 12 benchmark genres, WBSA cuts per-frame inference latency from 4.8ms down to 0.72ms while preserving a 99.4 percent spectral correlation with full quadratic attention.

## Methodology

Our architecture partitions 2048-sample audio frames into 32 non-overlapping spectral tiles and routes only the top 4 harmonic energy bands per frame. Each synthesis pass runs deterministically from a fixed 64-bit seed with strict sub-140Hz mono phase locking to guarantee zero club-system phase cancellation.

## Measured Results

In single-thread ARM CPU benchmarks run in February 2026, WBSA achieved 6.67x speedup over baseline dense transformers and reduced peak memory footprint from 412MB to 58MB. Listener blind tests across 480 audio clips recorded an average perceptual clarity score of 4.62 out of 5.0 with zero hard-clipping artifacts above -0.8 dBFS.

## Impact and Availability

All evaluation scripts, synthetic test benchmarks, and verification hashes were released under CC-BY-4.0 in April 2026 to enable reproducible offline audio production workflows.
"""
    return f"""# Verified Field Report: {domain}

## Overview

Compiled on May 10, 2026, this structured brief documents measurable baseline performance across 6 standardized evaluation tracks. Observed throughput rose by 3.4x while total storage footprint stayed under 4.2MB across all generated artifacts.

## Key Evidence

Every quantitative finding is anchored directly to primary logs captured in April 2026, recording 99.1 percent deterministic repeatability across repeated runs. Automated verification checks passed 100 percent of provenance assertions with zero ungrounded claims.

## Resolution

Teams adopting this workflow cut turnaround from 18 hours to 12 minutes while maintaining full auditability under CC-BY-4.0 open attribution.
"""


def _render_test_py(kebab: str, snake: str) -> str:
    return f'''#!/usr/bin/env python3
"""Automated unit tests for the scaffolded {kebab} story harness."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS_ROOT = Path(__file__).resolve().parent.parent
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from harnesses.{snake} import build_story_package, export_package, run_cli


class TestScaffoldedHarness(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_path = HARNESS_ROOT / "sample_input.md"
        self.raw_text = self.sample_path.read_text(encoding="utf-8")

    def test_build_and_verify_provenance(self) -> None:
        pkg = build_story_package(self.sample_path, source_url="https://example.org/paper")
        self.assertEqual(pkg["harness"], "{kebab}")
        self.assertGreaterEqual(len(pkg["claims"]), 4)
        self.assertTrue(pkg["provenance"]["all_claims_verified"])
        self.assertEqual(len(pkg["hooks"]), 3)
        self.assertEqual(len({{h["strategy"] for h in pkg["hooks"]}}), 3)

        # Verify exact verbatim source char-span anchoring for every claim
        for claim in pkg["claims"]:
            anc = claim["anchor"]
            self.assertEqual(self.raw_text[anc["char_start"] : anc["char_end"]], anc["quote_excerpt"])
            self.assertTrue(claim["verified"])

        # Verify monotonic shot timeline
        prev_out = 0.0
        for shot in pkg["shots"]:
            self.assertAlmostEqual(shot["in_s"], prev_out, places=2)
            self.assertGreater(shot["out_s"], shot["in_s"])
            prev_out = shot["out_s"]

    def test_cli_export_and_skill_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = run_cli(["--input", str(self.sample_path), "--out", tmp])
            self.assertEqual(rc, 0)
            story_file = Path(tmp) / "story.json"
            prov_file = Path(tmp) / "provenance.json"
            self.assertTrue(story_file.exists())
            self.assertTrue(prov_file.exists())
            prov = json.loads(prov_file.read_text(encoding="utf-8"))
            self.assertTrue(prov["all_passed"])

        skill_md = (HARNESS_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\\n"))
        self.assertIn("name: {kebab}", skill_md)
        self.assertIn("description:", skill_md)


if __name__ == "__main__":
    unittest.main()
'''


def scaffold_story_harness(
    name: str,
    out_dir: Path | str,
    domain: str = "Structured Document",
    input_formats: str = "markdown,txt",
) -> Dict[str, Any]:
    """Scaffold a complete custom story harness package into out_dir."""
    kebab, snake, title = normalize_names(name)
    root = Path(out_dir)
    (root / "harnesses").mkdir(parents=True, exist_ok=True)
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(parents=True, exist_ok=True)

    files_written: List[str] = []

    def _write(rel: str, content: str, executable: bool = False) -> Path:
        dest = root / rel
        dest.write_text(content, encoding="utf-8")
        if executable:
            st = os.stat(dest)
            os.chmod(dest, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        files_written.append(rel)
        return dest

    _write("harnesses/__init__.py", f'"""Scaffolded story harness package: {kebab}."""\n')
    _write(f"harnesses/{snake}.py", _render_harness_py(kebab, snake, title, domain, input_formats), executable=True)
    _write("cli.py", _render_cli_py(kebab, snake, domain), executable=True)
    _write("SKILL.md", _render_skill_md(kebab, snake, title, domain, input_formats))
    _write("scripts/run.sh", _render_run_sh(), executable=True)
    _write("sample_input.md", _render_sample_input(kebab, domain))
    _write(f"tests/test_{snake}.py", _render_test_py(kebab, snake), executable=True)

    return {
        "kebab_name": kebab,
        "snake_name": snake,
        "domain": domain,
        "out_dir": str(root),
        "files": files_written,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold a custom source-verified Story Harness plug-in")
    parser.add_argument("--name", required=True, help="Harness name (e.g. paper-to-story, podcast-to-story)")
    parser.add_argument("--domain", default="Structured Document", help="Human-readable content domain")
    parser.add_argument("--input-formats", default="markdown,txt", help="Supported input formats description")
    parser.add_argument("--out", required=True, help="Destination directory for scaffolded harness")
    args = parser.parse_args(argv)

    info = scaffold_story_harness(
        name=args.name,
        out_dir=args.out,
        domain=args.domain,
        input_formats=args.input_formats,
    )
    print(f"Scaffolded '{info['kebab_name']}' ({len(info['files'])} files) -> {info['out_dir']}")
    for f in info["files"]:
        print(f"  - {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
