#!/usr/bin/env python3
"""
Cinema Quality & Avoidable Antipatterns Gate (Pure Python Stdlib)
=================================================================

Detects and reports concrete creative & technical antipatterns with severity
(BLOCK / WARN) and exact remediation guidance across:
  1. Code & Render Pipelines (--scan-code): robotic TTS calls (`say`, `espeak`,
     `pyttsx3`, `gTTS`, `SAPI`), stretched canvas/CSS text transforms, missing
     FFmpeg `-movflags +faststart` / `yuv420p`, missing ACES tone mapping,
     slow fade-from-black (> 0.4s), harsh unsharp/vignette, linear UI easing,
     and throat-clearing script intros.
  2. StoryPackages & Captions (--scan-story): throat-clearing intro lines, slow
     hook opening (Beat 1 > 3.5s), static shot holds (> 6.5s), caption/narration
     WPM > 165, >2-line SRT/VTT captions, missing silent-autoplay text, duplicate
     or missing hook variants, TTS-only audio coupling, unbacked claims, flat or
     decaying tension curves, repeated beat narration, and local home-path leaks.
  3. Media Telemetry (--scan-video): pure-stdlib MP4 moov-before-mdat faststart
     check + `ffprobe` resolution/fps/yuv420p/aspect/audio codec inspection +
     `ffmpeg` first-0.5s luma (zero black opening) & opening audio checks.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable, Sequence

CODE_EXTENSIONS = frozenset({
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".html", ".htm",
    ".css", ".glsl", ".frag", ".vert", ".sh",
})

SKIP_DIRS = frozenset({
    ".git", "node_modules", "vendor", "__pycache__", ".venv", "venv",
    ".pytest_cache", ".mypy_cache", "dist", "build", ".next", "qa",
})

# Banned robotic TTS patterns in code / shell / browser render pipelines
ROBOTIC_TTS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "macOS `say` CLI invocation",
        re.compile(
            r"""(?:\[\s*['"](?:/usr/bin/)?say['"]\s*,|"""
            r"""os\.system\(\s*f?['"][^'"]*\bsay\s+-[vro]|"""
            r"""subprocess\.\w+\(\s*f?['"][^'"]*\bsay\s+-[vro]|"""
            r"""^\s*(?:/usr/bin/)?say\s+-(?:v|r|o)\b)"""
        ),
    ),
    (
        "`espeak` / `espeak-ng` robotic TTS invocation",
        re.compile(r"""(?i)(?:\bespeak(?:-ng)?\b)"""),
    ),
    (
        "`pyttsx3` robotic TTS library",
        re.compile(r"""\bpyttsx3\b"""),
    ),
    (
        "`gTTS` synthetic TTS library",
        re.compile(r"""(?:\bfrom\s+gtts\b|\bimport\s+gtts\b|\bgTTS\s*\()"""),
    ),
    (
        "Windows SAPI / System.Speech robotic TTS",
        re.compile(r"""(?:\bSAPI\.SpVoice\b|\bSystem\.Speech\.Synthesis\b)"""),
    ),
    (
        "`flite` / `festival` legacy robotic TTS",
        re.compile(r"""(?:\[\s*['"](?:flite|festival)['"]\s*,|\b(?:flite|festival)\s+-)"""),
    ),
    (
        "Browser `speechSynthesis.speak()` robotic TTS",
        re.compile(r"""\bspeechSynthesis\.speak\s*\("""),
    ),
)

# Stretched / non-uniform text or canvas scale patterns
STRETCHED_SCALE_RE = re.compile(
    r"""(?:\bscale\s*\(\s*([0-9]*\.?[0-9]+)\s*,\s*([0-9]*\.?[0-9]+)\s*\))"""
)
STRETCHED_AXIS_RE = re.compile(
    r"""\bscale([XY])\s*\(\s*([0-9]*\.?[0-9]+)\s*\)"""
)

# Slow fade-from-black patterns (> 0.45s)
SLOW_FADE_EXPR_RE = re.compile(
    r"""\bfade\b[^\n]{0,40}\bt\s*/\s*([0-9]*\.?[0-9]+)"""
)
FFMPEG_FADE_IN_RE = re.compile(
    r"""fade=[^'"\s]*t=in[^'"\s]*d=([0-9]*\.?[0-9]+)"""
)

# Harsh unsharp / vignette patterns
FFMPEG_UNSHARP_RE = re.compile(
    r"""unsharp=\d+:\d+:([0-9]*\.?[0-9]+)"""
)
FFMPEG_VIGNETTE_RE = re.compile(
    r"""vignette=(?:angle=)?(?:PI/)?([0-9]*\.?[0-9]+)"""
)

# Linear UI easing in CSS/HTML
CSS_LINEAR_TRANSITION_RE = re.compile(
    r"""(?:transition|animation)\s*:[^;\n]*\blinear\b""",
    re.IGNORECASE,
)

# AP-C07: NO_LOWPOLY_OR_OLD_FRACTAL detectors
FLAT_SHADING_RE = re.compile(r"""\bflatShading\s*[:=]\s*true\b""")
WIREFRAME_TRUE_RE = re.compile(r"""\bwireframe\s*[:=]\s*true\b""")
LOW_SEG_SPHERE_RE = re.compile(
    r"""\bSphereGeometry\s*\(\s*[^,]+,\s*(\d+)\s*(?:,\s*(\d+))?"""
)
LOW_SEG_CONE_RE = re.compile(
    r"""\bConeGeometry\s*\(\s*[^,]+,\s*[^,]+,\s*(\d+)\b"""
)
LOW_SEG_CYLINDER_RE = re.compile(
    r"""\bCylinderGeometry\s*\(\s*[^,]+,\s*[^,]+,\s*[^,]+,\s*(\d+)\b"""
)
LOW_SEG_POLYHEDRON_RE = re.compile(
    r"""\b(?:IcosahedronGeometry|OctahedronGeometry|TetrahedronGeometry|DodecahedronGeometry)\s*\(\s*[^,)]*(?:,\s*([0-2]))?\s*\)"""
)
OLD_FRACTAL_PLASMA_RE = re.compile(
    r"""(?i)(?:mandelbrot|julia_?set|perlin[_-]?rainbow|plasma[_-]?fractal|retro[_-]?wireframe|neon[_-]?grid)"""
)
RAINBOW_PLASMA_SHADER_RE = re.compile(
    r"""(?i)sin\s*\([^)]*\)[^\n]{0,40}\+\s*sin\s*\([^)]*\)[^\n]{0,40}\+\s*sin\s*\([^)]*\)"""
)

# Banned throat-clearing intro phrases
THROAT_CLEARING_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("In this video", re.compile(r"""(?i)\bin\s+this\s+video\b""")),
    ("Welcome to", re.compile(r"""(?i)\bwelcome\s+to\b""")),
    ("Today we will / are going to", re.compile(r"""(?i)\btoday\s+we(?:'re\s+going\s+to|\s+are\s+going\s+to|\s+will)\b""")),
    ("Hey guys / everyone", re.compile(r"""(?i)\bhey\s+(?:guys|everyone|folks)\b""")),
    ("Before entering on the subject / Before we begin", re.compile(r"""(?i)\bbefore\s+(?:entering\s+on\s+the\s+subject|we\s+(?:begin|get\s+started|dive\s+in))\b""")),
    ("We will now discuss", re.compile(r"""(?i)\bwe\s+will\s+now\s+discuss\b""")),
    ("In this episode / tutorial", re.compile(r"""(?i)\bin\s+this\s+(?:episode|tutorial|presentation)\b""")),
)

LOCAL_HOME_PATH_RE = re.compile(r"""/(?:Users|home)/[A-Za-z0-9._-]+/""")
WPM_TEXT_RE = re.compile(r"""(\d{2,3})\s*WPM\b""", re.IGNORECASE)
NEGATED_TTS_RE = re.compile(r"""(?i)\b(?:zero|no|without|ban(?:ned)?|non)[-_ ]+(?:bad[-_ ]+|robotic[-_ ]+)?(?:tts|text[- ]to[- ]speech)\b""")
TTS_HINT_RE = re.compile(r"""(?i)\b(?:tts|text[- ]to[- ]speech|macos\s+say|espeak|pyttsx3|gtts|robotic\s+voice)\b""")


@dataclasses.dataclass(frozen=True)
class Finding:
    rule_id: str
    code: str
    severity: str  # "BLOCK" or "WARN"
    domain: str    # "audio", "intro", "graphics", "pipeline", "storyboard"
    target: str
    message: str
    fix: str
    line: int | None = None
    evidence: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "rule_id": self.rule_id,
            "code": self.code,
            "severity": self.severity,
            "domain": self.domain,
            "target": self.target,
            "message": self.message,
            "fix": self.fix,
        }
        if self.line is not None:
            out["line"] = self.line
        if self.evidence is not None:
            out["evidence"] = self.evidence
        return out


@dataclasses.dataclass
class GateReport:
    targets_scanned: list[str] = dataclasses.field(default_factory=list)
    findings: list[Finding] = dataclasses.field(default_factory=list)
    media_telemetry: list[dict[str, Any]] = dataclasses.field(default_factory=list)

    @property
    def block_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "BLOCK")

    @property
    def warn_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "WARN")

    @property
    def ok(self) -> bool:
        return self.block_count == 0

    def merge(self, other: "GateReport") -> None:
        self.targets_scanned.extend(other.targets_scanned)
        self.findings.extend(other.findings)
        self.media_telemetry.extend(other.media_telemetry)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": "PASS" if self.ok else "FAIL",
            "ok": self.ok,
            "targets_scanned_count": len(self.targets_scanned),
            "targets_scanned": self.targets_scanned,
            "block_count": self.block_count,
            "warn_count": self.warn_count,
            "total_findings": len(self.findings),
            "findings_by_domain": _count_by(self.findings, "domain"),
            "findings_by_code": _count_by(self.findings, "code"),
            "findings": [f.to_dict() for f in self.findings],
            "media_telemetry": self.media_telemetry,
        }


def _count_by(findings: Sequence[Finding], attr: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for f in findings:
        k = getattr(f, attr)
        counts[k] = counts.get(k, 0) + 1
    return dict(sorted(counts.items()))


def sanitize_display_path(path: Path | str, base_dir: Path | None = None) -> str:
    """Return a clean portable path string with zero machine-local /Users/<name>/ leaks."""
    p = Path(path)
    if base_dir is not None:
        try:
            return str(p.resolve().relative_to(base_dir.resolve())).replace("\\", "/")
        except ValueError:
            pass
    raw = str(p).replace("\\", "/")
    home_str = str(Path.home()).replace("\\", "/")
    if raw.startswith(home_str + "/"):
        return "~/" + raw[len(home_str) + 1 :]
    return LOCAL_HOME_PATH_RE.sub("~/", raw)


def sanitize_snippet(text: str, max_len: int = 120) -> str:
    """Redact local home paths and collapse whitespace in evidence previews."""
    cleaned = LOCAL_HOME_PATH_RE.sub("~/", " ".join(text.strip().split()))
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1] + "…"
    return cleaned


# ---------------------------------------------------------------------------
# 1. Code & Pipeline Scanner
# ---------------------------------------------------------------------------

def _is_comment_only_line(line: str, ext: str) -> bool:
    s = line.strip()
    if not s:
        return True
    if ext == ".py" and s.startswith("#"):
        return True
    if ext in {".js", ".mjs", ".cjs", ".ts", ".tsx", ".glsl", ".frag", ".vert", ".css"}:
        if s.startswith("//") or s.startswith("/*") or s.startswith("*"):
            return True
    if ext in {".html", ".htm"} and s.startswith("<!--"):
        return True
    return False


def scan_code_file(file_path: Path, *, base_dir: Path | None = None) -> GateReport:
    """Audit a single source/shader/pipeline file for creative & engineering antipatterns."""
    report = GateReport()
    disp = sanitize_display_path(file_path, base_dir)
    report.targets_scanned.append(disp)

    try:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        report.findings.append(Finding(
            rule_id="AP-D06", code="UNREADABLE_FILE", severity="BLOCK",
            domain="pipeline", target=disp,
            message=f"Could not read file: {exc}",
            fix="Verify file permissions and UTF-8 encoding.",
        ))
        return report

    ext = file_path.suffix.lower()
    lines = text.splitlines()

    # Line-by-line high-precision checks
    for line_no, line in enumerate(lines, start=1):
        if "creative-qa:ignore" in line:
            continue
        is_comment = _is_comment_only_line(line, ext)

        # AP-A01: Robotic TTS calls
        if not is_comment:
            for label, pat in ROBOTIC_TTS_PATTERNS:
                if pat.search(line):
                    report.findings.append(Finding(
                        rule_id="AP-A01",
                        code="AUDIO_ROBOTIC_TTS",
                        severity="BLOCK",
                        domain="audio",
                        target=disp,
                        line=line_no,
                        message=f"Forbidden robotic TTS detected: {label}.",
                        fix="Remove robotic TTS; default to diegetic sound + procedural foley/music + kinetic typography, archival public-domain audio, or real human narration WAV (--audio-mode human-wav).",
                        evidence=sanitize_snippet(line),
                    ))
                    break

        # AP-C01: Non-uniform stretched canvas/CSS scale (aspect distortion >= 1.25x)
        if not is_comment:
            for m in STRETCHED_SCALE_RE.finditer(line):
                try:
                    sx, sy = float(m.group(1)), float(m.group(2))
                except ValueError:
                    continue
                if sx > 0 and sy > 0:
                    ratio = max(sx / sy, sy / sx)
                    if ratio >= 1.25:
                        report.findings.append(Finding(
                            rule_id="AP-C01",
                            code="GRAPHICS_STRETCHED_TEXT",
                            severity="BLOCK",
                            domain="graphics",
                            target=disp,
                            line=line_no,
                            message=f"Non-uniform scale({sx}, {sy}) detected (ratio {ratio:.2f}x >= 1.25x), distorting glyphs/graphics.",
                            fix="Use uniform scale(s, s) and choose a true condensed/extended font family instead of stretching glyphs.",
                            evidence=sanitize_snippet(line),
                        ))
                        break
            else:
                m_axis = STRETCHED_AXIS_RE.search(line)
                if m_axis:
                    try:
                        val = float(m_axis.group(2))
                    except ValueError:
                        val = 1.0
                    if val >= 1.25 or (0 < val <= 0.78):
                        report.findings.append(Finding(
                            rule_id="AP-C01",
                            code="GRAPHICS_STRETCHED_TEXT",
                            severity="BLOCK",
                            domain="graphics",
                            target=disp,
                            line=line_no,
                            message=f"Single-axis scale{m_axis.group(1)}({val}) stretches geometry/typography non-uniformly.",
                            fix="Replace single-axis stretch with proper typographic metrics or uniform scaling.",
                            evidence=sanitize_snippet(line),
                        ))

        # AP-B01: Slow fade-from-black (> 0.45s)
        if not is_comment:
            m_fade = SLOW_FADE_EXPR_RE.search(line)
            if m_fade:
                try:
                    dur = float(m_fade.group(1))
                except ValueError:
                    dur = 0.0
                if dur > 0.45:
                    report.findings.append(Finding(
                        rule_id="AP-B01",
                        code="INTRO_SLOW_FADE_IN",
                        severity="WARN",
                        domain="intro",
                        target=disp,
                        line=line_no,
                        message=f"Slow opening fade-in ({dur:.2f}s > 0.40s threshold) delays Frame-0 visual impact.",
                        fix="Reduce opening fade-from-black to <= 0.35s (or use a Frame-0 hard cut / pattern interrupt).",
                        evidence=sanitize_snippet(line),
                    ))
            m_ff_fade = FFMPEG_FADE_IN_RE.search(line)
            if m_ff_fade:
                try:
                    dur = float(m_ff_fade.group(1))
                except ValueError:
                    dur = 0.0
                if dur > 0.45:
                    report.findings.append(Finding(
                        rule_id="AP-B01",
                        code="INTRO_SLOW_FADE_IN",
                        severity="WARN",
                        domain="intro",
                        target=disp,
                        line=line_no,
                        message=f"FFmpeg opening fade-in duration {dur:.2f}s exceeds 0.40s hook limit.",
                        fix="Shorten fade=t=in:d<=0.35 or open immediately on animated visual evidence.",
                        evidence=sanitize_snippet(line),
                    ))

        # AP-C02: Linear CSS transitions/animations (ignore pure spin/rotate loaders)
        if ext in {".html", ".htm", ".css"} and not is_comment:
            if CSS_LINEAR_TRANSITION_RE.search(line) and "spin" not in line.lower() and "rotate" not in line.lower():
                report.findings.append(Finding(
                    rule_id="AP-C02",
                    code="MOTION_LINEAR_EASING",
                    severity="WARN",
                    domain="graphics",
                    target=disp,
                    line=line_no,
                    message="Linear CSS motion timing feels robotic for UI/graphics reveals.",
                    fix="Use cubic-bezier(0.16, 1, 0.3, 1) (easeOutExpo) or spring physics instead of linear.",
                    evidence=sanitize_snippet(line),
                ))

        # AP-C06: Harsh unsharp-mask ringing or heavy vignette
        if not is_comment:
            m_unsharp = FFMPEG_UNSHARP_RE.search(line)
            if m_unsharp and float(m_unsharp.group(1)) > 1.5:
                report.findings.append(Finding(
                    rule_id="AP-C06",
                    code="GRAPHICS_HARSH_UNSHARP",
                    severity="WARN",
                    domain="graphics",
                    target=disp,
                    line=line_no,
                    message=f"Aggressive unsharp amount ({m_unsharp.group(1)} > 1.5) creates edge ringing halos.",
                    fix="Keep unsharp luma amount <= 1.0 or omit post-sharpening and render at native resolution.",
                    evidence=sanitize_snippet(line),
                ))
            m_vig = FFMPEG_VIGNETTE_RE.search(line)
            if m_vig:
                # PI/2 or vignette=1.2+ is heavy; PI/4 (~0.78) is standard ceiling
                val = float(m_vig.group(1))
                is_heavy = ("PI/" in m_vig.group(0) and val < 3.0) or ("PI/" not in m_vig.group(0) and val > 0.85)
                if is_heavy:
                    report.findings.append(Finding(
                        rule_id="AP-C06",
                        code="GRAPHICS_HEAVY_VIGNETTE",
                        severity="WARN",
                        domain="graphics",
                        target=disp,
                        line=line_no,
                        message="Heavy vignette filter creates artificial dark tunnel corners.",
                        fix="Limit corner vignette attenuation to <= 25% (e.g. PI/5 or subtle radial falloff).",
                        evidence=sanitize_snippet(line),
                    ))

        # AP-B03: Throat-clearing script/commentary string literals in code
        if not is_comment and ('"' in line or "'" in line):
            for label, pat in THROAT_CLEARING_PATTERNS:
                if pat.search(line):
                    report.findings.append(Finding(
                        rule_id="AP-B03",
                        code="SCRIPT_THROAT_CLEARING_PHRASE",
                        severity="WARN",
                        domain="intro",
                        target=disp,
                        line=line_no,
                        message=f"Throat-clearing intro phrase detected in script literal ({label}).",
                        fix="Cut filler preamble and open immediately on live stakes, contrast, or a concrete metric.",
                        evidence=sanitize_snippet(line),
                    ))
                    break

        # AP-C07: NO_LOWPOLY_OR_OLD_FRACTAL
        if not is_comment:
            if FLAT_SHADING_RE.search(line):
                report.findings.append(Finding(
                    rule_id="AP-C07",
                    code="NO_LOWPOLY_OR_OLD_FRACTAL",
                    severity="BLOCK",
                    domain="graphics",
                    target=disp,
                    line=line_no,
                    message="Low-poly faceted shading (`flatShading: true`) violates photographic cinema fidelity.",
                    fix="Use smooth vertex normals, 4K PBR textures, ACES Filmic tone mapping, or real photogrammetry/government plates (SSIM >= 0.96, PSNR >= 34 dB).",
                    evidence=sanitize_snippet(line),
                ))
            elif WIREFRAME_TRUE_RE.search(line):
                report.findings.append(Finding(
                    rule_id="AP-C07",
                    code="NO_LOWPOLY_OR_OLD_FRACTAL",
                    severity="BLOCK",
                    domain="graphics",
                    target=disp,
                    line=line_no,
                    message="Wireframe primitive rendering (`wireframe: true`) detected (retro-grid/low-poly antipattern).",
                    fix="Render physically shaded PBR surfaces with ACES Filmic lighting instead of debug/retro wireframes unless explicitly requested.",
                    evidence=sanitize_snippet(line),
                ))
            else:
                m_sph = LOW_SEG_SPHERE_RE.search(line)
                m_cone = LOW_SEG_CONE_RE.search(line)
                m_cyl = LOW_SEG_CYLINDER_RE.search(line)
                m_poly = LOW_SEG_POLYHEDRON_RE.search(line)
                if m_sph:
                    wseg = int(m_sph.group(1))
                    hseg = int(m_sph.group(2)) if m_sph.group(2) else wseg
                    if wseg < 16 or hseg < 12:
                        report.findings.append(Finding(
                            rule_id="AP-C07",
                            code="NO_LOWPOLY_OR_OLD_FRACTAL",
                            severity="BLOCK",
                            domain="graphics",
                            target=disp,
                            line=line_no,
                            message=f"Low-segment SphereGeometry ({wseg}x{hseg} < 16 segments) produces visible faceted silhouettes.",
                            fix="Increase curved mesh tessellation to >= 32x24 segments with smooth normals and PBR maps.",
                            evidence=sanitize_snippet(line),
                        ))
                elif m_cone and int(m_cone.group(1)) < 16:
                    report.findings.append(Finding(
                        rule_id="AP-C07",
                        code="NO_LOWPOLY_OR_OLD_FRACTAL",
                        severity="BLOCK",
                        domain="graphics",
                        target=disp,
                        line=line_no,
                        message=f"Low-segment ConeGeometry ({m_cone.group(1)} < 16 radial segments) produces faceted low-poly edges.",
                        fix="Use >= 24-32 radial segments (or scanned/photogrammetry meshes) with smooth normals.",
                        evidence=sanitize_snippet(line),
                    ))
                elif m_cyl and int(m_cyl.group(1)) < 16:
                    report.findings.append(Finding(
                        rule_id="AP-C07",
                        code="NO_LOWPOLY_OR_OLD_FRACTAL",
                        severity="BLOCK",
                        domain="graphics",
                        target=disp,
                        line=line_no,
                        message=f"Low-segment CylinderGeometry ({m_cyl.group(1)} < 16 radial segments) produces faceted low-poly edges.",
                        fix="Use >= 24-32 radial segments (or scanned/photogrammetry meshes) with smooth normals.",
                        evidence=sanitize_snippet(line),
                    ))
                elif m_poly:
                    report.findings.append(Finding(
                        rule_id="AP-C07",
                        code="NO_LOWPOLY_OR_OLD_FRACTAL",
                        severity="BLOCK",
                        domain="graphics",
                        target=disp,
                        line=line_no,
                        message="Low-detail polyhedron primitive detected (faceted low-poly antipattern).",
                        fix="Replace faceted polyhedra with high-segment smooth PBR geometry or real photogrammetry assets.",
                        evidence=sanitize_snippet(line),
                    ))
                elif OLD_FRACTAL_PLASMA_RE.search(line):
                    report.findings.append(Finding(
                        rule_id="AP-C07",
                        code="NO_LOWPOLY_OR_OLD_FRACTAL",
                        severity="BLOCK",
                        domain="graphics",
                        target=disp,
                        line=line_no,
                        message="Old-school Mandelbrot / Perlin-rainbow / retro-grid fractal visual detected.",
                        fix="Default to photographic cinema fidelity (4K PBR, real satellite/government plates, physically plausible ACES lighting) unless explicitly requested.",
                        evidence=sanitize_snippet(line),
                    ))
                elif ext in {".glsl", ".frag"} and RAINBOW_PLASMA_SHADER_RE.search(line) and not re.search(r"(?i)aces|tonemap|filmic", text):
                    report.findings.append(Finding(
                        rule_id="AP-C07",
                        code="NO_LOWPOLY_OR_OLD_FRACTAL",
                        severity="BLOCK",
                        domain="graphics",
                        target=disp,
                        line=line_no,
                        message="Un-toned multi-sine plasma shader detected without ACES/filmic tone mapping.",
                        fix="Use physically plausible PBR lighting and ACES Filmic tone mapping rather than un-toned plasma shaders.",
                        evidence=sanitize_snippet(line),
                    ))

    # Whole-file pipeline / shader architectural checks
    # AP-D02: FFmpeg MP4 video encode missing -movflags +faststart or yuv420p
    has_video_encode = bool(
        re.search(r"""(?:\blibx264\b|\blibx265\b|\bh264_videotoolbox\b)""", text)
    )
    if has_video_encode:
        if "+faststart" not in text:
            report.findings.append(Finding(
                rule_id="AP-D02",
                code="PIPELINE_MISSING_FASTSTART",
                severity="BLOCK",
                domain="pipeline",
                target=disp,
                message="Video encoding pipeline writes H.264/H.265 without `-movflags +faststart`.",
                fix="Add `-movflags +faststart` to FFmpeg output flags so the MP4 `moov` atom enables instant streaming.",
            ))
        if "yuv420p" not in text:
            report.findings.append(Finding(
                rule_id="AP-D02",
                code="PIPELINE_MISSING_YUV420P",
                severity="WARN",
                domain="pipeline",
                target=disp,
                message="Video encoding pipeline does not explicitly enforce `-pix_fmt yuv420p`.",
                fix="Add `-pix_fmt yuv420p -color_range tv` for universal QuickTime, Safari, and mobile decode compatibility.",
            ))

    # AP-C05: Three.js WebGLRenderer or GLSL fragment shader missing ACES / tone mapping
    if "WebGLRenderer" in text:
        if not re.search(r"""ACESFilmicToneMapping|toneMapping""", text):
            report.findings.append(Finding(
                rule_id="AP-C05",
                code="SHADER_MISSING_ACES_TONEMAPPING",
                severity="WARN",
                domain="graphics",
                target=disp,
                message="Three.js WebGLRenderer initialized without ACESFilmicToneMapping.",
                fix="Configure `renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;`.",
            ))
    elif ext in {".frag", ".glsl"} and "gl_FragColor" in text:
        if not re.search(r"""(?i)(?:aces|tonemap|reinhard|uncharted|filmic|agx)""", text):
            report.findings.append(Finding(
                rule_id="AP-C05",
                code="SHADER_MISSING_ACES_TONEMAPPING",
                severity="WARN",
                domain="graphics",
                target=disp,
                message="GLSL fragment shader outputs linear/unmapped color without ACES/filmic tone mapping.",
                fix="Apply an ACES Filmic ODT curve + sRGB gamma encoding before writing final fragment output.",
            ))

    return report


def scan_code_path(target: Path, *, base_dir: Path | None = None) -> GateReport:
    """Scan a single code file or recursively scan a directory of pipeline/shader files."""
    report = GateReport()
    target = target.resolve()
    if target.is_file():
        return scan_code_file(target, base_dir=base_dir)
    if not target.exists():
        report.findings.append(Finding(
            rule_id="AP-D06", code="MISSING_TARGET", severity="BLOCK",
            domain="pipeline", target=sanitize_display_path(target, base_dir),
            message="Requested code scan path does not exist.",
            fix="Provide a valid file or directory path.",
        ))
        return report

    for dirpath, dirnames, filenames in os.walk(target, topdown=True):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            if fname.endswith(".min.js"):
                continue
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() in CODE_EXTENSIONS:
                report.merge(scan_code_file(fpath, base_dir=base_dir))
    return report


# ---------------------------------------------------------------------------
# 2. StoryPackage & SRT/VTT Caption Scanner
# ---------------------------------------------------------------------------

def _word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+", text or ""))


def scan_captions_file(caption_path: Path, *, base_dir: Path | None = None) -> GateReport:
    """Audit an SRT or VTT caption file for >2-line cues, overly long lines, or >165 WPM spikes."""
    report = GateReport()
    disp = sanitize_display_path(caption_path, base_dir)
    report.targets_scanned.append(disp)

    try:
        raw = caption_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        report.findings.append(Finding(
            rule_id="AP-E02", code="CAPTION_UNREADABLE", severity="WARN",
            domain="storyboard", target=disp,
            message=f"Could not read captions: {exc}",
            fix="Ensure valid UTF-8 SRT/VTT caption file.",
        ))
        return report

    blocks = re.split(r"\r?\n\s*\r?\n", raw.strip())
    ts_re = re.compile(
        r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
    )

    def _to_sec(h: str, m: str, s: str, ms: str) -> float:
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    over_2_lines: list[tuple[int, int]] = []
    high_wpm_cues: list[tuple[int, float]] = []
    cue_idx = 0

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines or lines[0].upper().startswith("WEBVTT"):
            continue
        ts_idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if ts_idx is None:
            continue
        cue_idx += 1
        m_ts = ts_re.search(lines[ts_idx])
        text_lines = lines[ts_idx + 1 :]
        if len(text_lines) > 2:
            over_2_lines.append((cue_idx, len(text_lines)))
        if m_ts and text_lines:
            t0 = _to_sec(*m_ts.groups()[:4])
            t1 = _to_sec(*m_ts.groups()[4:])
            dur = max(0.1, t1 - t0)
            wc = _word_count(" ".join(text_lines))
            wpm = (wc / dur) * 60.0
            if wc >= 8 and wpm > 165.0:
                high_wpm_cues.append((cue_idx, wpm))

    if over_2_lines:
        sample = ", ".join(f"cue #{c} ({n} lines)" for c, n in over_2_lines[:5])
        report.findings.append(Finding(
            rule_id="AP-E02",
            code="CAPTION_TOO_MANY_LINES",
            severity="WARN",
            domain="storyboard",
            target=disp,
            message=f"{len(over_2_lines)} caption cue(s) exceed the broadcast 2-line maximum: {sample}.",
            fix="Split long cues into <= 2 lines (<= 42 chars/line) timed cleanly across shorter 2.0-3.5s subtitle intervals.",
        ))

    if high_wpm_cues:
        worst_cue, worst_wpm = max(high_wpm_cues, key=lambda x: x[1])
        report.findings.append(Finding(
            rule_id="AP-E02",
            code="CAPTION_WPM_TOO_FAST",
            severity="WARN",
            domain="storyboard",
            target=disp,
            message=f"{len(high_wpm_cues)} caption cue(s) exceed 165 WPM (peak cue #{worst_cue}: {worst_wpm:.0f} WPM).",
            fix="Tighten narration wording or extend beat duration so reading pace stays within 135-165 WPM.",
        ))

    return report


def scan_story_file(story_path: Path, *, base_dir: Path | None = None) -> GateReport:
    """Audit a StoryPackage JSON (and sibling SRT/VTT captions if present)."""
    report = GateReport()
    disp = sanitize_display_path(story_path, base_dir)
    report.targets_scanned.append(disp)

    try:
        data = json.loads(story_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report.findings.append(Finding(
            rule_id="AP-E03", code="STORY_INVALID_JSON", severity="BLOCK",
            domain="storyboard", target=disp,
            message=f"Could not parse StoryPackage JSON: {exc}",
            fix="Fix JSON syntax before running quality gates.",
        ))
        return report

    if not isinstance(data, dict):
        report.findings.append(Finding(
            rule_id="AP-E03", code="STORY_INVALID_SCHEMA", severity="BLOCK",
            domain="storyboard", target=disp,
            message="StoryPackage root must be a JSON object.",
            fix="Emit standard StoryPackage object with hooks, beats, audio_plan, and verified_facts.",
        ))
        return report

    hooks = data.get("hooks") or []
    beats = data.get("beats") or data.get("shots") or []
    audio_plan = data.get("audio_plan") or {}
    verified_facts = data.get("verified_facts") or []
    harness = str(data.get("harness", "")).lower()

    # 1. AP-B05: Hook variant presence & uniqueness
    hook_lines = [
        str(h.get("line", "") if isinstance(h, dict) else h).strip()
        for h in hooks
        if str(h.get("line", "") if isinstance(h, dict) else h).strip()
    ]
    if len(hook_lines) < 3:
        report.findings.append(Finding(
            rule_id="AP-B05",
            code="STORY_INSUFFICIENT_HOOKS",
            severity="WARN",
            domain="intro",
            target=disp,
            message=f"Only {len(hook_lines)} hook variant(s) provided (require >= 3 distinct hook angles).",
            fix="Provide 3 genuinely orthogonal hooks across Split-Contrast, Scale Plunge, Anomaly Spike, or Documentary Lead.",
        ))
    elif len({ln.lower() for ln in hook_lines}) < len(hook_lines):
        report.findings.append(Finding(
            rule_id="AP-B05",
            code="STORY_DUPLICATE_HOOKS",
            severity="WARN",
            domain="intro",
            target=disp,
            message=f"Duplicate hook variants detected ({len({ln.lower() for ln in hook_lines})} unique out of {len(hook_lines)}).",
            fix="Differentiate each hook variant with a distinct opening angle, visual metaphor, or quantitative stake.",
        ))

    # 2. AP-B03: Banned throat-clearing phrases in hooks and opening beats
    intro_candidates: list[tuple[str, str]] = [
        (f"hook[{i + 1}]", ln) for i, ln in enumerate(hook_lines)
    ]
    for b in beats[:2]:
        if isinstance(b, dict):
            bnum = b.get("number", "?")
            for field in ("headline", "narration"):
                val = str(b.get(field, "")).strip()
                if val:
                    intro_candidates.append((f"beat {bnum}.{field}", val))

    seen_throat: set[str] = set()
    for loc, txt in intro_candidates:
        for label, pat in THROAT_CLEARING_PATTERNS:
            if pat.search(txt) and loc not in seen_throat:
                seen_throat.add(loc)
                report.findings.append(Finding(
                    rule_id="AP-B03",
                    code="STORY_THROAT_CLEARING_INTRO",
                    severity="BLOCK",
                    domain="intro",
                    target=disp,
                    message=f"Banned throat-clearing opening phrase ({label}) in {loc}.",
                    fix="Replace preamble with a Frame-0 visual pattern interrupt, concrete metric, or dramatic tension point.",
                    evidence=sanitize_snippet(txt),
                ))
                break

    # 3. Beats pacing, silent-autoplay text, citations, duplication, tension curve
    tensions: list[float] = []
    seen_narrations: dict[str, int] = {}
    any_on_screen = False
    long_holds: list[str] = []
    missing_citations: list[int] = []
    local_path_fields: list[str] = []

    if LOCAL_HOME_PATH_RE.search(str(data.get("source_ref", ""))):
        local_path_fields.append("source_ref")

    for idx, beat in enumerate(beats, start=1):
        if not isinstance(beat, dict):
            continue
        bnum = int(beat.get("number", idx))
        dur = beat.get("duration")
        if dur is None and "in_s" in beat and "out_s" in beat:
            try:
                dur = float(beat["out_s"]) - float(beat["in_s"])
            except (TypeError, ValueError):
                dur = None
        else:
            try:
                dur = float(dur) if dur is not None else None
            except (TypeError, ValueError):
                dur = None

        # AP-B02: Slow opening hook (Beat 1 > 3.5s)
        if idx == 1 and dur is not None and dur > 3.5:
            report.findings.append(Finding(
                rule_id="AP-B02",
                code="STORY_SLOW_HOOK_OPENING",
                severity="BLOCK",
                domain="intro",
                target=disp,
                message=f"Beat 1 hook duration is {dur:.1f}s (> 3.5s maximum for high-retention cold opens).",
                fix="Split Beat 1 into a tight <= 3.0s cold open (0.0-1.2s Pattern Interrupt + 1.2-2.8s Visual Question) using hook_and_intro_architect.py.",
            ))

        # AP-E01: Static hold > 6.5s
        if dur is not None and dur > 6.5:
            long_holds.append(f"beat {bnum} ({dur:.1f}s)")

        # AP-E02: Per-beat computed WPM > 165
        narration = str(beat.get("narration", "")).strip()
        wc = _word_count(narration)
        if dur and dur > 0 and wc >= 10:
            beat_wpm = (wc / dur) * 60.0
            if beat_wpm > 165.0:
                report.findings.append(Finding(
                    rule_id="AP-E02",
                    code="STORY_CAPTION_WPM_HIGH",
                    severity="WARN",
                    domain="storyboard",
                    target=disp,
                    message=f"Beat {bnum} narration runs at {beat_wpm:.0f} WPM ({wc} words in {dur:.1f}s, limit 165 WPM).",
                    fix="Trim narration copy or add visual breathing room so pacing stays <= 165 WPM.",
                ))

        # AP-E05: Duplicate narration across beats
        norm_narr = re.sub(r"\s+", " ", narration.lower()).strip()
        if len(norm_narr) >= 24:
            if norm_narr in seen_narrations:
                report.findings.append(Finding(
                    rule_id="AP-E05",
                    code="STORY_REPEATED_BEAT_NARRATION",
                    severity="WARN",
                    domain="storyboard",
                    target=disp,
                    message=f"Beat {bnum} repeats narration verbatim from Beat {seen_narrations[norm_narr]}.",
                    fix="Advance each beat with new evidence, mechanism details, or a distinct primary quote.",
                    evidence=sanitize_snippet(narration),
                ))
            else:
                seen_narrations[norm_narr] = bnum

        # AP-B04: Silent-autoplay on-screen text
        ost = beat.get("on_screen_text")
        if isinstance(ost, list) and any(str(x).strip() for x in ost):
            any_on_screen = True
        elif isinstance(ost, str) and ost.strip():
            any_on_screen = True

        # AP-E03: Citations & AP-E06: local home path leaks
        src_attr = str(beat.get("source_attribution", "")).strip()
        if not src_attr:
            missing_citations.append(bnum)
        elif LOCAL_HOME_PATH_RE.search(src_attr):
            local_path_fields.append(f"beat[{bnum}].source_attribution")

        # Tension curve collection
        if isinstance(beat.get("tension"), (int, float)):
            tensions.append(float(beat["tension"]))

    if long_holds:
        report.findings.append(Finding(
            rule_id="AP-E01",
            code="STORY_STATIC_HOLD_TOO_LONG",
            severity="BLOCK",
            domain="storyboard",
            target=disp,
            message=f"{len(long_holds)} beat(s) exceed 6.5s max shot hold: {', '.join(long_holds[:6])}.",
            fix="Keep beats <= 6.0s or subdivide long explanations with mid-shot graphic callouts / camera cuts every <= 3.5s.",
        ))

    if beats and not any_on_screen:
        report.findings.append(Finding(
            rule_id="AP-B04",
            code="STORY_MISSING_SILENT_AUTOPLAY_TEXT",
            severity="WARN",
            domain="intro",
            target=disp,
            message="All beats have empty `on_screen_text`; story loses comprehension under silent autoplay.",
            fix="Populate concise 3-7 word kinetic `on_screen_text` callouts on Beat 1 and key metric beats.",
        ))

    # 4. AP-E02: Declared audio_plan WPM > 165
    declared_wpm: float | None = None
    if isinstance(audio_plan, dict):
        if isinstance(audio_plan.get("narration_wpm"), (int, float)):
            declared_wpm = float(audio_plan["narration_wpm"])
        else:
            m_wpm = WPM_TEXT_RE.search(str(audio_plan.get("voice_style", "")))
            if m_wpm:
                declared_wpm = float(m_wpm.group(1))
        if declared_wpm is not None and declared_wpm > 165.0:
            report.findings.append(Finding(
                rule_id="AP-E02",
                code="STORY_CAPTION_WPM_HIGH",
                severity="WARN",
                domain="storyboard",
                target=disp,
                message=f"audio_plan specifies {declared_wpm:.0f} WPM (> 165 WPM ceiling).",
                fix="Lower target vocal/caption pace to 140-160 WPM for broadcast comprehension.",
            ))

        # AP-A01 / AP-A06: TTS audio dependency or missing non-voice audio design
        plan_blob = NEGATED_TTS_RE.sub("", json.dumps(audio_plan))
        if TTS_HINT_RE.search(plan_blob):
            report.findings.append(Finding(
                rule_id="AP-A01",
                code="STORY_TTS_AUDIO_DEPENDENCY",
                severity="BLOCK",
                domain="audio",
                target=disp,
                message="Story audio_plan references robotic/synthetic TTS voice generation.",
                fix="Switch audio_plan to diegetic foley + procedural music + kinetic typography, archival public-domain audio, or recorded human narration.",
            ))
        has_non_voice_cues = bool(
            audio_plan.get("backing_mood")
            or audio_plan.get("sfx_cues")
            or audio_plan.get("ambient_map")
            or any(isinstance(b, dict) and str(b.get("audio_cue", "")).strip() for b in beats)
        )
        if not has_non_voice_cues:
            report.findings.append(Finding(
                rule_id="AP-A06",
                code="STORY_VOICE_ONLY_AUDIO",
                severity="WARN",
                domain="audio",
                target=disp,
                message="No diegetic ambience, SFX cues, or musical bed defined in audio_plan/beats.",
                fix="Add concrete diegetic SFX, foley transients, and ducked score cues so visuals breathe without TTS.",
            ))

    # 5. AP-E03: Unbacked claims
    is_literary = "book" in harness or "fiction" in str(data.get("source_type", "")).lower()
    if not verified_facts and not is_literary:
        report.findings.append(Finding(
            rule_id="AP-E03",
            code="STORY_UNBACKED_CLAIMS",
            severity="BLOCK",
            domain="storyboard",
            target=disp,
            message="StoryPackage contains zero `verified_facts` for a non-fiction / technical harness.",
            fix="Extract and bind primary dated metrics/claims into `verified_facts` with verifiable citations.",
        ))
    if missing_citations:
        report.findings.append(Finding(
            rule_id="AP-E03",
            code="STORY_MISSING_BEAT_CITATIONS",
            severity="BLOCK",
            domain="storyboard",
            target=disp,
            message=f"Beats missing `source_attribution`: {missing_citations}.",
            fix="Attach primary source attribution to every beat.",
        ))

    # 6. AP-E04: Flat or monotonically decaying tension curve
    if len(tensions) >= 4:
        t_range = max(tensions) - min(tensions)
        if t_range < 0.12:
            report.findings.append(Finding(
                rule_id="AP-E04",
                code="STORY_FLAT_TENSION_CURVE",
                severity="WARN",
                domain="storyboard",
                target=disp,
                message=f"Flat emotional tension curve (range {t_range:.2f} < 0.12).",
                fix="Sculpt a clear escalation arc peaking in Act II/Climax (0.85-0.95) before resolution.",
            ))
        elif tensions[0] >= max(tensions) and max(tensions[1:-1]) < tensions[0]:
            report.findings.append(Finding(
                rule_id="AP-E04",
                code="STORY_DECAYING_TENSION_CURVE",
                severity="WARN",
                domain="storyboard",
                target=disp,
                message=f"Tension peaks on Beat 1 ({tensions[0]:.2f}) and decays across middle beats ({[round(x, 2) for x in tensions]}).",
                fix="Escalate stakes through Beats 2-4 so the climax surpasses the opening hook.",
            ))

    # 7. AP-E06: Machine-local path leak inside story metadata
    if local_path_fields:
        report.findings.append(Finding(
            rule_id="AP-E06",
            code="STORY_LOCAL_PATH_LEAK",
            severity="BLOCK",
            domain="pipeline",
            target=disp,
            message=f"Hardcoded machine-local home path found in {', '.join(local_path_fields[:5])}.",
            fix="Replace local `/Users/<name>/` paths with canonical public URLs, archive IDs, or repo-relative paths.",
        ))

    # 8. Scan sibling SRT/VTT caption files automatically if present
    for cap_name in ("captions.en.srt", "captions.en.vtt"):
        cap_path = story_path.parent / cap_name
        if cap_path.is_file():
            report.merge(scan_captions_file(cap_path, base_dir=base_dir))
            break  # SRT and VTT mirror each other; avoid duplicate noise

    return report


def scan_story_path(target: Path, *, base_dir: Path | None = None) -> GateReport:
    """Scan a story.json file or recursively scan a directory of StoryPackages."""
    report = GateReport()
    target = target.resolve()
    if target.is_file():
        if target.suffix.lower() in {".srt", ".vtt"}:
            return scan_captions_file(target, base_dir=base_dir)
        return scan_story_file(target, base_dir=base_dir)
    if not target.exists():
        report.findings.append(Finding(
            rule_id="AP-E03", code="MISSING_TARGET", severity="BLOCK",
            domain="storyboard", target=sanitize_display_path(target, base_dir),
            message="Requested story scan path does not exist.",
            fix="Provide a valid story.json file or output directory.",
        ))
        return report

    found = sorted(target.rglob("story.json"))
    for sp in found:
        report.merge(scan_story_file(sp, base_dir=base_dir))
    return report


# ---------------------------------------------------------------------------
# 3. FFprobe & Binary MP4 Media Telemetry Scanner
# ---------------------------------------------------------------------------

def _find_binary(name: str) -> str | None:
    """Resolve full ffmpeg/ffprobe binary, preferring system Homebrew/usr builds over minimal shims."""
    for candidate in (
        Path("/opt/homebrew/bin") / name,
        Path("/usr/local/bin") / name,
        Path("/usr/bin") / name,
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / name
    if local_bin.is_file() and os.access(local_bin, os.X_OK):
        return str(local_bin)
    return None


def check_mp4_faststart(mp4_path: Path) -> bool | None:
    """Pure-stdlib MP4 top-level atom parser: True if `moov` appears before `mdat`."""
    try:
        file_size = mp4_path.stat().st_size
        pos = 0
        moov_pos: int | None = None
        mdat_pos: int | None = None
        with mp4_path.open("rb") as fh:
            while pos + 8 <= file_size:
                fh.seek(pos)
                hdr = fh.read(8)
                if len(hdr) < 8:
                    break
                size, box_type = struct.unpack(">I4s", hdr)
                if size == 1:
                    ext = fh.read(8)
                    if len(ext) < 8:
                        break
                    size = struct.unpack(">Q", ext)[0]
                elif size == 0:
                    size = file_size - pos
                if size < 8:
                    break
                if box_type == b"moov" and moov_pos is None:
                    moov_pos = pos
                elif box_type == b"mdat" and mdat_pos is None:
                    mdat_pos = pos
                if moov_pos is not None and mdat_pos is not None:
                    break
                pos += size
        if moov_pos is None or mdat_pos is None:
            return None
        return moov_pos < mdat_pos
    except OSError:
        return None


def _parse_fps(rate_str: str) -> float:
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        try:
            d = float(den)
            return float(num) / d if d else 0.0
        except ValueError:
            return 0.0
    try:
        return float(rate_str)
    except ValueError:
        return 0.0


def scan_video_file(video_path: Path, *, base_dir: Path | None = None) -> GateReport:
    """Inspect a video file using faststart atom check + ffprobe + first-0.5s luma & audio checks."""
    report = GateReport()
    video_path = video_path.resolve()
    disp = sanitize_display_path(video_path, base_dir)
    report.targets_scanned.append(disp)

    if not video_path.is_file():
        report.findings.append(Finding(
            rule_id="AP-D01", code="MEDIA_MISSING", severity="BLOCK",
            domain="pipeline", target=disp,
            message="Video file does not exist.",
            fix="Provide a valid rendered MP4/MOV/WebM path.",
        ))
        return report

    telemetry: dict[str, Any] = {
        "target": disp,
        "size_mb": round(video_path.stat().st_size / (1024 * 1024), 2),
    }

    # Faststart atom check for MP4/M4V/MOV containers
    if video_path.suffix.lower() in {".mp4", ".m4v", ".mov"}:
        faststart = check_mp4_faststart(video_path)
        telemetry["faststart_moov_first"] = faststart
        if faststart is False:
            report.findings.append(Finding(
                rule_id="AP-D02",
                code="MEDIA_FASTSTART_MISSING",
                severity="BLOCK",
                domain="pipeline",
                target=disp,
                message="MP4 `moov` atom follows `mdat` (missing `-movflags +faststart`).",
                fix="Remux with `ffmpeg -i in.mp4 -c copy -movflags +faststart out.mp4`.",
            ))

    ffprobe = _find_binary("ffprobe")
    if not ffprobe:
        report.findings.append(Finding(
            rule_id="AP-D02", code="FFPROBE_UNAVAILABLE", severity="WARN",
            domain="pipeline", target=disp,
            message="ffprobe binary not found; skipped stream telemetry checks.",
            fix="Install ffmpeg/ffprobe (`brew install ffmpeg`) to enable media stream verification.",
        ))
        report.media_telemetry.append(telemetry)
        return report

    try:
        probe_raw = subprocess.check_output(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video_path)],
            stderr=subprocess.STDOUT,
            timeout=15,
        )
        probe = json.loads(probe_raw.decode("utf-8", errors="replace"))
    except (subprocess.SubprocessError, json.JSONDecodeError) as exc:
        report.findings.append(Finding(
            rule_id="AP-D01", code="FFPROBE_FAILED", severity="BLOCK",
            domain="pipeline", target=disp,
            message=f"ffprobe failed to inspect media: {exc}",
            fix="Verify file is a valid, finalized container.",
        ))
        report.media_telemetry.append(telemetry)
        return report

    streams = probe.get("streams", [])
    fmt = probe.get("format", {})
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    telemetry["duration_s"] = round(float(fmt.get("duration", 0.0) or 0.0), 2)

    if not vstream:
        report.findings.append(Finding(
            rule_id="AP-D01", code="MEDIA_NO_VIDEO_STREAM", severity="BLOCK",
            domain="pipeline", target=disp,
            message="Media file has no video stream.",
            fix="Verify video encoder mapping in FFmpeg command.",
        ))
    else:
        w = int(vstream.get("width", 0) or 0)
        h = int(vstream.get("height", 0) or 0)
        pix_fmt = str(vstream.get("pix_fmt", "unknown"))
        fps = _parse_fps(str(vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0"))
        sar = str(vstream.get("sample_aspect_ratio") or "1:1")
        telemetry.update({
            "width": w,
            "height": h,
            "fps": round(fps, 3),
            "video_codec": vstream.get("codec_name", "unknown"),
            "pix_fmt": pix_fmt,
            "sar": sar,
        })
        if w < 720 or h < 720:
            report.findings.append(Finding(
                rule_id="AP-D03", code="MEDIA_LOW_RESOLUTION", severity="WARN",
                domain="pipeline", target=disp,
                message=f"Resolution {w}x{h} is below 720p delivery floor.",
                fix="Render at >= 1920x1080 (16:9) or 1080x1920 (9:16).",
            ))
        if fps < 23.5:
            report.findings.append(Finding(
                rule_id="AP-D03", code="MEDIA_LOW_FPS", severity="WARN",
                domain="pipeline", target=disp,
                message=f"Frame rate {fps:.2f} fps is below 24 fps cinema floor.",
                fix="Render at 24, 30, or 60 fps.",
            ))
        if pix_fmt not in {"yuv420p", "yuv420p10le", "unknown"}:
            report.findings.append(Finding(
                rule_id="AP-D02", code="MEDIA_NON_YUV420P", severity="BLOCK",
                domain="pipeline", target=disp,
                message=f"Pixel format `{pix_fmt}` breaks Safari/QuickTime/mobile players.",
                fix="Re-encode with `-pix_fmt yuv420p -color_range tv`.",
            ))
        if sar not in {"1:1", "0:1", "N/A"}:
            report.findings.append(Finding(
                rule_id="AP-D03", code="MEDIA_NON_SQUARE_SAR", severity="BLOCK",
                domain="pipeline", target=disp,
                message=f"Non-square pixel aspect ratio SAR={sar} indicates stretched video.",
                fix="Render with square pixels (`setsar=1:1`) matching target display aspect.",
            ))

    if not astream:
        report.findings.append(Finding(
            rule_id="AP-A03", code="MEDIA_NO_AUDIO_STREAM", severity="WARN",
            domain="audio", target=disp,
            message="Video has no audio track (missing diegetic/procedural/music audio bed).",
            fix="Mux a stereo 48 kHz AAC diegetic/music bed mastered to -14 LUFS.",
        ))
    else:
        telemetry.update({
            "audio_codec": astream.get("codec_name", "unknown"),
            "audio_sample_rate": int(astream.get("sample_rate", 0) or 0),
            "audio_channels": int(astream.get("channels", 0) or 0),
        })

    # Fast first-0.5s luma & first-3s audio loudness telemetry via ffmpeg
    ffmpeg = _find_binary("ffmpeg")
    if ffmpeg and vstream:
        try:
            proc = subprocess.run(
                [
                    ffmpeg, "-nostdin", "-v", "info",
                    "-t", "0.5", "-i", str(video_path),
                    "-vf", "signalstats,metadata=mode=print:file=-",
                    "-f", "null", "-",
                ],
                capture_output=True, text=True, timeout=15,
            )
            yavgs = [float(m) for m in re.findall(r"lavfi\.signalstats\.YAVG=([0-9.]+)", proc.stdout)]
            if yavgs:
                telemetry["opening_0_5s_yavg_min"] = round(min(yavgs), 2)
                telemetry["opening_0_5s_yavg_mean"] = round(sum(yavgs) / len(yavgs), 2)
                telemetry["opening_0_5s_frames_checked"] = len(yavgs)
                black_frames = sum(1 for y in yavgs if y < 18.0)
                if yavgs[0] < 18.0 and (black_frames / len(yavgs)) >= 0.4:
                    report.findings.append(Finding(
                        rule_id="AP-D01",
                        code="MEDIA_BLACK_OPENING",
                        severity="BLOCK",
                        domain="intro",
                        target=disp,
                        message=(
                            f"Opening 0.5s stays black (frame0 YAVG={yavgs[0]:.1f}, "
                            f"{black_frames}/{len(yavgs)} frames below YAVG 18; studio black=16)."
                        ),
                        fix="Eliminate black lead-in and open Frame-0 with visible luminance (YAVG >= 22).",
                    ))
                elif yavgs[0] <= 16.5:
                    report.findings.append(Finding(
                        rule_id="AP-B01",
                        code="MEDIA_FRAME0_BLACK",
                        severity="WARN",
                        domain="intro",
                        target=disp,
                        message=(
                            f"Frame 0 opens on pure black (YAVG={yavgs[0]:.1f}) before fading up to "
                            f"{max(yavgs):.1f} at 0.5s."
                        ),
                        fix="Start Frame 0 with partial/full exposure (or fade >= 0.25 at frame 0) for instant thumbnail & autoplay punch.",
                    ))
        except subprocess.SubprocessError:
            pass

    if ffmpeg and astream:
        try:
            proc = subprocess.run(
                [
                    ffmpeg, "-nostdin", "-v", "info",
                    "-t", "3.0", "-i", str(video_path),
                    "-af", "volumedetect",
                    "-vn", "-f", "null", "-",
                ],
                capture_output=True, text=True, timeout=15,
            )
            m_mean = re.search(r"mean_volume:\s*([-0-9.]+)\s*dB", proc.stderr)
            m_max = re.search(r"max_volume:\s*([-0-9.]+)\s*dB", proc.stderr)
            if m_mean and m_max:
                mean_db = float(m_mean.group(1))
                max_db = float(m_max.group(1))
                telemetry["opening_3s_mean_db"] = mean_db
                telemetry["opening_3s_max_db"] = max_db
                if mean_db < -45.0:
                    report.findings.append(Finding(
                        rule_id="AP-A03",
                        code="MEDIA_DEAD_OPENING_AUDIO",
                        severity="BLOCK",
                        domain="audio",
                        target=disp,
                        message=f"First 3.0s audio is effectively silent (mean {mean_db:.1f} dB < -45 dB).",
                        fix="Plant an immediate Frame-0 diegetic transient or musical bed within 0.0-0.35s.",
                    ))
                if max_db > -0.3:
                    report.findings.append(Finding(
                        rule_id="AP-A02",
                        code="MEDIA_AUDIO_CLIPPING",
                        severity="WARN",
                        domain="audio",
                        target=disp,
                        message=f"Opening audio peak reaches {max_db:.1f} dBFS (> -1.0 dBTP broadcast ceiling).",
                        fix="Apply true-peak limiter (`alimiter=limit=-1dB`) targeting -14 LUFS.",
                    ))
        except subprocess.SubprocessError:
            pass

    report.media_telemetry.append(telemetry)
    return report


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Cinema Quality & Avoidable Antipatterns Gate (code, story, and video telemetry)."
    )
    parser.add_argument(
        "--scan-code", action="append", default=[],
        help="File or directory of pipeline/shader/graphics code to scan (repeatable).",
    )
    parser.add_argument(
        "--scan-story", action="append", default=[],
        help="StoryPackage story.json, SRT/VTT file, or directory of stories to scan (repeatable).",
    )
    parser.add_argument(
        "--scan-video", action="append", default=[],
        help="Video file (.mp4/.mov/.webm) to inspect via ffprobe/ffmpeg/faststart (repeatable).",
    )
    parser.add_argument(
        "--base-dir", type=Path, default=None,
        help="Optional root directory for clean relative paths in output reports.",
    )
    parser.add_argument(
        "--out", type=Path, default=None,
        help="Optional path to write structured JSON audit report.",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Print JSON report to stdout instead of concise text summary.",
    )
    parser.add_argument(
        "--fail-on-warn", action="store_true",
        help="Return non-zero exit code on WARN findings as well as BLOCK findings.",
    )
    args = parser.parse_args(argv)

    if not (args.scan_code or args.scan_story or args.scan_video):
        parser.error("Provide at least one of --scan-code, --scan-story, or --scan-video.")

    combined = GateReport()
    for p in args.scan_code:
        combined.merge(scan_code_path(Path(p), base_dir=args.base_dir))
    for p in args.scan_story:
        combined.merge(scan_story_path(Path(p), base_dir=args.base_dir))
    for p in args.scan_video:
        combined.merge(scan_video_file(Path(p), base_dir=args.base_dir))

    payload = combined.to_dict()

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(
            f"[{payload['status']}] scanned={payload['targets_scanned_count']} "
            f"blocks={payload['block_count']} warns={payload['warn_count']}"
        )
        for f in combined.findings:
            loc = f":{f.line}" if f.line else ""
            print(f"  - [{f.severity}] ({f.rule_id}/{f.code}) {f.target}{loc} — {f.message}")
            print(f"      Fix: {f.fix}")

    if combined.block_count > 0:
        return 2
    if args.fail_on_warn and combined.warn_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
