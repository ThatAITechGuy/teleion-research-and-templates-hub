#!/usr/bin/env python3
"""
Teleion Variation Factory — Combinatorial Visual/Look Variation Engine.

Provides:
  - 24 curated visual & material presets spanning PBR luxury, cyber/emissive,
    non-photoreal stylized ink/print, scientific/forensic, and analog cinema.
  - 11 independent combinatorial axes (`hair`, `face`, `body`, `clothing`,
    `accessories`, `background`, `lighting_rig`, `lens_optics`, `post_grade`,
    `edge_filter`, `physics_elasticity`) yielding 24^11 (>1.5e15) base recipes.
  - Dynamic Layer-Between-Layer (LBL) scene/effect stack supporting
    `insert_between`, `insert_sublayer`, `remove_layer`, and `reorder`.
  - Deterministic Latin-Hypercube / Orthogonal sampler (`sample_variations`),
    Recipe Crossbreeder (`crossbreed`), and Targeted Mutator (`mutate`).
  - Zero external dependencies (Python standard library only) and deterministic
    JSON serialization for offline WebGL2 studio round-tripping.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"

AXES: tuple[str, ...] = (
    "hair",
    "face",
    "body",
    "clothing",
    "accessories",
    "background",
    "lighting_rig",
    "lens_optics",
    "post_grade",
    "edge_filter",
    "physics_elasticity",
)

SURFACE_AXES: tuple[str, ...] = (
    "hair",
    "face",
    "body",
    "clothing",
    "accessories",
    "background",
)

MID_LAYER_CATALOG: dict[str, dict[str, Any]] = {
    "bloom": {
        "name": "Selective Specular Bloom",
        "kind": "bloom",
        "blend_mode": "add",
        "default_opacity": 0.65,
        "params": {"threshold": 0.62, "radius": 1.35, "intensity": 0.85},
    },
    "chromatic_aberration": {
        "name": "Radial Chromatic Aberration",
        "kind": "chromatic_aberration",
        "blend_mode": "screen",
        "default_opacity": 0.55,
        "params": {"offset_px": 2.4, "radial_falloff": 1.25},
    },
    "cel_outline": {
        "name": "Inverted-Hull Cel Ink Outline",
        "kind": "cel_outline",
        "blend_mode": "normal",
        "default_opacity": 0.90,
        "params": {"thickness": 0.024, "color": "#0d1018"},
    },
    "subsurface_scatter": {
        "name": "Dermal Subsurface Scatter",
        "kind": "subsurface_scatter",
        "blend_mode": "screen",
        "default_opacity": 0.60,
        "params": {"scatter_color": "#ff6a4d", "strength": 0.55, "wrap": 0.65},
    },
    "film_grain": {
        "name": "35mm Photochemical Film Grain",
        "kind": "film_grain",
        "blend_mode": "overlay",
        "default_opacity": 0.42,
        "params": {"amount": 0.14, "size": 1.2, "monochrome": False},
    },
    "elastic_jiggle": {
        "name": "Secondary Spring-Damped Elasticity",
        "kind": "elastic_jiggle",
        "blend_mode": "deform",
        "default_opacity": 0.75,
        "params": {"amplitude": 0.08, "frequency": 3.4, "damping": 0.28},
    },
    "depth_fog": {
        "name": "Volumetric Atmospheric Depth Fog",
        "kind": "depth_fog",
        "blend_mode": "normal",
        "default_opacity": 0.55,
        "params": {"density": 0.045, "color": "#1a2540"},
    },
}


def _preset(
    pid: str,
    name: str,
    category: str,
    description: str,
    palette: list[str],
    *,
    base_color: str,
    emissive_color: str = "#000000",
    emissive_intensity: float = 0.0,
    metalness: float = 0.25,
    roughness: float = 0.42,
    clearcoat: float = 0.2,
    clearcoat_roughness: float = 0.18,
    iridescence: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.48,
    subsurface: float = 0.0,
    wireframe: bool = False,
    shader_mode: str = "pbr",
    rim_color: str = "#7dd3fc",
    rim_power: float = 2.6,
    fresnel_strength: float = 0.35,
    sheen: float = 0.15,
    key_color: str = "#fff4e6",
    key_intensity: float = 2.4,
    fill_color: str = "#93c5fd",
    fill_intensity: float = 0.85,
    rim_light_color: str = "#38bdf8",
    rim_light_intensity: float = 1.4,
    ambient_color: str = "#334155",
    ambient_intensity: float = 0.55,
    bg_top: str = "#0f172a",
    bg_bottom: str = "#1e293b",
    fog_color: str = "#0f172a",
    fog_density: float = 0.022,
    fov: float = 42.0,
    bloom_strength: float = 0.35,
    bloom_threshold: float = 0.68,
    chromatic_aberration: float = 0.08,
    vignette: float = 0.28,
    dof_blur: float = 0.05,
    exposure: float = 1.08,
    contrast: float = 1.06,
    saturation: float = 1.08,
    temperature: float = 0.0,
    grain: float = 0.04,
    scanlines: float = 0.0,
    halftone_scale: float = 0.0,
    edge_mode: str = "none",
    edge_thickness: float = 0.0,
    edge_color: str = "#0f172a",
    edge_strength: float = 0.0,
    stiffness: float = 0.65,
    damping: float = 0.35,
    amplitude: float = 0.035,
    frequency: float = 2.6,
    wind_sway: float = 0.22,
) -> dict[str, Any]:
    return {
        "id": pid,
        "name": name,
        "category": category,
        "description": description,
        "palette": palette,
        "material": {
            "base_color": base_color,
            "emissive_color": emissive_color,
            "emissive_intensity": emissive_intensity,
            "metalness": metalness,
            "roughness": roughness,
            "clearcoat": clearcoat,
            "clearcoat_roughness": clearcoat_roughness,
            "iridescence": iridescence,
            "transmission": transmission,
            "ior": ior,
            "subsurface": subsurface,
            "wireframe": wireframe,
            "shader_mode": shader_mode,
            "rim_color": rim_color,
            "rim_power": rim_power,
            "fresnel_strength": fresnel_strength,
            "sheen": sheen,
        },
        "lighting_rig": {
            "key_color": key_color,
            "key_intensity": key_intensity,
            "fill_color": fill_color,
            "fill_intensity": fill_intensity,
            "rim_color": rim_light_color,
            "rim_intensity": rim_light_intensity,
            "ambient_color": ambient_color,
            "ambient_intensity": ambient_intensity,
            "bg_top": bg_top,
            "bg_bottom": bg_bottom,
            "fog_color": fog_color,
            "fog_density": fog_density,
        },
        "lens_optics": {
            "fov": fov,
            "bloom_strength": bloom_strength,
            "bloom_threshold": bloom_threshold,
            "chromatic_aberration": chromatic_aberration,
            "vignette": vignette,
            "dof_blur": dof_blur,
        },
        "post_grade": {
            "exposure": exposure,
            "contrast": contrast,
            "saturation": saturation,
            "temperature": temperature,
            "grain": grain,
            "scanlines": scanlines,
            "halftone_scale": halftone_scale,
        },
        "edge_filter": {
            "mode": edge_mode,
            "thickness": edge_thickness,
            "color": edge_color,
            "strength": edge_strength,
        },
        "physics_elasticity": {
            "stiffness": stiffness,
            "damping": damping,
            "amplitude": amplitude,
            "frequency": frequency,
            "wind_sway": wind_sway,
        },
    }


VISUAL_PRESETS: tuple[dict[str, Any], ...] = (
    _preset(
        "cyber_neon", "Cyber Neon", "neon_emissive",
        "Electric cyan-magenta dual-rim club lighting with lacquered synth-polymer sheen.",
        ["#090d1a", "#00f0ff", "#ff1f8f", "#7c3aed"],
        base_color="#1d2746", emissive_color="#00e5ff", emissive_intensity=0.58,
        metalness=0.68, roughness=0.22, clearcoat=0.95, iridescence=0.45,
        rim_color="#ff2a9d", rim_power=2.1, fresnel_strength=0.88,
        key_color="#38f2ff", key_intensity=2.7, fill_color="#ff2a9d", fill_intensity=1.6,
        rim_light_color="#a855f7", rim_light_intensity=2.8, ambient_color="#121836", ambient_intensity=0.48,
        bg_top="#050816", bg_bottom="#1a0b2e", fog_color="#120b29", fog_density=0.032,
        bloom_strength=0.82, chromatic_aberration=0.32, vignette=0.38,
        exposure=1.18, contrast=1.22, saturation=1.35, grain=0.04,
        edge_mode="neon_rim", edge_thickness=0.014, edge_color="#00f0ff", edge_strength=0.72,
        amplitude=0.055, frequency=3.6, wind_sway=0.35,
    ),
    _preset(
        "bioluminescent_deep", "Bioluminescent Deep", "neon_emissive",
        "Abyssal teal-aquamarine phosphorescence with translucent organic membrane glow.",
        ["#020c14", "#00f5d4", "#0ea5e9", "#6366f1"],
        base_color="#0b3847", emissive_color="#00f5d4", emissive_intensity=0.68,
        metalness=0.18, roughness=0.28, clearcoat=0.82, subsurface=0.72,
        rim_color="#38f9d7", rim_power=2.4, fresnel_strength=0.92,
        key_color="#2dd4bf", key_intensity=2.1, fill_color="#1d4ed8", fill_intensity=1.35,
        rim_light_color="#5eead4", rim_light_intensity=2.5, ambient_color="#062230", ambient_intensity=0.52,
        bg_top="#01070d", bg_bottom="#062638", fog_color="#041926", fog_density=0.046,
        bloom_strength=0.88, chromatic_aberration=0.14, vignette=0.44,
        exposure=1.14, contrast=1.16, saturation=1.28, temperature=-0.22,
        edge_mode="neon_rim", edge_thickness=0.012, edge_color="#2dd4bf", edge_strength=0.55,
        stiffness=0.38, damping=0.22, amplitude=0.082, frequency=1.9, wind_sway=0.62,
    ),
    _preset(
        "porcelain_subsurface", "Porcelain Subsurface", "pbr_luxury",
        "Glazed kiln-fired bone porcelain with warm rose dermal subsurface scatter.",
        ["#f6efe9", "#e9d5c8", "#e08d79", "#3f3836"],
        base_color="#f2e6dc", emissive_color="#f59e8b", emissive_intensity=0.12,
        metalness=0.04, roughness=0.16, clearcoat=1.0, clearcoat_roughness=0.06,
        subsurface=0.92, rim_color="#ffd6c2", rim_power=2.8, fresnel_strength=0.45, sheen=0.4,
        key_color="#fff5eb", key_intensity=2.5, fill_color="#ffd6cc", fill_intensity=1.15,
        rim_light_color="#ffeedd", rim_light_intensity=1.6, ambient_color="#4b3f3d", ambient_intensity=0.72,
        bg_top="#1e1a1c", bg_bottom="#3a2f32", fog_color="#282022", fog_density=0.018,
        bloom_strength=0.36, chromatic_aberration=0.04, vignette=0.26,
        exposure=1.06, contrast=1.04, saturation=1.02, temperature=0.16,
        stiffness=0.88, damping=0.62, amplitude=0.015, frequency=2.0, wind_sway=0.08,
    ),
    _preset(
        "velvet_crimson", "Velvet Crimson", "pbr_luxury",
        "Deep theatrical couture ruby velvet with anisotropic grazing-angle sheen.",
        ["#1a050b", "#8b0a24", "#d91c42", "#f5c26b"],
        base_color="#8e0e28", emissive_color="#3b0510", emissive_intensity=0.14,
        metalness=0.08, roughness=0.78, clearcoat=0.05, subsurface=0.28,
        rim_color="#ff5c7c", rim_power=1.8, fresnel_strength=0.78, sheen=0.98,
        key_color="#ffe2c8", key_intensity=2.6, fill_color="#a31637", fill_intensity=1.05,
        rim_light_color="#fb7185", rim_light_intensity=2.1, ambient_color="#2a0c14", ambient_intensity=0.52,
        bg_top="#0f0408", bg_bottom="#2b0912", fog_color="#1d070d", fog_density=0.028,
        bloom_strength=0.38, chromatic_aberration=0.06, vignette=0.42,
        exposure=1.08, contrast=1.18, saturation=1.22, temperature=0.14, grain=0.05,
        stiffness=0.45, damping=0.42, amplitude=0.052, frequency=2.1, wind_sway=0.42,
    ),
    _preset(
        "iridescent_chrome", "Iridescent Chrome", "pbr_luxury",
        "Thin-film titanium oil-slick interference chrome shifting violet to teal.",
        ["#0f1221", "#cbd5e1", "#c084fc", "#22d3ee"],
        base_color="#d2dce8", emissive_color="#4f46e5", emissive_intensity=0.14,
        metalness=0.98, roughness=0.08, clearcoat=1.0, clearcoat_roughness=0.04,
        iridescence=1.0, ior=2.1, rim_color="#c084fc", rim_power=2.2, fresnel_strength=0.85,
        key_color="#f8fafc", key_intensity=3.0, fill_color="#c084fc", fill_intensity=1.45,
        rim_light_color="#22d3ee", rim_light_intensity=2.6, ambient_color="#29324a", ambient_intensity=0.68,
        bg_top="#090c18", bg_bottom="#1e1b3a", fog_color="#12142b", fog_density=0.020,
        bloom_strength=0.62, chromatic_aberration=0.22, vignette=0.25,
        exposure=1.16, contrast=1.18, saturation=1.25,
        stiffness=0.92, damping=0.65, amplitude=0.018, frequency=4.2, wind_sway=0.10,
    ),
    _preset(
        "thermal_forensic", "Thermal Forensic", "scientific_fx",
        "Long-wave FLIR radiometric false-color heatmap with hot-core isotherm bands.",
        ["#0b0438", "#6a00a8", "#e16462", "#f0f921"],
        base_color="#ff6b2b", emissive_color="#facc15", emissive_intensity=0.52,
        metalness=0.12, roughness=0.48, shader_mode="thermal",
        rim_color="#fef08a", rim_power=2.0, fresnel_strength=0.75,
        key_color="#fde047", key_intensity=2.4, fill_color="#7e22ce", fill_intensity=1.2,
        rim_light_color="#fb923c", rim_light_intensity=2.2, ambient_color="#1b0744", ambient_intensity=0.65,
        bg_top="#06021e", bg_bottom="#1e064a", fog_color="#0e032b", fog_density=0.030,
        bloom_strength=0.68, chromatic_aberration=0.12, vignette=0.35,
        exposure=1.12, contrast=1.28, saturation=1.40, scanlines=0.24, grain=0.06,
        edge_mode="neon_rim", edge_thickness=0.014, edge_color="#fde047", edge_strength=0.62,
        amplitude=0.030, frequency=3.0, wind_sway=0.18,
    ),
    _preset(
        "cel_shaded_anime_ink", "Cel-Shaded Anime Ink", "npr_stylized",
        "3-band quantized studio anime cel shading with crisp calligraphic ink contours.",
        ["#f8fafc", "#38bdf8", "#f43f5e", "#0f172a"],
        base_color="#56b8ff", emissive_color="#1e40af", emissive_intensity=0.10,
        metalness=0.05, roughness=0.65, clearcoat=0.0, shader_mode="cel",
        rim_color="#ffffff", rim_power=3.5, fresnel_strength=0.62,
        key_color="#ffffff", key_intensity=2.8, fill_color="#93c5fd", fill_intensity=0.9,
        rim_light_color="#f43f5e", rim_light_intensity=1.8, ambient_color="#334155", ambient_intensity=0.72,
        bg_top="#1e293b", bg_bottom="#3b4d6b", fog_color="#25344d", fog_density=0.014,
        bloom_strength=0.25, chromatic_aberration=0.04, vignette=0.16,
        exposure=1.08, contrast=1.22, saturation=1.32,
        edge_mode="ink_outline", edge_thickness=0.026, edge_color="#090d16", edge_strength=0.95,
        stiffness=0.55, damping=0.25, amplitude=0.065, frequency=3.2, wind_sway=0.45,
    ),
    _preset(
        "risograph_halftone", "Risograph Halftone", "npr_stylized",
        "Overprinted soy-ink Risograph duotone poster with screened halftone dot matrix.",
        ["#fbf4e4", "#ff4f5e", "#1d4ed8", "#111827"],
        base_color="#ff5a67", emissive_color="#4c1d95", emissive_intensity=0.08,
        metalness=0.04, roughness=0.84, shader_mode="risograph",
        rim_color="#fde047", rim_power=2.2, fresnel_strength=0.50,
        key_color="#fff7e6", key_intensity=2.5, fill_color="#2563eb", fill_intensity=1.25,
        rim_light_color="#fb7185", rim_light_intensity=1.7, ambient_color="#473c35", ambient_intensity=0.68,
        bg_top="#2b2126", bg_bottom="#473234", fog_color="#34262a", fog_density=0.016,
        bloom_strength=0.18, chromatic_aberration=0.20, vignette=0.22,
        exposure=1.06, contrast=1.26, saturation=1.24, grain=0.16, halftone_scale=5.5,
        edge_mode="halftone_dots", edge_thickness=0.020, edge_color="#1e1b4b", edge_strength=0.78,
        amplitude=0.032, frequency=2.4, wind_sway=0.20,
    ),
    _preset(
        "cyanotype_blueprint", "Cyanotype Blueprint", "npr_stylized",
        "Prussian-blue architectural cyanotype technical draft with crisp white drafting edges.",
        ["#08244a", "#124c8c", "#7dd3fc", "#f0f9ff"],
        base_color="#16569e", emissive_color="#0ea5e9", emissive_intensity=0.20,
        metalness=0.10, roughness=0.74, shader_mode="blueprint",
        rim_color="#e0f2fe", rim_power=1.9, fresnel_strength=0.86,
        key_color="#e0f2fe", key_intensity=2.2, fill_color="#0284c7", fill_intensity=1.25,
        rim_light_color="#f0f9ff", rim_light_intensity=2.4, ambient_color="#0c3261", ambient_intensity=0.75,
        bg_top="#061b3a", bg_bottom="#0d356b", fog_color="#09264f", fog_density=0.022,
        bloom_strength=0.28, chromatic_aberration=0.02, vignette=0.30,
        exposure=1.08, contrast=1.24, saturation=0.92, temperature=-0.35, grain=0.08,
        edge_mode="blueprint_grid", edge_thickness=0.020, edge_color="#e0f2fe", edge_strength=0.90,
        stiffness=0.95, damping=0.80, amplitude=0.008, frequency=1.5, wind_sway=0.05,
    ),
    _preset(
        "brutalist_concrete", "Brutalist Concrete", "pbr_luxury",
        "Board-formed raw architectural concrete sculpted by stark monolithic skylighting.",
        ["#27272a", "#52525b", "#a1a1aa", "#e4e4e7"],
        base_color="#7c8085", emissive_color="#000000", emissive_intensity=0.0,
        metalness=0.05, roughness=0.94, clearcoat=0.0,
        rim_color="#d4d4d8", rim_power=3.0, fresnel_strength=0.22,
        key_color="#f4f4f5", key_intensity=2.9, fill_color="#71717a", fill_intensity=0.75,
        rim_light_color="#e4e4e7", rim_light_intensity=1.25, ambient_color="#3f3f46", ambient_intensity=0.50,
        bg_top="#18181b", bg_bottom="#2e2f34", fog_color="#232429", fog_density=0.025,
        bloom_strength=0.12, chromatic_aberration=0.02, vignette=0.34,
        exposure=1.02, contrast=1.28, saturation=0.22, grain=0.14,
        stiffness=0.98, damping=0.90, amplitude=0.004, frequency=1.2, wind_sway=0.02,
    ),
    _preset(
        "liquid_mercury", "Liquid Mercury", "pbr_luxury",
        "Mirror-smooth zero-roughness molten chrome mercury with fluid elastic ripples.",
        ["#0f172a", "#94a3b8", "#e2e8f0", "#ffffff"],
        base_color="#e2e8f0", emissive_color="#334155", emissive_intensity=0.08,
        metalness=1.0, roughness=0.04, clearcoat=1.0, clearcoat_roughness=0.02,
        iridescence=0.22, rim_color="#f8fafc", rim_power=2.6, fresnel_strength=0.72,
        key_color="#ffffff", key_intensity=3.2, fill_color="#cbd5e1", fill_intensity=1.4,
        rim_light_color="#93c5fd", rim_light_intensity=2.2, ambient_color="#334155", ambient_intensity=0.72,
        bg_top="#0b101b", bg_bottom="#1e293b", fog_color="#131c2e", fog_density=0.018,
        bloom_strength=0.58, chromatic_aberration=0.10, vignette=0.24,
        exposure=1.18, contrast=1.20, saturation=0.45,
        stiffness=0.28, damping=0.18, amplitude=0.075, frequency=3.8, wind_sway=0.38,
    ),
    _preset(
        "hologram_scanline", "Hologram Scanline", "scientific_fx",
        "Translucent volumetric cyan-indigo interference projection with rolling scanlines.",
        ["#020617", "#06b6d4", "#38bdf8", "#818cf8"],
        base_color="#0ea5e9", emissive_color="#22d3ee", emissive_intensity=0.85,
        metalness=0.25, roughness=0.20, transmission=0.48, shader_mode="hologram",
        rim_color="#67e8f9", rim_power=1.6, fresnel_strength=1.0,
        key_color="#67e8f9", key_intensity=2.2, fill_color="#6366f1", fill_intensity=1.4,
        rim_light_color="#22d3ee", rim_light_intensity=2.9, ambient_color="#082f49", ambient_intensity=0.60,
        bg_top="#020617", bg_bottom="#082038", fog_color="#041526", fog_density=0.036,
        bloom_strength=0.85, chromatic_aberration=0.28, vignette=0.36,
        exposure=1.16, contrast=1.18, saturation=1.26, temperature=-0.28, scanlines=0.68,
        edge_mode="xray_fresnel", edge_thickness=0.016, edge_color="#67e8f9", edge_strength=0.82,
        amplitude=0.048, frequency=4.5, wind_sway=0.28,
    ),
    _preset(
        "golden_hour_film", "Golden Hour Film", "cinematic_film",
        "Sun-drenched amber 50mm anamorphic backlight with warm honey skin highlights.",
        ["#23140b", "#b45309", "#f59e0b", "#fef3c7"],
        base_color="#d98a4e", emissive_color="#78350f", emissive_intensity=0.10,
        metalness=0.16, roughness=0.38, clearcoat=0.35, subsurface=0.45,
        rim_color="#fde68a", rim_power=2.0, fresnel_strength=0.68,
        key_color="#ffb85c", key_intensity=3.1, fill_color="#d97706", fill_intensity=1.05,
        rim_light_color="#fef08a", rim_light_intensity=2.6, ambient_color="#452512", ambient_intensity=0.58,
        bg_top="#1c1218", bg_bottom="#592e1a", fog_color="#3d2116", fog_density=0.024,
        fov=38.0, bloom_strength=0.64, chromatic_aberration=0.10, vignette=0.32,
        exposure=1.12, contrast=1.12, saturation=1.18, temperature=0.38, grain=0.08,
        amplitude=0.042, frequency=2.0, wind_sway=0.46,
    ),
    _preset(
        "nocturne_rim", "Nocturne Rim", "cinematic_film",
        "Low-key cobalt moonlight studio chiaroscuro with razor-thin silver silhouette rim.",
        ["#030712", "#1e3a8a", "#60a5fa", "#e2e8f0"],
        base_color="#25344f", emissive_color="#0f172a", emissive_intensity=0.06,
        metalness=0.32, roughness=0.40, clearcoat=0.45,
        rim_color="#bfdbfe", rim_power=2.8, fresnel_strength=0.88,
        key_color="#93c5fd", key_intensity=1.85, fill_color="#1e3a8a", fill_intensity=0.65,
        rim_light_color="#e0f2fe", rim_light_intensity=3.0, ambient_color="#0b1326", ambient_intensity=0.34,
        bg_top="#02050d", bg_bottom="#0d1b36", fog_color="#071124", fog_density=0.032,
        bloom_strength=0.44, chromatic_aberration=0.06, vignette=0.52,
        exposure=1.04, contrast=1.30, saturation=0.88, temperature=-0.26, grain=0.07,
        edge_mode="neon_rim", edge_thickness=0.010, edge_color="#93c5fd", edge_strength=0.50,
        amplitude=0.030, frequency=2.2, wind_sway=0.30,
    ),
    _preset(
        "vaporwave_vhs", "Vaporwave VHS", "npr_stylized",
        "Nostalgic 1988 pastel pink-cyan CRT tracking tape with chroma bleed & scanlines.",
        ["#1a0b2e", "#ff71ce", "#01cdfe", "#b967ff"],
        base_color="#ff71ce", emissive_color="#b967ff", emissive_intensity=0.42,
        metalness=0.38, roughness=0.30, clearcoat=0.65, iridescence=0.55, shader_mode="vhs",
        rim_color="#01cdfe", rim_power=2.0, fresnel_strength=0.82,
        key_color="#ff9ce3", key_intensity=2.4, fill_color="#01cdfe", fill_intensity=1.45,
        rim_light_color="#b967ff", rim_light_intensity=2.3, ambient_color="#2d124d", ambient_intensity=0.62,
        bg_top="#16092b", bg_bottom="#4a154b", fog_color="#2a0f3b", fog_density=0.028,
        bloom_strength=0.72, chromatic_aberration=0.48, vignette=0.40,
        exposure=1.14, contrast=1.16, saturation=1.38, scanlines=0.56, grain=0.14,
        amplitude=0.048, frequency=2.8, wind_sway=0.36,
    ),
    _preset(
        "clay_sculpture", "Clay Sculpture", "pbr_luxury",
        "Matte warm terracotta atelier modeling clay showcasing pure sculptural form.",
        ["#2b1d18", "#9c5c44", "#c98367", "#eed2c5"],
        base_color="#c67d62", emissive_color="#000000", emissive_intensity=0.0,
        metalness=0.02, roughness=0.88, clearcoat=0.0, subsurface=0.18,
        rim_color="#f5d0c0", rim_power=2.8, fresnel_strength=0.25,
        key_color="#fff3e6", key_intensity=2.6, fill_color="#d6a58e", fill_intensity=0.95,
        rim_light_color="#ffe4cc", rim_light_intensity=1.35, ambient_color="#3d2c25", ambient_intensity=0.62,
        bg_top="#1d1816", bg_bottom="#362c27", fog_color="#28201d", fog_density=0.018,
        bloom_strength=0.14, chromatic_aberration=0.02, vignette=0.26,
        exposure=1.04, contrast=1.08, saturation=0.86, temperature=0.20, grain=0.06,
        stiffness=0.96, damping=0.85, amplitude=0.005, frequency=1.4, wind_sway=0.03,
    ),
    _preset(
        "wireframe_xray", "Wireframe X-Ray", "scientific_fx",
        "Diagnostic translucent Fresnel X-ray skeleton overlaid with crisp topology wireframe.",
        ["#020617", "#0f766e", "#22d3ee", "#ecfeff"],
        base_color="#0e7490", emissive_color="#38bdf8", emissive_intensity=0.62,
        metalness=0.20, roughness=0.25, wireframe=True, shader_mode="xray",
        rim_color="#ecfeff", rim_power=1.5, fresnel_strength=1.0,
        key_color="#a5f3fc", key_intensity=2.0, fill_color="#0284c7", fill_intensity=1.2,
        rim_light_color="#ecfeff", rim_light_intensity=2.6, ambient_color="#082f49", ambient_intensity=0.65,
        bg_top="#02050d", bg_bottom="#071c2c", fog_color="#04121e", fog_density=0.030,
        bloom_strength=0.66, chromatic_aberration=0.14, vignette=0.34,
        exposure=1.15, contrast=1.24, saturation=1.10, temperature=-0.30, scanlines=0.25,
        edge_mode="xray_fresnel", edge_thickness=0.015, edge_color="#a5f3fc", edge_strength=0.92,
        amplitude=0.026, frequency=3.4, wind_sway=0.14,
    ),
    _preset(
        "emerald_silk", "Emerald Silk", "pbr_luxury",
        "Luminous woven jewel-green couture silk with flowing elastic fold sheen.",
        ["#052016", "#047857", "#10b981", "#a7f3d0"],
        base_color="#0c8c62", emissive_color="#064e3b", emissive_intensity=0.12,
        metalness=0.28, roughness=0.32, clearcoat=0.55, iridescence=0.35, sheen=0.92,
        rim_color="#6ee7b7", rim_power=2.2, fresnel_strength=0.72,
        key_color="#f0fdf4", key_intensity=2.5, fill_color="#10b981", fill_intensity=1.1,
        rim_light_color="#a7f3d0", rim_light_intensity=2.0, ambient_color="#0b3626", ambient_intensity=0.58,
        bg_top="#04140e", bg_bottom="#0d3022", fog_color="#082017", fog_density=0.024,
        bloom_strength=0.40, chromatic_aberration=0.06, vignette=0.30,
        exposure=1.08, contrast=1.12, saturation=1.20,
        stiffness=0.34, damping=0.24, amplitude=0.072, frequency=2.6, wind_sway=0.65,
    ),
    _preset(
        "obsidian_gold", "Obsidian Gold", "pbr_luxury",
        "Volcanic mirror-black obsidian carved with brushed 24K molten gold filigree.",
        ["#08080a", "#1c1917", "#d97706", "#fde047"],
        base_color="#19181b", emissive_color="#b45309", emissive_intensity=0.22,
        metalness=0.92, roughness=0.14, clearcoat=1.0, clearcoat_roughness=0.05,
        rim_color="#facc15", rim_power=2.2, fresnel_strength=0.86,
        key_color="#fef08a", key_intensity=3.0, fill_color="#b45309", fill_intensity=1.1,
        rim_light_color="#f59e0b", rim_light_intensity=2.8, ambient_color="#1c1917", ambient_intensity=0.44,
        bg_top="#050507", bg_bottom="#1a140b", fog_color="#100c08", fog_density=0.024,
        bloom_strength=0.60, chromatic_aberration=0.08, vignette=0.40,
        exposure=1.14, contrast=1.26, saturation=1.16, temperature=0.18,
        stiffness=0.94, damping=0.72, amplitude=0.014, frequency=2.8, wind_sway=0.08,
    ),
    _preset(
        "arctic_frosted_glass", "Arctic Frosted Glass", "pbr_luxury",
        "Refractive glacial ice-glass with micro-frosted clearcoat and polar cyan scatter.",
        ["#0b1b2b", "#bae6fd", "#e0f2fe", "#ffffff"],
        base_color="#cbeeff", emissive_color="#38bdf8", emissive_intensity=0.16,
        metalness=0.08, roughness=0.20, clearcoat=1.0, clearcoat_roughness=0.18,
        transmission=0.62, ior=1.33, subsurface=0.42,
        rim_color="#ffffff", rim_power=2.0, fresnel_strength=0.85,
        key_color="#f0f9ff", key_intensity=2.8, fill_color="#7dd3fc", fill_intensity=1.35,
        rim_light_color="#ffffff", rim_light_intensity=2.4, ambient_color="#1e3a5f", ambient_intensity=0.75,
        bg_top="#081829", bg_bottom="#1e4266", fog_color="#122d4a", fog_density=0.030,
        bloom_strength=0.52, chromatic_aberration=0.16, vignette=0.22,
        exposure=1.14, contrast=1.10, saturation=1.08, temperature=-0.32,
        stiffness=0.90, damping=0.70, amplitude=0.012, frequency=3.0, wind_sway=0.16,
    ),
    _preset(
        "solar_flare", "Solar Flare", "neon_emissive",
        "Incandescent coronal plasma orange-white radiance with fierce thermal corona rim.",
        ["#1c0602", "#dc2626", "#f97316", "#fef08a"],
        base_color="#ea580c", emissive_color="#f97316", emissive_intensity=0.78,
        metalness=0.35, roughness=0.28, clearcoat=0.60, subsurface=0.65,
        rim_color="#fef08a", rim_power=1.7, fresnel_strength=0.95,
        key_color="#fef08a", key_intensity=3.4, fill_color="#ef4444", fill_intensity=1.6,
        rim_light_color="#fb923c", rim_light_intensity=3.0, ambient_color="#431407", ambient_intensity=0.55,
        bg_top="#120402", bg_bottom="#451006", fog_color="#2a0904", fog_density=0.032,
        bloom_strength=0.92, chromatic_aberration=0.20, vignette=0.36,
        exposure=1.22, contrast=1.24, saturation=1.34, temperature=0.45,
        edge_mode="neon_rim", edge_thickness=0.015, edge_color="#fef08a", edge_strength=0.70,
        amplitude=0.060, frequency=4.1, wind_sway=0.48,
    ),
    _preset(
        "emerald_rain", "Emerald Rain", "cinematic_film",
        "Wet midnight neo-Tokyo jade reflection sheen with cool phosphor rain mist.",
        ["#03120e", "#065f46", "#34d399", "#a7f3d0"],
        base_color="#114b3c", emissive_color="#10b981", emissive_intensity=0.32,
        metalness=0.52, roughness=0.14, clearcoat=1.0, clearcoat_roughness=0.05,
        rim_color="#34d399", rim_power=2.2, fresnel_strength=0.84,
        key_color="#6ee7b7", key_intensity=2.4, fill_color="#0f766e", fill_intensity=1.2,
        rim_light_color="#34d399", rim_light_intensity=2.5, ambient_color="#07261e", ambient_intensity=0.50,
        bg_top="#020b09", bg_bottom="#092921", fog_color="#061d17", fog_density=0.042,
        bloom_strength=0.64, chromatic_aberration=0.16, vignette=0.42,
        exposure=1.12, contrast=1.20, saturation=1.18, temperature=-0.16, grain=0.08,
        amplitude=0.054, frequency=3.3, wind_sway=0.58,
    ),
    _preset(
        "studio_softbox", "Studio Softbox", "cinematic_film",
        "Neutral D65 commercial fashion cyclorama with balanced overhead softbox wraps.",
        ["#1f242d", "#64748b", "#cbd5e1", "#f8fafc"],
        base_color="#cbd5e1", emissive_color="#000000", emissive_intensity=0.0,
        metalness=0.14, roughness=0.42, clearcoat=0.25, subsurface=0.24,
        rim_color="#f8fafc", rim_power=3.0, fresnel_strength=0.32,
        key_color="#ffffff", key_intensity=2.6, fill_color="#e2e8f0", fill_intensity=1.45,
        rim_light_color="#f1f5f9", rim_light_intensity=1.6, ambient_color="#475569", ambient_intensity=0.82,
        bg_top="#1c222d", bg_bottom="#364152", fog_color="#27303f", fog_density=0.012,
        fov=40.0, bloom_strength=0.22, chromatic_aberration=0.01, vignette=0.18,
        exposure=1.06, contrast=1.04, saturation=1.00, grain=0.02,
        amplitude=0.024, frequency=2.2, wind_sway=0.15,
    ),
    _preset(
        "analog_kodak_2383", "Analog Kodak 2383", "cinematic_film",
        "Classic 35mm print-film teal shadows, warm amber highlights & fine silver halide grain.",
        ["#0c1e26", "#23535c", "#d98c4a", "#f5e3c8"],
        base_color="#c98e63", emissive_color="#1d3b42", emissive_intensity=0.06,
        metalness=0.12, roughness=0.46, clearcoat=0.20, subsurface=0.38,
        rim_color="#f5d0a9", rim_power=2.4, fresnel_strength=0.48,
        key_color="#ffd7a8", key_intensity=2.7, fill_color="#2a6875", fill_intensity=1.15,
        rim_light_color="#fcd39d", rim_light_intensity=1.9, ambient_color="#163038", ambient_intensity=0.58,
        bg_top="#0a1a21", bg_bottom="#213c44", fog_color="#132a32", fog_density=0.024,
        fov=36.0, bloom_strength=0.38, chromatic_aberration=0.09, vignette=0.36,
        exposure=1.06, contrast=1.22, saturation=1.10, temperature=0.14, grain=0.13,
        amplitude=0.036, frequency=2.1, wind_sway=0.28,
    ),
)

PRESET_BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in VISUAL_PRESETS}
PRESET_BY_NAME: dict[str, dict[str, Any]] = {p["name"].lower(): p for p in VISUAL_PRESETS}


def resolve_preset(name_or_id: str) -> dict[str, Any]:
    """Lookup any of the 24 visual presets by slug id or human display name."""
    key = name_or_id.strip()
    if key in PRESET_BY_ID:
        return PRESET_BY_ID[key]
    low = key.lower()
    if low in PRESET_BY_NAME:
        return PRESET_BY_NAME[low]
    slug = low.replace("-", "_").replace(" ", "_")
    if slug in PRESET_BY_ID:
        return PRESET_BY_ID[slug]
    raise KeyError(f"Unknown visual preset: {name_or_id!r}")


# ---------------------------------------------------------------------------
# Layer-Between-Layer Dynamic Stack
# ---------------------------------------------------------------------------

@dataclass
class LayerNode:
    id: str
    name: str
    kind: str
    enabled: bool = True
    opacity: float = 1.0
    blend_mode: str = "normal"
    params: dict[str, Any] = field(default_factory=dict)
    sublayers: list["LayerNode"] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "enabled": bool(self.enabled),
            "opacity": round(float(self.opacity), 4),
            "blend_mode": self.blend_mode,
            "params": copy.deepcopy(self.params),
            "sublayers": [s.to_dict() for s in self.sublayers],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LayerNode":
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            kind=str(data["kind"]),
            enabled=bool(data.get("enabled", True)),
            opacity=float(data.get("opacity", 1.0)),
            blend_mode=str(data.get("blend_mode", "normal")),
            params=copy.deepcopy(data.get("params", {})),
            sublayers=[cls.from_dict(s) for s in data.get("sublayers", [])],
        )


def default_layer_stack() -> "LayerStack":
    return LayerStack([
        LayerNode("layer_background", "L0: Studio Cyclorama & Sky", "background"),
        LayerNode("layer_body", "L1: Sculpted Body & Form", "body"),
        LayerNode("layer_face", "L2: Facial Sculpt & Subskin", "face"),
        LayerNode("layer_clothing", "L3: Wardrobe & Fabric Drape", "clothing"),
        LayerNode("layer_hair", "L4: Hair Strands & Motion", "hair"),
        LayerNode("layer_accessories", "L5: Jewelry, Halo & Accents", "accessories"),
    ])


class LayerStack:
    """Radically flexible Layer-Between-Layer ordered stack with arbitrary sublayers."""

    def __init__(self, layers: list[LayerNode] | None = None):
        self.layers: list[LayerNode] = list(layers) if layers is not None else []

    def _find_top_index(self, layer_id: str) -> int:
        for idx, node in enumerate(self.layers):
            if node.id == layer_id:
                return idx
        raise KeyError(f"Top-level layer not found: {layer_id!r}")

    def find_node(self, layer_id: str) -> LayerNode | None:
        def _walk(nodes: list[LayerNode]) -> LayerNode | None:
            for n in nodes:
                if n.id == layer_id:
                    return n
                hit = _walk(n.sublayers)
                if hit is not None:
                    return hit
            return None
        return _walk(self.layers)

    def _assert_unique_id(self, layer_id: str) -> None:
        if self.find_node(layer_id) is not None:
            raise ValueError(f"Duplicate layer id: {layer_id!r}")

    def insert_between(self, layer: LayerNode, after_id: str, before_id: str) -> int:
        """Insert `layer` strictly between `after_id` and `before_id` in top-level order."""
        self._assert_unique_id(layer.id)
        idx_after = self._find_top_index(after_id)
        idx_before = self._find_top_index(before_id)
        if idx_after >= idx_before:
            raise ValueError(
                f"Invalid layer bracket: {after_id!r} (idx={idx_after}) must precede {before_id!r} (idx={idx_before})"
            )
        insert_pos = idx_after + 1
        self.layers.insert(insert_pos, layer)
        return insert_pos

    def insert_sublayer(self, parent_id: str, sublayer: LayerNode, index: int | None = None) -> LayerNode:
        """Attach a nested sublayer inside any existing layer or sublayer."""
        self._assert_unique_id(sublayer.id)
        parent = self.find_node(parent_id)
        if parent is None:
            raise KeyError(f"Parent layer not found: {parent_id!r}")
        if index is None:
            parent.sublayers.append(sublayer)
        else:
            clamped = max(0, min(len(parent.sublayers), int(index)))
            parent.sublayers.insert(clamped, sublayer)
        return sublayer

    def remove_layer(self, layer_id: str) -> LayerNode:
        """Remove and return a layer or nested sublayer by id."""
        def _pop(nodes: list[LayerNode]) -> LayerNode | None:
            for idx, node in enumerate(nodes):
                if node.id == layer_id:
                    return nodes.pop(idx)
                hit = _pop(node.sublayers)
                if hit is not None:
                    return hit
            return None

        removed = _pop(self.layers)
        if removed is None:
            raise KeyError(f"Layer not found: {layer_id!r}")
        return removed

    def reorder(self, layer_id: str, new_index: int) -> int:
        """Move a top-level layer to `new_index` (clamped to valid bounds)."""
        old_idx = self._find_top_index(layer_id)
        node = self.layers.pop(old_idx)
        target = max(0, min(len(self.layers), int(new_index)))
        self.layers.insert(target, node)
        return target

    def flatten_render_order(self, include_disabled: bool = False) -> list[dict[str, Any]]:
        """Return deterministic depth-first render pass order."""
        order: list[dict[str, Any]] = []

        def _visit(nodes: list[LayerNode], depth: int, parent_id: str | None) -> None:
            for n in nodes:
                if not include_disabled and not n.enabled:
                    continue
                order.append({
                    "id": n.id,
                    "name": n.name,
                    "kind": n.kind,
                    "depth": depth,
                    "parent_id": parent_id,
                    "opacity": round(float(n.opacity), 4),
                    "blend_mode": n.blend_mode,
                    "params": copy.deepcopy(n.params),
                })
                _visit(n.sublayers, depth + 1, n.id)

        _visit(self.layers, 0, None)
        return order

    def to_dict(self) -> list[dict[str, Any]]:
        return [layer.to_dict() for layer in self.layers]

    @classmethod
    def from_dict(cls, items: list[dict[str, Any]]) -> "LayerStack":
        return cls([LayerNode.from_dict(x) for x in items])


def make_mid_layer(kind: str, layer_id: str | None = None, opacity: float | None = None, **param_overrides: Any) -> LayerNode:
    """Create a configured injectable mid-layer from `MID_LAYER_CATALOG`."""
    if kind not in MID_LAYER_CATALOG:
        raise KeyError(f"Unknown mid-layer kind: {kind!r}. Valid: {sorted(MID_LAYER_CATALOG)}")
    spec = MID_LAYER_CATALOG[kind]
    params = copy.deepcopy(spec["params"])
    params.update(param_overrides)
    return LayerNode(
        id=layer_id or f"mid_{kind}",
        name=spec["name"],
        kind=kind,
        enabled=True,
        opacity=spec["default_opacity"] if opacity is None else float(opacity),
        blend_mode=spec["blend_mode"],
        params=params,
    )


# ---------------------------------------------------------------------------
# Combinatorial Recipe, Latin-Hypercube Sampler, Crossbreeder & Mutator
# ---------------------------------------------------------------------------

@dataclass
class LookRecipe:
    recipe_id: str
    name: str
    axes: dict[str, str]
    seed: int = 0
    param_overrides: dict[str, dict[str, float]] = field(default_factory=dict)
    layer_stack: LayerStack = field(default_factory=default_layer_stack)
    lineage: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        normalized: dict[str, str] = {}
        for axis in AXES:
            if axis not in self.axes:
                raise ValueError(f"Missing required axis {axis!r} in LookRecipe")
            normalized[axis] = resolve_preset(self.axes[axis])["id"]
        self.axes = normalized

    def resolve_parameters(self) -> dict[str, Any]:
        """Resolve concrete shader/lighting/optics/post/edge/physics values for every axis."""
        resolved: dict[str, Any] = {"surfaces": {}}
        for s_axis in SURFACE_AXES:
            preset = PRESET_BY_ID[self.axes[s_axis]]
            mat = copy.deepcopy(preset["material"])
            if s_axis in self.param_overrides:
                mat.update(self.param_overrides[s_axis])
            resolved["surfaces"][s_axis] = {
                "preset_id": preset["id"],
                "preset_name": preset["name"],
                **mat,
            }
        for ctrl_axis in ("lighting_rig", "lens_optics", "post_grade", "edge_filter", "physics_elasticity"):
            preset = PRESET_BY_ID[self.axes[ctrl_axis]]
            block = copy.deepcopy(preset[ctrl_axis])
            if ctrl_axis in self.param_overrides:
                block.update(self.param_overrides[ctrl_axis])
            resolved[ctrl_axis] = {
                "preset_id": preset["id"],
                "preset_name": preset["name"],
                **block,
            }
        resolved["render_order"] = self.layer_stack.flatten_render_order()
        return resolved

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "recipe_id": self.recipe_id,
            "name": self.name,
            "seed": int(self.seed),
            "axes": dict(self.axes),
            "param_overrides": copy.deepcopy(self.param_overrides),
            "layer_stack": self.layer_stack.to_dict(),
            "lineage": copy.deepcopy(self.lineage),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    def content_hash(self) -> str:
        canonical = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LookRecipe":
        return cls(
            recipe_id=str(data["recipe_id"]),
            name=str(data["name"]),
            axes=dict(data["axes"]),
            seed=int(data.get("seed", 0)),
            param_overrides=copy.deepcopy(data.get("param_overrides", {})),
            layer_stack=LayerStack.from_dict(data["layer_stack"]) if "layer_stack" in data else default_layer_stack(),
            lineage=copy.deepcopy(data.get("lineage", {})),
        )

    @classmethod
    def from_json(cls, text: str) -> "LookRecipe":
        return cls.from_dict(json.loads(text))


def recipe_from_preset(name_or_id: str, seed: int = 0) -> LookRecipe:
    """Build a uniform 11-axis LookRecipe anchored on one of the 24 presets."""
    p = resolve_preset(name_or_id)
    return LookRecipe(
        recipe_id=f"preset_{p['id']}",
        name=p["name"],
        axes={axis: p["id"] for axis in AXES},
        seed=seed,
        lineage={"op": "preset", "preset_id": p["id"]},
    )


def compose_recipe(
    axis_map: dict[str, str],
    *,
    fallback_preset: str = "studio_softbox",
    name: str | None = None,
    recipe_id: str | None = None,
    layer_stack: LayerStack | None = None,
    param_overrides: dict[str, dict[str, float]] | None = None,
    seed: int = 0,
) -> LookRecipe:
    """Compose a combinatorial LookRecipe from any subset or full mapping of the 11 axes."""
    fb = resolve_preset(fallback_preset)["id"]
    full_axes = {axis: resolve_preset(axis_map.get(axis, fb))["id"] for axis in AXES}
    tag = hashlib.sha256(json.dumps(full_axes, sort_keys=True).encode()).hexdigest()[:8]
    return LookRecipe(
        recipe_id=recipe_id or f"mix_{tag}",
        name=name or f"Custom Mix {tag.upper()}",
        axes=full_axes,
        seed=seed,
        param_overrides=copy.deepcopy(param_overrides or {}),
        layer_stack=layer_stack if layer_stack is not None else default_layer_stack(),
        lineage={"op": "compose"},
    )


def recipe_distance(a: LookRecipe, b: LookRecipe) -> int:
    """Hamming distance across the 11 combinatorial axes (0..11)."""
    return sum(1 for axis in AXES if a.axes[axis] != b.axes[axis])


def sample_variations(n: int = 16, seed: int = 42) -> list[LookRecipe]:
    """
    Deterministic Latin-Hypercube / Orthogonal combinatorial sampler.

    Stratifies the 24 presets independently along every axis so that:
      - When n <= 24, every axis uses n distinct presets (zero repetition per axis).
      - When n == 24, every axis is a full bijection over all 24 presets.
      - Pairwise orthogonal swaps maximize minimum Hamming distance across recipes.
    """
    if n <= 0:
        return []
    rng = random.Random(seed)
    preset_ids = [p["id"] for p in VISUAL_PRESETS]
    num_presets = len(preset_ids)

    # Build Latin-Hypercube stratified columns per axis
    columns: dict[str, list[str]] = {}
    for axis_idx, axis in enumerate(AXES):
        col: list[str] = []
        if n <= num_presets:
            # Stratified sampling across n equal bins of a shuffled preset ordering
            pool = list(preset_ids)
            rng.shuffle(pool)
            step = num_presets / float(n)
            for stratum in range(n):
                lo = int(math.floor(stratum * step))
                hi = max(lo + 1, int(math.floor((stratum + 1) * step)))
                hi = min(num_presets, hi)
                # Pick deterministically from stratum without collisions
                col.append(pool[lo])
            # Orthogonal cyclic shift + deterministic shuffle per axis
            rng.shuffle(col)
        else:
            while len(col) < n:
                chunk = list(preset_ids)
                rng.shuffle(chunk)
                col.extend(chunk)
            col = col[:n]
        columns[axis] = col

    # Greedy pairwise swap pass to maximize minimum Hamming distance (orthogonal spacing)
    if n > 2:
        for _pass in range(2):
            for axis in AXES[1:]:
                col = columns[axis]
                for i in range(n):
                    for j in range(i + 1, n):
                        # Count collisions before vs after swap (i, j)
                        before_same = sum(
                            1 for ax in AXES if columns[ax][i] == columns[ax][j]
                        )
                        if before_same >= 2:
                            # Swap j with another row k to break overlap
                            k = (j + 1 + rng.randrange(n - 1)) % n
                            if k != i and k != j:
                                col[j], col[k] = col[k], col[j]

    mid_kinds = list(MID_LAYER_CATALOG.keys())
    recipes: list[LookRecipe] = []
    for i in range(n):
        axes_map = {axis: columns[axis][i] for axis in AXES}
        stack = default_layer_stack()
        # Deterministically attach 1 tasteful mid-layer on alternating sampled recipes
        if i % 2 == 1:
            mk = mid_kinds[(i + seed) % len(mid_kinds)]
            stack.insert_between(
                make_mid_layer(mk, layer_id=f"mid_{mk}_{i:02d}"),
                "layer_clothing",
                "layer_hair",
            )
        lead_name = PRESET_BY_ID[axes_map["clothing"]]["name"].split()[0]
        rim_name = PRESET_BY_ID[axes_map["lighting_rig"]]["name"].split()[0]
        recipes.append(
            LookRecipe(
                recipe_id=f"lhs_{seed}_{i + 1:02d}",
                name=f"LHS #{i + 1:02d} • {lead_name} × {rim_name}",
                axes=axes_map,
                seed=seed * 1009 + i,
                layer_stack=stack,
                lineage={"op": "latin_hypercube", "seed": seed, "index": i, "total": n},
            )
        )
    return recipes


def _blend_override_dicts(
    ov_a: dict[str, dict[str, float]],
    ov_b: dict[str, dict[str, float]],
    ratio: float,
) -> dict[str, dict[str, float]]:
    merged: dict[str, dict[str, float]] = {}
    for axis in sorted(set(ov_a) | set(ov_b)):
        da = ov_a.get(axis, {})
        db = ov_b.get(axis, {})
        out: dict[str, float] = {}
        for k in sorted(set(da) | set(db)):
            va = da.get(k)
            vb = db.get(k)
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                out[k] = round(va * (1.0 - ratio) + vb * ratio, 4)
            elif ratio >= 0.5 and vb is not None:
                out[k] = vb
            elif va is not None:
                out[k] = va
            elif vb is not None:
                out[k] = vb
        if out:
            merged[axis] = out
    return merged


def crossbreed(
    recipe_a: LookRecipe,
    recipe_b: LookRecipe,
    ratio: float = 0.5,
    seed: int = 7,
) -> LookRecipe:
    """
    Deterministically crossbreed two LookRecipes across all 11 axes, numeric
    overrides, and Layer-Between-Layer mid-layers.

    `ratio=0.0` strongly favors `recipe_a`; `ratio=1.0` favors `recipe_b`.
    """
    r = max(0.0, min(1.0, float(ratio)))
    rng = random.Random(seed)

    # Choose exact count of axes drawn from B proportional to ratio
    n_from_b = int(round(r * len(AXES)))
    axis_order = list(AXES)
    rng.shuffle(axis_order)
    b_axes = set(axis_order[:n_from_b])

    child_axes = {
        axis: (recipe_b.axes[axis] if axis in b_axes else recipe_a.axes[axis])
        for axis in AXES
    }
    child_overrides = _blend_override_dicts(recipe_a.param_overrides, recipe_b.param_overrides, r)

    # Merge Layer-Between-Layer stacks: start from primary parent and splice unique mid-layers from secondary
    primary_stack = recipe_b.layer_stack if r > 0.5 else recipe_a.layer_stack
    secondary_stack = recipe_a.layer_stack if r > 0.5 else recipe_b.layer_stack
    child_stack = LayerStack.from_dict(primary_stack.to_dict())
    existing_ids = {n["id"] for n in child_stack.flatten_render_order(include_disabled=True)}
    for node in secondary_stack.layers:
        if node.kind in MID_LAYER_CATALOG and node.id not in existing_ids:
            clone = LayerNode.from_dict(node.to_dict())
            clone.opacity = round(clone.opacity * (r if primary_stack is recipe_a.layer_stack else (1.0 - r)), 4)
            if clone.opacity >= 0.12 and child_stack.find_node("layer_clothing") and child_stack.find_node("layer_hair"):
                child_stack.insert_between(clone, "layer_clothing", "layer_hair")
                existing_ids.add(clone.id)

    tag = hashlib.sha256(
        f"{recipe_a.recipe_id}:{recipe_b.recipe_id}:{r:.4f}:{seed}".encode()
    ).hexdigest()[:8]
    return LookRecipe(
        recipe_id=f"xbreed_{tag}",
        name=f"{recipe_a.name.split('•')[0].strip()} × {recipe_b.name.split('•')[0].strip()} ({int(round(r * 100))}%)",
        axes=child_axes,
        seed=seed,
        param_overrides=child_overrides,
        layer_stack=child_stack,
        lineage={
            "op": "crossbreed",
            "parent_a": recipe_a.recipe_id,
            "parent_b": recipe_b.recipe_id,
            "ratio": round(r, 4),
            "seed": seed,
        },
    )


def mutate(
    recipe: LookRecipe,
    strength: float = 0.3,
    seed: int = 9,
    target_axes: list[str] | None = None,
) -> LookRecipe:
    """
    Targeted deterministic mutator over a LookRecipe.

    `strength=0.0` returns an exact clone; `strength=0.3` mutates ~3-4 axes
    plus smooth parameter jitters; `strength=1.0` mutates every candidate axis.
    """
    s = max(0.0, min(1.0, float(strength)))
    rng = random.Random(seed)
    child_axes = dict(recipe.axes)
    child_overrides = copy.deepcopy(recipe.param_overrides)
    child_stack = LayerStack.from_dict(recipe.layer_stack.to_dict())

    candidates = [a for a in (target_axes or list(AXES)) if a in AXES]
    mutated_axes: list[str] = []
    preset_ids = [p["id"] for p in VISUAL_PRESETS]

    if s > 0.0 and candidates:
        k = max(1, int(round(s * len(candidates))))
        picked = rng.sample(candidates, min(k, len(candidates)))
        for axis in picked:
            others = [pid for pid in preset_ids if pid != child_axes[axis]]
            child_axes[axis] = rng.choice(others)
            mutated_axes.append(axis)

        # Smooth continuous jitter on optics & physics overrides
        optics_base = PRESET_BY_ID[child_axes["lens_optics"]]["lens_optics"]
        child_overrides.setdefault("lens_optics", {})
        child_overrides["lens_optics"]["bloom_strength"] = round(
            max(0.0, min(1.5, optics_base["bloom_strength"] + rng.uniform(-0.25, 0.25) * s)), 3
        )
        phys_base = PRESET_BY_ID[child_axes["physics_elasticity"]]["physics_elasticity"]
        child_overrides.setdefault("physics_elasticity", {})
        child_overrides["physics_elasticity"]["amplitude"] = round(
            max(0.0, min(0.18, phys_base["amplitude"] + rng.uniform(-0.025, 0.035) * s)), 4
        )

        # At higher mutation strength, optionally inject a novel mid-layer
        if s >= 0.45:
            mk = rng.choice(list(MID_LAYER_CATALOG.keys()))
            new_id = f"mid_{mk}_mut_{seed}"
            if child_stack.find_node(new_id) is None and child_stack.find_node("layer_body") and child_stack.find_node("layer_hair"):
                child_stack.insert_between(make_mid_layer(mk, layer_id=new_id), "layer_body", "layer_hair")

    tag = hashlib.sha256(f"{recipe.recipe_id}:{s:.4f}:{seed}".encode()).hexdigest()[:8]
    return LookRecipe(
        recipe_id=f"mut_{tag}",
        name=f"{recipe.name} [Mut {int(round(s * 100))}%]",
        axes=child_axes,
        seed=seed,
        param_overrides=child_overrides,
        layer_stack=child_stack,
        lineage={
            "op": "mutate",
            "parent": recipe.recipe_id,
            "strength": round(s, 4),
            "seed": seed,
            "mutated_axes": mutated_axes,
        },
    )


def export_presets_bundle(output_path: Path | None = None) -> Path:
    """Export all 24 presets, 11 axes, mid-layer catalog, and sample LHS batch to JSON."""
    root = Path(__file__).resolve().parent
    target = output_path or (root / "recipes" / "visual_24_presets.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "preset_count": len(VISUAL_PRESETS),
        "axis_count": len(AXES),
        "combinatorial_space_size": len(VISUAL_PRESETS) ** len(AXES),
        "axes": list(AXES),
        "surface_axes": list(SURFACE_AXES),
        "mid_layer_catalog": MID_LAYER_CATALOG,
        "presets": list(VISUAL_PRESETS),
        "sample_lhs_16": [r.to_dict() for r in sample_variations(n=16, seed=42)],
    }
    target.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return target


if __name__ == "__main__":
    out = export_presets_bundle()
    print(f"Exported {len(VISUAL_PRESETS)} visual presets ({len(AXES)} axes) -> {out}")
