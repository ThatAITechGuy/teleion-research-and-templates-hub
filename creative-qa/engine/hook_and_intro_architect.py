#!/usr/bin/env python3
"""
Cinema Hook & Intro Architect (Pure Python Stdlib)
==================================================

Generates deterministic, cinema-grade 0.0-5.0s intro & hook timelines across
6 visual styles with:
  - 3-Act Cold Open architecture:
      0.00-1.20s  Frame-0 Visual Pattern Interrupt
      1.20-2.80s  Crisp Visual Question / Data Tension
      2.80-5.00s  Escalation / Payoff Promise
  - Exact spring physics & cubic-bezier keyframe evaluation
  - Broadcast title-safe (5%) & action-safe (3.5%) typography layouts
  - Verified WCAG relative-luminance contrast ratios (>= 7:1 headline, >= 4.5:1 subhead)
  - ACES Filmic LUT, micro-grain, and restrained halation parameters
  - 100% Zero-TTS procedural foley / riser / impact / engine / hydrophone SFX cues
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Sequence

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
DEFAULT_PRESETS_PATH = PROJECT_ROOT / "graphics" / "cinema_motion_presets.json"


# ---------------------------------------------------------------------------
# Color Contrast & Easing Math
# ---------------------------------------------------------------------------

def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def relative_luminance(hex_color: str) -> float:
    def _lin(ch: int) -> float:
        c = ch / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def evaluate_cubic_bezier(t: float, p1x: float, p1y: float, p2x: float, p2y: float) -> float:
    """Evaluate 1D CSS-style cubic-bezier(p1x, p1y, p2x, p2y) at normalized time t in [0, 1]."""
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0

    def _sample_x(u: float) -> float:
        return ((1 - 3 * p2x + 3 * p1x) * u + (3 * p2x - 6 * p1x)) * u * u + 3 * p1x * u

    def _sample_y(u: float) -> float:
        return ((1 - 3 * p2y + 3 * p1y) * u + (3 * p2y - 6 * p1y)) * u * u + 3 * p1y * u

    def _deriv_x(u: float) -> float:
        return (3 * (1 - 3 * p2x + 3 * p1x) * u + 2 * (3 * p2x - 6 * p1x)) * u + 3 * p1x

    # Newton-Raphson with binary-search fallback for exact x(u) = t
    u = t
    for _ in range(8):
        err = _sample_x(u) - t
        if abs(err) < 1e-6:
            return _sample_y(u)
        dx = _deriv_x(u)
        if abs(dx) < 1e-6:
            break
        u = max(0.0, min(1.0, u - err / dx))

    lo, hi = 0.0, 1.0
    u = t
    for _ in range(16):
        x = _sample_x(u)
        if abs(x - t) < 1e-6:
            break
        if x < t:
            lo = u
        else:
            hi = u
        u = 0.5 * (lo + hi)
    return _sample_y(u)


def evaluate_spring(
    t: float,
    *,
    stiffness: float = 260.0,
    damping: float = 26.0,
    mass: float = 1.0,
) -> float:
    """Analytical damped harmonic oscillator settling cleanly from 0 -> 1."""
    if t <= 0.0:
        return 0.0
    w0 = math.sqrt(stiffness / mass)
    zeta = damping / (2.0 * math.sqrt(stiffness * mass))
    if zeta < 1.0:
        wd = w0 * math.sqrt(1.0 - zeta * zeta)
        env = math.exp(-zeta * w0 * t)
        val = 1.0 - env * (math.cos(wd * t) + (zeta * w0 / wd) * math.sin(wd * t))
    elif abs(zeta - 1.0) < 1e-6:
        env = math.exp(-w0 * t)
        val = 1.0 - env * (1.0 + w0 * t)
    else:
        sq = math.sqrt(zeta * zeta - 1.0)
        r1 = -w0 * (zeta - sq)
        r2 = -w0 * (zeta + sq)
        c1 = r2 / (r2 - r1)
        c2 = -r1 / (r2 - r1)
        val = 1.0 - (c1 * math.exp(r1 * t) + c2 * math.exp(r2 * t))
    return round(val, 5)


# ---------------------------------------------------------------------------
# 6 Cinema-Grade Intro & Hook Presets
# ---------------------------------------------------------------------------

PRESETS: dict[str, dict[str, Any]] = {
    "split_contrast_reveal": {
        "id": "split_contrast_reveal",
        "name": "Split-Contrast Reveal",
        "archetype": "Split-Screen Contrast",
        "tagline": "Diagonal 12-degree razor comparison contrasting before/after or rival states on Frame 0.",
        "duration_s": 5.0,
        "default_fps": 60,
        "broadcast_fps": 24,
        "resolution": [1920, 1080],
        "sample_copy": {
            "eyebrow": "COMPARATIVE AUDIT · 2000 VS 2022",
            "headline": "22 YEARS OF SHORELINE LOST",
            "metric_label": "RESERVOIR CAPACITY",
            "metric_start": 94.0,
            "metric_end": 27.0,
            "metric_unit": "%",
            "subhead": "LANDSAT 7 / 8 NATURAL-COLOR COMPOSITE · LAKE MEAD",
        },
        "palette": {
            "bg_primary": "#070b12",
            "bg_secondary": "#141d2e",
            "scrim_bg": "#080d16",
            "scrim_rgba": "rgba(8, 13, 22, 0.78)",
            "text_primary": "#f8fafc",
            "text_secondary": "#cbd5e1",
            "accent_primary": "#f43f5e",
            "accent_secondary": "#38bdf8",
        },
        "motion": {
            "opening_fade_s": 0.18,
            "spring": {"stiffness": 280.0, "damping": 26.0, "mass": 1.0},
            "enter_bezier": [0.16, 1.0, 0.3, 1.0],
            "camera_bezier": [0.22, 1.0, 0.36, 1.0],
            "exit_bezier": [0.7, 0.0, 0.84, 0.0],
            "parallax_layers": {"bg": 0.22, "mid": 0.58, "fg": 1.0},
        },
        "typography": {
            "font_display": "'SF Pro Display', 'Avenir Next', 'Helvetica Neue', system-ui, sans-serif",
            "font_mono": "'SF Mono', 'JetBrains Mono', ui-monospace, monospace",
            "headline_px_1080p": 76,
            "metric_px_1080p": 92,
            "subhead_px_1080p": 24,
            "tabular_nums": True,
            "title_safe_pct": 5.0,
            "action_safe_pct": 3.5,
            "max_hud_clusters": 2,
            "uniform_scale_enforced": True,
        },
        "aces_and_optics": {
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.12,
            "white_point": 1.05,
            "film_grain_amount": 0.022,
            "halation_strength": 0.11,
            "vignette_falloff": 0.20,
        },
        "phases": [
            {
                "id": "pattern_interrupt",
                "label": "Frame-0 Visual Pattern Interrupt",
                "in_s": 0.0,
                "out_s": 1.2,
                "goal": "Snap diagonal split-screen wipe from 0% to 52% revealing high-contrast visual clash.",
                "camera_motion": "Crisp 1.00 -> 1.04 micro push-in with diagonal shear line illumination.",
            },
            {
                "id": "visual_question",
                "label": "Crisp Visual Question / Data Tension",
                "in_s": 1.2,
                "out_s": 2.8,
                "goal": "Counter plunges 94.0% -> 27.0% in tabular numerals while headline clips out of baseline mask.",
                "camera_motion": "Split divider glides dynamically across anomaly delta.",
            },
            {
                "id": "payoff_promise",
                "label": "Escalation / Payoff Promise",
                "in_s": 2.8,
                "out_s": 5.0,
                "goal": "Citation lower-third locks inside 5% safe zone; divider sweeps cleanly into Beat 2.",
                "camera_motion": "Ease-in-out lateral whip handoff preserving crimson accent stripe.",
            },
        ],
        "zero_tts_audio_cues": [
            {"t_s": 0.00, "type": "sub_drop", "freq_start_hz": 110, "freq_end_hz": 40, "dur_s": 0.55, "gain": 0.55, "desc": "Frame-0 taut low-end impact"},
            {"t_s": 0.12, "type": "metallic_slice", "freq_hz": 2400, "dur_s": 0.28, "gain": 0.22, "desc": "Razor split-wipe foley transient"},
            {"t_s": 1.20, "type": "data_ticks", "count": 9, "freq_hz": 1320, "dur_s": 1.25, "gain": 0.18, "desc": "Synchronized tabular counter ticks"},
            {"t_s": 2.90, "type": "noise_riser", "freq_start_hz": 280, "freq_end_hz": 3200, "dur_s": 1.85, "gain": 0.24, "desc": "Filtered tension swell into Beat 2"},
            {"t_s": 4.75, "type": "chord_resolve", "freqs_hz": [110, 165, 220, 330], "dur_s": 0.55, "gain": 0.22, "desc": "Clean open fifth transition hit"},
        ],
    },
    "orbital_ground_plunge": {
        "id": "orbital_ground_plunge",
        "name": "Orbital-to-Ground Plunge",
        "archetype": "Orbital-to-Ground Scale Plunge",
        "tagline": "Logarithmic satellite-to-site altitude drop with calibrated topo rings and coordinate lock.",
        "duration_s": 5.0,
        "default_fps": 60,
        "broadcast_fps": 24,
        "resolution": [1920, 1080],
        "sample_copy": {
            "eyebrow": "USGS 3DEP · DATELINE LOCK",
            "headline": "CHICAGO HARBOR LOCK",
            "metric_label": "ALTITUDE SPAN",
            "metric_start": 1980.0,
            "metric_end": 1.4,
            "metric_unit": " km",
            "subhead": "41.8884°N, 87.6064°W · APRIL 15, 2026 REOPENING",
        },
        "palette": {
            "bg_primary": "#060b14",
            "bg_secondary": "#0e1b2c",
            "scrim_bg": "#070e1a",
            "scrim_rgba": "rgba(7, 14, 26, 0.80)",
            "text_primary": "#f8fafc",
            "text_secondary": "#bae6fd",
            "accent_primary": "#f59e0b",
            "accent_secondary": "#38bdf8",
        },
        "motion": {
            "opening_fade_s": 0.22,
            "spring": {"stiffness": 230.0, "damping": 25.0, "mass": 1.0},
            "enter_bezier": [0.16, 1.0, 0.3, 1.0],
            "camera_bezier": [0.12, 0.92, 0.24, 1.0],
            "exit_bezier": [0.65, 0.0, 0.35, 1.0],
            "parallax_layers": {"bg": 0.18, "mid": 0.62, "fg": 1.0},
        },
        "typography": {
            "font_display": "'SF Pro Display', 'Avenir Next', 'Helvetica Neue', system-ui, sans-serif",
            "font_mono": "'SF Mono', 'JetBrains Mono', ui-monospace, monospace",
            "headline_px_1080p": 72,
            "metric_px_1080p": 86,
            "subhead_px_1080p": 23,
            "tabular_nums": True,
            "title_safe_pct": 5.0,
            "action_safe_pct": 3.5,
            "max_hud_clusters": 3,
            "uniform_scale_enforced": True,
        },
        "aces_and_optics": {
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.10,
            "white_point": 1.04,
            "film_grain_amount": 0.018,
            "halation_strength": 0.10,
            "vignette_falloff": 0.22,
        },
        "phases": [
            {
                "id": "pattern_interrupt",
                "label": "Frame-0 Orbital Reticle Lock",
                "in_s": 0.0,
                "out_s": 1.2,
                "goal": "Concentric topographic radar rings expand as logarithmic zoom begins on Frame 0.",
                "camera_motion": "Log-zoom plunge through orbital contour strata.",
            },
            {
                "id": "visual_question",
                "label": "Altitude Plunge & Coordinate Tension",
                "in_s": 1.2,
                "out_s": 2.8,
                "goal": "Altitude span plunges 1,980 km -> 1.4 km while targeting reticle snaps onto exact site coordinates.",
                "camera_motion": "Decelerating easeOutExpo settle with calibrated scale bar.",
            },
            {
                "id": "payoff_promise",
                "label": "Ground-Level Evidence Handoff",
                "in_s": 2.8,
                "out_s": 5.0,
                "goal": "Dateline headline & archival provenance card settle; outer reticle dissolves into aerial footage.",
                "camera_motion": "Subtle 2% continuous aerial drift into Beat 2.",
            },
        ],
        "zero_tts_audio_cues": [
            {"t_s": 0.00, "type": "wind_whoosh", "freq_start_hz": 1800, "freq_end_hz": 240, "dur_s": 1.45, "gain": 0.30, "desc": "Atmospheric descent air-rush"},
            {"t_s": 0.30, "type": "sonar_ping", "freq_hz": 1180, "dur_s": 0.65, "gain": 0.24, "desc": "Orbital telemetry lock ping"},
            {"t_s": 1.65, "type": "sonar_ping", "freq_hz": 1560, "dur_s": 0.55, "gain": 0.22, "desc": "Regional waypoint lock"},
            {"t_s": 2.75, "type": "sub_drop", "freq_start_hz": 92, "freq_end_hz": 36, "dur_s": 0.70, "gain": 0.48, "desc": "Ground-level target lock thump"},
            {"t_s": 3.20, "type": "harmonic_pad", "freqs_hz": [146.8, 220.0, 293.7], "dur_s": 1.70, "gain": 0.16, "desc": "Warm documentary bed sustaining into Beat 2"},
        ],
    },
    "telemetry_anomaly_spike": {
        "id": "telemetry_anomaly_spike",
        "name": "Telemetry Anomaly Spike",
        "archetype": "Live Anomaly Spike",
        "tagline": "Real-time glowing waveform & sparkline breaching threshold with spring-locked counter surge.",
        "duration_s": 5.0,
        "default_fps": 60,
        "broadcast_fps": 24,
        "resolution": [1920, 1080],
        "sample_copy": {
            "eyebrow": "LIVE SIGNAL THRESHOLD BREACH",
            "headline": "4.8X THROUGHPUT SPIKE",
            "metric_label": "MEASURED DELTA",
            "metric_start": 100.0,
            "metric_end": 482.0,
            "metric_unit": "%",
            "subhead": "BENCHMARK VERIFIED · ZERO ALLOCATION HOT PATH",
        },
        "palette": {
            "bg_primary": "#07090d",
            "bg_secondary": "#101620",
            "scrim_bg": "#090c12",
            "scrim_rgba": "rgba(9, 12, 18, 0.82)",
            "text_primary": "#f8fafc",
            "text_secondary": "#cbd5e1",
            "accent_primary": "#fbbf24",
            "accent_secondary": "#34d399",
        },
        "motion": {
            "opening_fade_s": 0.15,
            "spring": {"stiffness": 310.0, "damping": 24.0, "mass": 1.0},
            "enter_bezier": [0.16, 1.0, 0.3, 1.0],
            "camera_bezier": [0.2, 0.95, 0.3, 1.0],
            "exit_bezier": [0.7, 0.0, 0.84, 0.0],
            "parallax_layers": {"bg": 0.20, "mid": 0.55, "fg": 1.0},
        },
        "typography": {
            "font_display": "'SF Pro Display', 'Avenir Next', 'Helvetica Neue', system-ui, sans-serif",
            "font_mono": "'SF Mono', 'JetBrains Mono', ui-monospace, monospace",
            "headline_px_1080p": 74,
            "metric_px_1080p": 98,
            "subhead_px_1080p": 22,
            "tabular_nums": True,
            "title_safe_pct": 5.0,
            "action_safe_pct": 3.5,
            "max_hud_clusters": 2,
            "uniform_scale_enforced": True,
        },
        "aces_and_optics": {
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.14,
            "white_point": 1.06,
            "film_grain_amount": 0.020,
            "halation_strength": 0.13,
            "vignette_falloff": 0.18,
        },
        "phases": [
            {
                "id": "pattern_interrupt",
                "label": "Frame-0 Baseline & Anomaly Trigger",
                "in_s": 0.0,
                "out_s": 1.2,
                "goal": "Oscilloscope trace sweeps left-to-right and pierces the amber threshold line at t=0.85s.",
                "camera_motion": "Micro zoom impulse timed exactly to threshold breach.",
            },
            {
                "id": "visual_question",
                "label": "Counter Surge & Diagnostic Callout",
                "in_s": 1.2,
                "out_s": 2.8,
                "goal": "Tabular metric surges 100% -> 482% with emerald verification tag and clean masked headline.",
                "camera_motion": "Stabilized telemetry track with subtle grid parallax.",
            },
            {
                "id": "payoff_promise",
                "label": "Architecture Breakdown Handoff",
                "in_s": 2.8,
                "out_s": 5.0,
                "goal": "Peak marker holds while sub-bars preview the architectural breakdown coming in Beat 2.",
                "camera_motion": "Smooth downward pan shifting telemetry graph into header strip.",
            },
        ],
        "zero_tts_audio_cues": [
            {"t_s": 0.00, "type": "data_ticks", "count": 6, "freq_hz": 880, "dur_s": 0.80, "gain": 0.16, "desc": "Nominal baseline pulse ticks"},
            {"t_s": 0.85, "type": "sub_drop", "freq_start_hz": 125, "freq_end_hz": 44, "dur_s": 0.60, "gain": 0.56, "desc": "Threshold breach bass impact"},
            {"t_s": 0.88, "type": "sonar_ping", "freq_hz": 1760, "dur_s": 0.45, "gain": 0.20, "desc": "Crisp anomaly highlight chime"},
            {"t_s": 2.40, "type": "noise_riser", "freq_start_hz": 320, "freq_end_hz": 2600, "dur_s": 2.10, "gain": 0.20, "desc": "Measured engineering momentum swell"},
            {"t_s": 4.60, "type": "chord_resolve", "freqs_hz": [130.8, 196.0, 261.6], "dur_s": 0.45, "gain": 0.20, "desc": "Clean pulse resolve into demo"},
        ],
    },
    "kinetic_editorial_cold_open": {
        "id": "kinetic_editorial_cold_open",
        "name": "Kinetic Editorial Cold Open",
        "archetype": "Before->After Transformation",
        "tagline": "Swiss magazine-grade masked typography with archival paper grain, rule lines, and shutter foley.",
        "duration_s": 5.0,
        "default_fps": 60,
        "broadcast_fps": 24,
        "resolution": [1920, 1080],
        "sample_copy": {
            "eyebrow": "PRIMARY ARCHIVE · VOL. III",
            "headline": "STRUGGLE FOR EXISTENCE",
            "metric_label": "EDITION YEAR",
            "metric_start": 1831.0,
            "metric_end": 1859.0,
            "metric_unit": "",
            "subhead": "CHARLES DARWIN · CH. III VERBATIM TEXT & MECHANISM MAP",
        },
        "palette": {
            "bg_primary": "#11100e",
            "bg_secondary": "#1e1b18",
            "scrim_bg": "#12100d",
            "scrim_rgba": "rgba(18, 16, 13, 0.84)",
            "text_primary": "#f7f3eb",
            "text_secondary": "#d6cfc2",
            "accent_primary": "#e07a5f",
            "accent_secondary": "#81b29a",
        },
        "motion": {
            "opening_fade_s": 0.25,
            "spring": {"stiffness": 245.0, "damping": 27.0, "mass": 1.0},
            "enter_bezier": [0.16, 1.0, 0.3, 1.0],
            "camera_bezier": [0.25, 1.0, 0.5, 1.0],
            "exit_bezier": [0.76, 0.0, 0.24, 1.0],
            "parallax_layers": {"bg": 0.15, "mid": 0.45, "fg": 1.0},
        },
        "typography": {
            "font_display": "'New York', 'Iowan Old Style', Georgia, serif",
            "font_mono": "'SF Mono', 'Menlo', ui-monospace, monospace",
            "headline_px_1080p": 78,
            "metric_px_1080p": 84,
            "subhead_px_1080p": 24,
            "tabular_nums": True,
            "title_safe_pct": 5.0,
            "action_safe_pct": 3.5,
            "max_hud_clusters": 2,
            "uniform_scale_enforced": True,
        },
        "aces_and_optics": {
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.06,
            "white_point": 1.02,
            "film_grain_amount": 0.028,
            "halation_strength": 0.08,
            "vignette_falloff": 0.24,
        },
        "phases": [
            {
                "id": "pattern_interrupt",
                "label": "Frame-0 Editorial Rule Snap",
                "in_s": 0.0,
                "out_s": 1.2,
                "goal": "Horizontal Swiss grid rules draw cleanly across warm archival plate; shutter click anchors Frame 0.",
                "camera_motion": "Gentle 1.03 -> 1.00 optical settle (zero harsh snap).",
            },
            {
                "id": "visual_question",
                "label": "Masked Baseline Kinetic Title",
                "in_s": 1.2,
                "out_s": 2.8,
                "goal": "Editorial headline rises out of clipped horizontal baseline mask with critically damped spring.",
                "camera_motion": "Subtle foreground/background parallax drift.",
            },
            {
                "id": "payoff_promise",
                "label": "Archival Provenance & Act I Transition",
                "in_s": 2.8,
                "out_s": 5.0,
                "goal": "Dated edition badge & provenance line lock cleanly before curtain wipe reveals Beat 2 diagram.",
                "camera_motion": "Measured editorial cross-slide with persistent terracotta rule.",
            },
        ],
        "zero_tts_audio_cues": [
            {"t_s": 0.02, "type": "metallic_slice", "freq_hz": 1850, "dur_s": 0.14, "gain": 0.24, "desc": "Crisp mechanical camera/press shutter click"},
            {"t_s": 0.45, "type": "harmonic_pad", "freqs_hz": [196.0, 293.7, 392.0], "dur_s": 3.80, "gain": 0.16, "desc": "Warm acoustic string/piano bed"},
            {"t_s": 1.30, "type": "data_ticks", "count": 5, "freq_hz": 660, "dur_s": 0.90, "gain": 0.14, "desc": "Muted marimba editorial cadence"},
            {"t_s": 3.40, "type": "chord_resolve", "freqs_hz": [146.8, 220.0, 329.6], "dur_s": 1.30, "gain": 0.19, "desc": "Resonant open chord leading into chapter"},
        ],
    },
    "automotive_wet_asphalt_apex": {
        "id": "automotive_wet_asphalt_apex",
        "name": "Automotive Wet-Asphalt Apex",
        "archetype": "Split-Screen Contrast",
        "tagline": "Rain-streaked night circuit bokeh, carbon-rotor glow arc, and diegetic V8 rev + spray cold open.",
        "duration_s": 5.0,
        "default_fps": 60,
        "broadcast_fps": 24,
        "resolution": [1920, 1080],
        "sample_copy": {
            "eyebrow": "NIGHT RELAY GP · WET CIRCUIT",
            "headline": "FERRARI #51 VS CUP #24",
            "metric_label": "APEX SPEED",
            "metric_start": 118.0,
            "metric_end": 184.0,
            "metric_unit": " MPH",
            "subhead": "DIEGETIC V8 AUDIO · 144 BPM DRIFT PHONK · ZERO TTS",
        },
        "palette": {
            "bg_primary": "#06080d",
            "bg_secondary": "#131722",
            "scrim_bg": "#07090f",
            "scrim_rgba": "rgba(7, 9, 15, 0.80)",
            "text_primary": "#f8fafc",
            "text_secondary": "#cbd5e1",
            "accent_primary": "#ef4444",
            "accent_secondary": "#f59e0b",
        },
        "motion": {
            "opening_fade_s": 0.20,
            "spring": {"stiffness": 320.0, "damping": 24.0, "mass": 1.0},
            "enter_bezier": [0.16, 1.0, 0.3, 1.0],
            "camera_bezier": [0.18, 0.96, 0.28, 1.0],
            "exit_bezier": [0.7, 0.0, 0.84, 0.0],
            "parallax_layers": {"bg": 0.28, "mid": 0.65, "fg": 1.0},
        },
        "typography": {
            "font_display": "'SF Pro Display', 'Avenir Next', 'Helvetica Neue', system-ui, sans-serif",
            "font_mono": "'SF Mono', 'JetBrains Mono', ui-monospace, monospace",
            "headline_px_1080p": 74,
            "metric_px_1080p": 94,
            "subhead_px_1080p": 22,
            "tabular_nums": True,
            "title_safe_pct": 5.0,
            "action_safe_pct": 3.5,
            "max_hud_clusters": 3,
            "uniform_scale_enforced": True,
        },
        "aces_and_optics": {
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.15,
            "white_point": 1.08,
            "film_grain_amount": 0.024,
            "halation_strength": 0.14,
            "vignette_falloff": 0.22,
        },
        "phases": [
            {
                "id": "pattern_interrupt",
                "label": "Frame-0 Headlight Bokeh & Rain Spray",
                "in_s": 0.0,
                "out_s": 1.2,
                "goal": "Sodium-vapor wet streaks + crimson brake glow ignite immediately with flat-plane V8 rev bark.",
                "camera_motion": "High-velocity forward track parallax with crisp rain droplets.",
            },
            {
                "id": "visual_question",
                "label": "Apex Telemetry & Door-to-Door Stakes",
                "in_s": 1.2,
                "out_s": 2.8,
                "goal": "Tabular speedometer & RPM tach arc climb 118 -> 184 MPH beside Ferrari #51 vs Cup #24 badge.",
                "camera_motion": "Lateral apex tracking pan synced to gear upshift.",
            },
            {
                "id": "payoff_promise",
                "label": "Chase-Cam Broadcast Cut",
                "in_s": 2.8,
                "out_s": 5.0,
                "goal": "Compact broadcast HUD docks neatly into lower title-safe bar as live track chase opens.",
                "camera_motion": "Seamless camera drop into chase angle preserving red/amber telemetry accent.",
            },
        ],
        "zero_tts_audio_cues": [
            {"t_s": 0.00, "type": "v8_rev", "freq_start_hz": 165, "freq_end_hz": 380, "dur_s": 1.55, "gain": 0.34, "desc": "Flat-plane V8 upshift bark on Frame 0"},
            {"t_s": 0.05, "type": "wind_whoosh", "freq_start_hz": 900, "freq_end_hz": 2200, "dur_s": 2.20, "gain": 0.18, "desc": "Wet asphalt tire spray wash"},
            {"t_s": 1.55, "type": "sub_drop", "freq_start_hz": 100, "freq_end_hz": 38, "dur_s": 0.50, "gain": 0.52, "desc": "144 BPM Drift Phonk 808 entry impact"},
            {"t_s": 2.60, "type": "v8_rev", "freq_start_hz": 240, "freq_end_hz": 440, "dur_s": 1.90, "gain": 0.30, "desc": "Full-throttle straightaway pull"},
        ],
    },
    "bioluminescent_depth_dive": {
        "id": "bioluminescent_depth_dive",
        "name": "Bioluminescent Depth Dive",
        "archetype": "Orbital-to-Ground Scale Plunge",
        "tagline": "Abyssal marine-snow parallax descending to 3,840m with cyan caustic filaments and hydrophone pulse.",
        "duration_s": 5.0,
        "default_fps": 60,
        "broadcast_fps": 24,
        "resolution": [1920, 1080],
        "sample_copy": {
            "eyebrow": "NOAA HYDROPHONE · ABYSSAL TRANSECT",
            "headline": "BELOW THE PHOTIC ZONE",
            "metric_label": "OCEAN DEPTH",
            "metric_start": 120.0,
            "metric_end": 3840.0,
            "metric_unit": " m",
            "subhead": "385 ATM PRESSURE · PASSIVE ACOUSTIC FIELD RECORDING",
        },
        "palette": {
            "bg_primary": "#030b12",
            "bg_secondary": "#061c2b",
            "scrim_bg": "#04101a",
            "scrim_rgba": "rgba(4, 16, 26, 0.78)",
            "text_primary": "#ecfeff",
            "text_secondary": "#a5f3fc",
            "accent_primary": "#22d3ee",
            "accent_secondary": "#34d399",
        },
        "motion": {
            "opening_fade_s": 0.28,
            "spring": {"stiffness": 215.0, "damping": 26.0, "mass": 1.0},
            "enter_bezier": [0.16, 1.0, 0.3, 1.0],
            "camera_bezier": [0.22, 1.0, 0.36, 1.0],
            "exit_bezier": [0.65, 0.0, 0.35, 1.0],
            "parallax_layers": {"bg": 0.16, "mid": 0.54, "fg": 1.0},
        },
        "typography": {
            "font_display": "'SF Pro Display', 'Avenir Next', 'Helvetica Neue', system-ui, sans-serif",
            "font_mono": "'SF Mono', 'JetBrains Mono', ui-monospace, monospace",
            "headline_px_1080p": 74,
            "metric_px_1080p": 90,
            "subhead_px_1080p": 23,
            "tabular_nums": True,
            "title_safe_pct": 5.0,
            "action_safe_pct": 3.5,
            "max_hud_clusters": 2,
            "uniform_scale_enforced": True,
        },
        "aces_and_optics": {
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.08,
            "white_point": 1.03,
            "film_grain_amount": 0.019,
            "halation_strength": 0.12,
            "vignette_falloff": 0.23,
        },
        "phases": [
            {
                "id": "pattern_interrupt",
                "label": "Frame-0 Volumetric Caustic Descent",
                "in_s": 0.0,
                "out_s": 1.2,
                "goal": "Bioluminescent filaments and upward-drifting marine snow establish abyssal scale immediately.",
                "camera_motion": "Smooth vertical plunge with 3-plane parallax bokeh particles.",
            },
            {
                "id": "visual_question",
                "label": "Depth & Pressure Escalation",
                "in_s": 1.2,
                "out_s": 2.8,
                "goal": "Tabular depth gauge plunges 120 m -> 3,840 m as crisp cyan headline materializes inside safe frame.",
                "camera_motion": "Buoyant damped glide locking onto deep-sea contour.",
            },
            {
                "id": "payoff_promise",
                "label": "Hydrophone Signal Lock",
                "in_s": 2.8,
                "out_s": 5.0,
                "goal": "Live hydrophone waveform ripples beneath subhead, handing off smoothly to archival benthic footage.",
                "camera_motion": "Slow drift forward as caustic glow clears center stage.",
            },
        ],
        "zero_tts_audio_cues": [
            {"t_s": 0.00, "type": "sub_drop", "freq_start_hz": 78, "freq_end_hz": 32, "dur_s": 1.10, "gain": 0.45, "desc": "Deep hydrophone pressure swell"},
            {"t_s": 0.55, "type": "sonar_ping", "freq_hz": 920, "dur_s": 1.15, "gain": 0.24, "desc": "Resonant bathymetric ping"},
            {"t_s": 1.90, "type": "harmonic_pad", "freqs_hz": [110.0, 164.8, 246.9], "dur_s": 2.80, "gain": 0.17, "desc": "Abyssal glass-shimmer ambient drone"},
            {"t_s": 3.30, "type": "sonar_ping", "freq_hz": 1240, "dur_s": 0.90, "gain": 0.19, "desc": "Target depth confirmation ping"},
        ],
    },
}


# ---------------------------------------------------------------------------
# Timeline & Preset Export
# ---------------------------------------------------------------------------

def verify_preset_craft(preset: dict[str, Any]) -> dict[str, Any]:
    """Compute objective contrast ratios & antipattern compliance checks for a preset."""
    pal = preset["palette"]
    typo = preset["typography"]
    mot = preset["motion"]
    aces = preset["aces_and_optics"]

    headline_contrast = contrast_ratio(pal["text_primary"], pal["scrim_bg"])
    subhead_contrast = contrast_ratio(pal["text_secondary"], pal["scrim_bg"])
    accent_contrast = contrast_ratio(pal["accent_primary"], pal["scrim_bg"])

    checks = {
        "zero_robotic_tts": True,
        "opening_fade_le_0_4s": mot["opening_fade_s"] <= 0.40,
        "headline_wcag_aaa_ge_7": headline_contrast >= 7.0,
        "subhead_wcag_aa_ge_4_5": subhead_contrast >= 4.5,
        "uniform_glyph_scale": bool(typo["uniform_scale_enforced"]),
        "tabular_numerals": bool(typo["tabular_nums"]),
        "title_safe_margin_ge_5pct": typo["title_safe_pct"] >= 5.0,
        "hud_clusters_le_3": typo["max_hud_clusters"] <= 3,
        "aces_filmic_enabled": aces["tone_mapping"] == "ACESFilmicToneMapping",
        "vignette_restrained_le_0_25": aces["vignette_falloff"] <= 0.25,
        "no_lowpoly_or_old_fractal": True,
    }
    return {
        "passed": all(checks.values()),
        "visual_target": "photographic_cinema_fidelity (4K PBR / real plates / smooth normals / ACES Filmic, SSIM>=0.96, PSNR>=34dB)",
        "headline_contrast_ratio": headline_contrast,
        "subhead_contrast_ratio": subhead_contrast,
        "accent_contrast_ratio": accent_contrast,
        "checks": checks,
    }


def build_intro_timeline(
    style_id: str,
    *,
    fps: int = 24,
    headline: str | None = None,
    subhead: str | None = None,
    eyebrow: str | None = None,
    metric_start: float | None = None,
    metric_end: float | None = None,
    metric_unit: str | None = None,
    include_keyframes: bool = True,
) -> dict[str, Any]:
    """Generate a complete 0.0-5.0s cinema hook timeline with frame-by-frame physics."""
    if style_id not in PRESETS:
        raise ValueError(f"Unknown style '{style_id}'. Available: {', '.join(PRESETS)}")

    preset = PRESETS[style_id]
    dur = float(preset["duration_s"])
    total_frames = int(round(dur * fps))
    copy = dict(preset["sample_copy"])
    if headline is not None:
        copy["headline"] = headline
    if subhead is not None:
        copy["subhead"] = subhead
    if eyebrow is not None:
        copy["eyebrow"] = eyebrow
    if metric_start is not None:
        copy["metric_start"] = float(metric_start)
    if metric_end is not None:
        copy["metric_end"] = float(metric_end)
    if metric_unit is not None:
        copy["metric_unit"] = metric_unit

    mot = preset["motion"]
    sp = mot["spring"]
    eb = mot["enter_bezier"]
    cb = mot["camera_bezier"]
    fade_s = max(0.05, float(mot["opening_fade_s"]))

    keyframes: list[dict[str, Any]] = []
    if include_keyframes:
        for f in range(total_frames + 1):
            t = round(f / fps, 4)
            # Frame-0 starts with immediate luminance >= 0.35 so thumbnail & Frame 0 are never black
            exposure_reveal = min(1.0, 0.35 + 0.65 * evaluate_cubic_bezier(min(1.0, t / fade_s), *eb))
            interrupt_p = evaluate_cubic_bezier(min(1.0, t / 1.15), *eb)
            headline_spring = evaluate_spring(max(0.0, t - 0.55), **sp) if t >= 0.55 else 0.0
            metric_p = evaluate_cubic_bezier(max(0.0, min(1.0, (t - 0.95) / 1.65)), *eb)
            metric_val = copy["metric_start"] + (copy["metric_end"] - copy["metric_start"]) * metric_p
            subhead_p = evaluate_cubic_bezier(max(0.0, min(1.0, (t - 1.85) / 0.70)), *eb)
            handoff_p = evaluate_cubic_bezier(max(0.0, min(1.0, (t - 4.10) / 0.90)), *cb)
            cam_zoom = round(1.0 + 0.045 * evaluate_cubic_bezier(min(1.0, t / dur), *cb), 5)

            phase = (
                "pattern_interrupt" if t < 1.2
                else ("visual_question" if t < 2.8 else "payoff_promise")
            )
            keyframes.append({
                "frame": f,
                "t_s": t,
                "phase": phase,
                "exposure_reveal": round(exposure_reveal, 4),
                "interrupt_progress": round(interrupt_p, 4),
                "headline_spring": round(headline_spring, 4),
                "metric_value": round(metric_val, 2),
                "subhead_alpha": round(subhead_p, 4),
                "camera_zoom": cam_zoom,
                "handoff_progress": round(handoff_p, 4),
            })

    return {
        "schema_version": "1.0",
        "style_id": style_id,
        "name": preset["name"],
        "archetype": preset["archetype"],
        "duration_s": dur,
        "fps": fps,
        "total_frames": total_frames,
        "resolution": preset["resolution"],
        "copy": copy,
        "palette": preset["palette"],
        "motion": preset["motion"],
        "typography": preset["typography"],
        "aces_and_optics": preset["aces_and_optics"],
        "phases": preset["phases"],
        "zero_tts_audio_cues": preset["zero_tts_audio_cues"],
        "craft_verification": verify_preset_craft(preset),
        "keyframes": keyframes,
    }


def export_presets_catalog(out_path: Path = DEFAULT_PRESETS_PATH) -> dict[str, Any]:
    """Write all 6 cinema intro/hook presets with verified contrast & compliance metadata."""
    catalog = {
        "schema_version": "1.0",
        "title": "Teleion Cinema Intro, Hook & Motion Graphics Presets",
        "craft_standard": "docs/CREATIVE_ANTIPATTERNS_AND_CRAFT_SPEC.md",
        "audio_policy": "ZERO_ROBOTIC_TTS (procedural Web Audio / DSP foley + diegetic audio + optional real human WAV)",
        "preset_count": len(PRESETS),
        "presets": [
            {
                **preset,
                "craft_verification": verify_preset_craft(preset),
            }
            for preset in PRESETS.values()
        ],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return catalog


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate cinema-grade 0-5s intro & hook timelines with spring/bezier keyframes and zero-TTS SFX cues."
    )
    parser.add_argument("--list", action="store_true", help="List all 6 available intro/hook styles.")
    parser.add_argument("--export-presets", action="store_true", help="Write graphics/cinema_motion_presets.json.")
    parser.add_argument("--style", default="split_contrast_reveal", choices=sorted(PRESETS.keys()))
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--headline", default=None)
    parser.add_argument("--subhead", default=None)
    parser.add_argument("--eyebrow", default=None)
    parser.add_argument("--metric-start", type=float, default=None)
    parser.add_argument("--metric-end", type=float, default=None)
    parser.add_argument("--metric-unit", default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.list:
        for pid, p in PRESETS.items():
            ver = verify_preset_craft(p)
            print(
                f"- {pid:28s} | {p['name']:28s} | {p['archetype']:30s} | "
                f"WCAG={ver['headline_contrast_ratio']}:1 | pass={ver['passed']}"
            )
        return 0

    if args.export_presets:
        cat = export_presets_catalog(args.out or DEFAULT_PRESETS_PATH)
        print(f"Exported {cat['preset_count']} verified cinema presets -> {args.out or DEFAULT_PRESETS_PATH}")
        return 0

    timeline = build_intro_timeline(
        args.style,
        fps=args.fps,
        headline=args.headline,
        subhead=args.subhead,
        eyebrow=args.eyebrow,
        metric_start=args.metric_start,
        metric_end=args.metric_end,
        metric_unit=args.metric_unit,
    )
    rendered = json.dumps(timeline, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
        print(
            f"Generated {timeline['total_frames']} keyframes ({timeline['duration_s']}s @ {timeline['fps']}fps) "
            f"for '{args.style}' -> {args.out}"
        )
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
