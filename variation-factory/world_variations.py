#!/usr/bin/env python3
"""
Teleion Variation Factory — 12-Biome Procedural 3D World & Alternate-Physics Engine.

Directly implements CODEX-06 Prompts #25 & #27 ("different art styles, different
worlds, different laws of physics"):
  - 12 distinct procedural biome & alternate-physics worlds
  - Continuous physics law controls: gravity (-2.0g .. +3.0g), elasticity/restitution
    (0.0 .. 1.4), fluid viscosity (0.01 .. 10.0), wind turbulence (0.0 .. 3.0),
    time of day (0 .. 24h), fog scattering, and 5 real-time render art styles
    (`photoreal_pbr`, `cel_ink`, `thermal`, `wireframe`, `retro_vhs`).
  - Deterministic World Mutator (`mutate_world`), World Crossbreeder
    (`crossbreed_worlds`), Stratified Sampler (`sample_worlds`), and reference
    alternate-physics integrator (`simulate_physics_step`).
  - Zero external dependencies; deterministic JSON export/import round-trip.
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

RENDER_STYLES: tuple[str, ...] = (
    "photoreal_pbr",
    "cel_ink",
    "thermal",
    "wireframe",
    "retro_vhs",
)

RENDER_STYLE_LABELS: dict[str, str] = {
    "photoreal_pbr": "Photoreal PBR",
    "cel_ink": "Cel-Ink",
    "thermal": "Thermal",
    "wireframe": "Wireframe",
    "retro_vhs": "Retro VHS",
}

PHYSICS_BOUNDS: dict[str, tuple[float, float]] = {
    "gravity_g": (-2.0, 3.0),
    "elasticity": (0.0, 1.4),
    "fluid_viscosity": (0.01, 10.0),
    "wind_turbulence": (0.0, 3.0),
    "buoyancy": (0.0, 2.5),
    "magnetic_field": (0.0, 2.5),
    "time_of_day": (0.0, 24.0),
    "fog_density": (0.0, 0.08),
}


def _clamp(val: float, key: str) -> float:
    lo, hi = PHYSICS_BOUNDS[key]
    return max(lo, min(hi, float(val)))


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    s = hx.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _lerp_hex(a: str, b: str, t: float) -> str:
    ra, ga, ba = _hex_to_rgb(a)
    rb, gb, bb = _hex_to_rgb(b)
    r = int(round(ra + (rb - ra) * t))
    g = int(round(ga + (gb - ga) * t))
    bl = int(round(ba + (bb - ba) * t))
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, bl)):02x}"


def _world(
    wid: str,
    name: str,
    tagline: str,
    category: str,
    *,
    gravity_g: float = 1.0,
    elasticity: float = 0.45,
    fluid_viscosity: float = 0.25,
    wind_turbulence: float = 0.55,
    buoyancy: float = 1.0,
    magnetic_field: float = 0.0,
    time_of_day: float = 14.5,
    fog_density: float = 0.018,
    fog_color: str = "#8ab4c9",
    sky_top: str = "#1e5fa8",
    sky_horizon: str = "#b7dff2",
    sky_bottom: str = "#2e4033",
    sun_color: str = "#fff4dc",
    sun_intensity: float = 2.6,
    ambient_color: str = "#5b7a6c",
    ambient_intensity: float = 0.85,
    terrain_type: str = "creek_valley",
    terrain_amplitude: float = 4.2,
    terrain_frequency: float = 0.075,
    terrain_color_low: str = "#2d4c2c",
    terrain_color_high: str = "#637352",
    terrain_roughness: float = 0.88,
    terrain_metalness: float = 0.05,
    fluid_type: str = "water",
    fluid_color: str = "#1f7a8c",
    fluid_emissive: str = "#062a33",
    fluid_emissive_intensity: float = 0.12,
    fluid_level: float = -0.35,
    fluid_wave_amp: float = 0.18,
    fluid_wave_freq: float = 1.6,
    prop_theme: str = "ferns_rocks",
    particle_kind: str = "fireflies",
    particle_color: str = "#d9f99d",
    particle_count: int = 260,
    body_color: str = "#e2e8f0",
    body_accent: str = "#38bdf8",
    render_style: str = "photoreal_pbr",
) -> dict[str, Any]:
    return {
        "id": wid,
        "name": name,
        "tagline": tagline,
        "category": category,
        "render_style": render_style,
        "physics": {
            "gravity_g": _clamp(gravity_g, "gravity_g"),
            "elasticity": _clamp(elasticity, "elasticity"),
            "fluid_viscosity": _clamp(fluid_viscosity, "fluid_viscosity"),
            "wind_turbulence": _clamp(wind_turbulence, "wind_turbulence"),
            "buoyancy": _clamp(buoyancy, "buoyancy"),
            "magnetic_field": _clamp(magnetic_field, "magnetic_field"),
        },
        "environment": {
            "time_of_day": _clamp(time_of_day, "time_of_day"),
            "fog_density": _clamp(fog_density, "fog_density"),
            "fog_color": fog_color,
            "sky_top": sky_top,
            "sky_horizon": sky_horizon,
            "sky_bottom": sky_bottom,
            "sun_color": sun_color,
            "sun_intensity": sun_intensity,
            "ambient_color": ambient_color,
            "ambient_intensity": ambient_intensity,
            "terrain_type": terrain_type,
            "terrain_amplitude": terrain_amplitude,
            "terrain_frequency": terrain_frequency,
            "terrain_color_low": terrain_color_low,
            "terrain_color_high": terrain_color_high,
            "terrain_roughness": terrain_roughness,
            "terrain_metalness": terrain_metalness,
            "fluid_type": fluid_type,
            "fluid_color": fluid_color,
            "fluid_emissive": fluid_emissive,
            "fluid_emissive_intensity": fluid_emissive_intensity,
            "fluid_level": fluid_level,
            "fluid_wave_amp": fluid_wave_amp,
            "fluid_wave_freq": fluid_wave_freq,
            "prop_theme": prop_theme,
            "particle_kind": particle_kind,
            "particle_color": particle_color,
            "particle_count": particle_count,
            "body_color": body_color,
            "body_accent": body_accent,
        },
    }


WORLD_PRESETS: tuple[dict[str, Any], ...] = (
    _world(
        "fernwater_woodland_creek",
        "Fernwater Woodland Creek",
        "Sun-dappled Pacific Northwest moss valley with clear flowing woodland brook & swaying ferns.",
        "nature",
        gravity_g=1.0, elasticity=0.42, fluid_viscosity=0.18, wind_turbulence=0.65, buoyancy=1.15,
        time_of_day=10.5, fog_density=0.017, fog_color="#9cc4ba",
        sky_top="#1c5a8a", sky_horizon="#b7ded4", sky_bottom="#253b2c",
        sun_color="#fff3d6", sun_intensity=2.7, ambient_color="#496e57", ambient_intensity=0.92,
        terrain_type="creek_valley", terrain_amplitude=4.6, terrain_frequency=0.072,
        terrain_color_low="#224525", terrain_color_high="#5f7a4b", terrain_roughness=0.90,
        fluid_type="water", fluid_color="#1d808c", fluid_emissive="#073138", fluid_emissive_intensity=0.14,
        fluid_level=-0.45, fluid_wave_amp=0.16, fluid_wave_freq=1.8,
        prop_theme="ferns_rocks", particle_kind="fireflies", particle_color="#d9f99d",
        body_color="#d6d3d1", body_accent="#34d399",
    ),
    _world(
        "bioluminescent_night_creek",
        "Bioluminescent Night Creek",
        "Midnight phosphor-teal forest creek illuminated by glowing mycelia & drifting luminous spores.",
        "nature",
        gravity_g=0.92, elasticity=0.52, fluid_viscosity=0.28, wind_turbulence=0.48, buoyancy=1.25,
        time_of_day=23.0, fog_density=0.028, fog_color="#072536",
        sky_top="#020814", sky_horizon="#0b364d", sky_bottom="#04151e",
        sun_color="#5eead4", sun_intensity=1.6, ambient_color="#0d4152", ambient_intensity=0.72,
        terrain_type="creek_valley", terrain_amplitude=4.8, terrain_frequency=0.078,
        terrain_color_low="#092930", terrain_color_high="#194e54", terrain_roughness=0.78,
        fluid_type="biolum_water", fluid_color="#00e5c3", fluid_emissive="#00f5d4", fluid_emissive_intensity=0.75,
        fluid_level=-0.35, fluid_wave_amp=0.20, fluid_wave_freq=1.5,
        prop_theme="glow_mushrooms", particle_kind="spores", particle_color="#2dd4bf",
        body_color="#0f766e", body_accent="#5eead4",
    ),
    _world(
        "alpine_snow_melt",
        "Alpine Snow Melt",
        "High-altitude glacial granite cirque with crisp turquoise snowmelt stream & drifting snow.",
        "nature",
        gravity_g=1.0, elasticity=0.35, fluid_viscosity=0.32, wind_turbulence=1.15, buoyancy=1.05,
        time_of_day=13.0, fog_density=0.020, fog_color="#c5dced",
        sky_top="#1a4e8c", sky_horizon="#d9eefc", sky_bottom="#7c98ad",
        sun_color="#f5fbff", sun_intensity=2.9, ambient_color="#7c9ab8", ambient_intensity=1.05,
        terrain_type="alpine_peaks", terrain_amplitude=7.4, terrain_frequency=0.068,
        terrain_color_low="#5e6f7d", terrain_color_high="#eef6fc", terrain_roughness=0.72,
        fluid_type="ice_melt", fluid_color="#38bdf8", fluid_emissive="#0c4a6e", fluid_emissive_intensity=0.18,
        fluid_level=-0.65, fluid_wave_amp=0.14, fluid_wave_freq=2.1,
        prop_theme="pines_boulders", particle_kind="snow", particle_color="#f8fafc",
        body_color="#e0f2fe", body_accent="#38bdf8",
    ),
    _world(
        "volcanic_magma_spring",
        "Volcanic Magma Spring",
        "Basalt caldera glowing with ultra-viscous incandescent lava rivers & rising ash embers.",
        "extreme_earth",
        gravity_g=1.12, elasticity=0.18, fluid_viscosity=8.4, wind_turbulence=0.95, buoyancy=1.65,
        time_of_day=19.8, fog_density=0.030, fog_color="#3b1208",
        sky_top="#140608", sky_horizon="#7c210e", sky_bottom="#2b0904",
        sun_color="#ff7a2b", sun_intensity=2.6, ambient_color="#5c1d0c", ambient_intensity=0.76,
        terrain_type="volcanic_caldera", terrain_amplitude=6.4, terrain_frequency=0.082,
        terrain_color_low="#1f1b1a", terrain_color_high="#443835", terrain_roughness=0.92, terrain_metalness=0.14,
        fluid_type="magma", fluid_color="#ff4d00", fluid_emissive="#ff6b00", fluid_emissive_intensity=1.25,
        fluid_level=-0.25, fluid_wave_amp=0.12, fluid_wave_freq=0.55,
        prop_theme="basalt_vents", particle_kind="embers", particle_color="#fb923c",
        body_color="#292524", body_accent="#f97316",
    ),
    _world(
        "tropical_coral_lagoon",
        "Tropical Coral Lagoon",
        "Sunlit turquoise barrier-reef shallows with buoyant sunlit ripples & vibrant coral heads.",
        "nature",
        gravity_g=0.98, elasticity=0.58, fluid_viscosity=0.14, wind_turbulence=0.72, buoyancy=1.35,
        time_of_day=12.2, fog_density=0.012, fog_color="#a5e3eb",
        sky_top="#0284c7", sky_horizon="#bae6fd", sky_bottom="#38bdf8",
        sun_color="#fff9db", sun_intensity=3.1, ambient_color="#38bdf8", ambient_intensity=1.0,
        terrain_type="coral_atoll", terrain_amplitude=3.2, terrain_frequency=0.064,
        terrain_color_low="#e5cf9c", terrain_color_high="#f6e6be", terrain_roughness=0.82,
        fluid_type="lagoon", fluid_color="#06b6d4", fluid_emissive="#0e7490", fluid_emissive_intensity=0.22,
        fluid_level=0.25, fluid_wave_amp=0.22, fluid_wave_freq=1.9,
        prop_theme="coral_palms", particle_kind="bubbles", particle_color="#cffafe",
        body_color="#fb7185", body_accent="#22d3ee",
    ),
    _world(
        "cyberpunk_neon_rain_highway",
        "Cyberpunk Neon Rain Highway",
        "Slick rain-mirrored megacity elevated expressway beneath magenta-cyan neon light arches.",
        "cyber_urban",
        gravity_g=1.0, elasticity=0.62, fluid_viscosity=0.22, wind_turbulence=1.25, buoyancy=0.85,
        time_of_day=22.4, fog_density=0.032, fog_color="#180d2e",
        sky_top="#060718", sky_horizon="#3b1254", sky_bottom="#0d0a1f",
        sun_color="#38f2ff", sun_intensity=2.1, ambient_color="#2e1652", ambient_intensity=0.68,
        terrain_type="neon_highway", terrain_amplitude=2.6, terrain_frequency=0.055,
        terrain_color_low="#141826", terrain_color_high="#283149", terrain_roughness=0.20, terrain_metalness=0.65,
        fluid_type="wet_asphalt", fluid_color="#0f172a", fluid_emissive="#ec4899", fluid_emissive_intensity=0.35,
        fluid_level=-0.55, fluid_wave_amp=0.06, fluid_wave_freq=3.2,
        prop_theme="neon_pylons", particle_kind="neon_rain", particle_color="#38f2ff",
        body_color="#0f172a", body_accent="#ff2a9d",
    ),
    _world(
        "zero_g_liquid_crystal",
        "Zero-G Liquid Crystal",
        "Weightless zero-gravity iridescent crystal atrium where buoyant prisms & droplets float freely.",
        "exotic_physics",
        gravity_g=0.0, elasticity=0.96, fluid_viscosity=0.06, wind_turbulence=0.35, buoyancy=1.0, magnetic_field=0.85,
        time_of_day=16.5, fog_density=0.016, fog_color="#1e1b4b",
        sky_top="#0b0824", sky_horizon="#4c1d95", sky_bottom="#0f172a",
        sun_color="#e0e7ff", sun_intensity=2.4, ambient_color="#6366f1", ambient_intensity=0.88,
        terrain_type="zero_g_void", terrain_amplitude=3.4, terrain_frequency=0.062,
        terrain_color_low="#1e1b4b", terrain_color_high="#6366f1", terrain_roughness=0.14, terrain_metalness=0.82,
        fluid_type="liquid_crystal", fluid_color="#818cf8", fluid_emissive="#38bdf8", fluid_emissive_intensity=0.55,
        fluid_level=-1.4, fluid_wave_amp=0.38, fluid_wave_freq=1.2,
        prop_theme="floating_crystals", particle_kind="stardust", particle_color="#c4b5fd",
        body_color="#e0e7ff", body_accent="#22d3ee",
    ),
    _world(
        "high_viscosity_ferrofluid",
        "High-Viscosity Ferrofluid",
        "Magnetized black-chrome Rosensweig spike basin exhibiting intense magnetic surface tension.",
        "exotic_physics",
        gravity_g=1.25, elasticity=0.26, fluid_viscosity=7.2, wind_turbulence=0.25, buoyancy=1.4, magnetic_field=2.2,
        time_of_day=18.2, fog_density=0.022, fog_color="#151926",
        sky_top="#070910", sky_horizon="#273147", sky_bottom="#0b0e17",
        sun_color="#e2e8f0", sun_intensity=3.0, ambient_color="#475569", ambient_intensity=0.72,
        terrain_type="ferro_basin", terrain_amplitude=4.0, terrain_frequency=0.088,
        terrain_color_low="#11131a", terrain_color_high="#334155", terrain_roughness=0.16, terrain_metalness=0.92,
        fluid_type="ferrofluid", fluid_color="#090b10", fluid_emissive="#38bdf8", fluid_emissive_intensity=0.22,
        fluid_level=-0.10, fluid_wave_amp=0.52, fluid_wave_freq=2.8,
        prop_theme="ferro_pillars", particle_kind="ferro_sparks", particle_color="#7dd3fc",
        body_color="#0f172a", body_accent="#cbd5e1",
    ),
    _world(
        "elastic_rubber_physics_valley",
        "Elastic Rubber-Physics Valley",
        "Hyper-restitution trampoline valley (e = 1.28) where every bounce amplifies spring motion!",
        "exotic_physics",
        gravity_g=1.15, elasticity=1.28, fluid_viscosity=0.42, wind_turbulence=0.80, buoyancy=1.1,
        time_of_day=11.0, fog_density=0.014, fog_color="#f5d0fe",
        sky_top="#6d28d9", sky_horizon="#f9a8d4", sky_bottom="#fbbf24",
        sun_color="#fff7ed", sun_intensity=2.8, ambient_color="#c084fc", ambient_intensity=0.92,
        terrain_type="rubber_dunes", terrain_amplitude=4.8, terrain_frequency=0.075,
        terrain_color_low="#db2777", terrain_color_high="#fb923c", terrain_roughness=0.38, terrain_metalness=0.08,
        fluid_type="elastic_gel", fluid_color="#f43f5e", fluid_emissive="#a855f7", fluid_emissive_intensity=0.32,
        fluid_level=-0.85, fluid_wave_amp=0.34, fluid_wave_freq=2.4,
        prop_theme="bouncing_spheres", particle_kind="confetti_orbs", particle_color="#fde047",
        body_color="#facc15", body_accent="#ec4899",
    ),
    _world(
        "super_rigid_crystalline_canyon",
        "Super-Rigid Crystalline Canyon",
        "Faceted high-G mineral quartz gorge with deadened inelastic collisions (e = 0.05) & razor shadows.",
        "exotic_physics",
        gravity_g=2.15, elasticity=0.05, fluid_viscosity=0.08, wind_turbulence=0.35, buoyancy=0.45,
        time_of_day=15.5, fog_density=0.015, fog_color="#d6c2ad",
        sky_top="#1e3a5f", sky_horizon="#f3d4b0", sky_bottom="#5c4738",
        sun_color="#fff1d6", sun_intensity=3.2, ambient_color="#8a6e59", ambient_intensity=0.78,
        terrain_type="crystal_canyon", terrain_amplitude=7.8, terrain_frequency=0.092,
        terrain_color_low="#5e4b45", terrain_color_high="#d4b89c", terrain_roughness=0.28, terrain_metalness=0.48,
        fluid_type="dry_salt", fluid_color="#cbd5e1", fluid_emissive="#94a3b8", fluid_emissive_intensity=0.10,
        fluid_level=-1.65, fluid_wave_amp=0.03, fluid_wave_freq=0.8,
        prop_theme="quartz_spires", particle_kind="prism_dust", particle_color="#fde68a",
        body_color="#94a3b8", body_accent="#f59e0b",
    ),
    _world(
        "deep_ocean_hydrothermal_vent",
        "Deep Ocean Hydrothermal Vent",
        "Hadal abyssal black-smoker trench with intense fluid drag, buoyant thermal plumes & amber vents.",
        "extreme_earth",
        gravity_g=0.55, elasticity=0.22, fluid_viscosity=3.6, wind_turbulence=1.35, buoyancy=1.95,
        time_of_day=2.0, fog_density=0.048, fog_color="#04192b",
        sky_top="#010710", sky_horizon="#052138", sky_bottom="#020c17",
        sun_color="#38bdf8", sun_intensity=1.2, ambient_color="#0a3352", ambient_intensity=0.65,
        terrain_type="ocean_trench", terrain_amplitude=5.8, terrain_frequency=0.084,
        terrain_color_low="#0d1b2a", terrain_color_high="#243b4a", terrain_roughness=0.92,
        fluid_type="thermal_brine", fluid_color="#063954", fluid_emissive="#ea580c", fluid_emissive_intensity=0.38,
        fluid_level=3.8, fluid_wave_amp=0.24, fluid_wave_freq=0.95,
        prop_theme="hydrothermal_chimneys", particle_kind="vent_plume", particle_color="#fb923c",
        body_color="#38bdf8", body_accent="#fb923c",
    ),
    _world(
        "orbital_exoplanet_ring",
        "Orbital Exoplanet Ring",
        "Low-gravity icy ring plane orbiting a golden-banded exoplanet with sweeping orbital debris.",
        "cosmic",
        gravity_g=0.14, elasticity=0.84, fluid_viscosity=0.02, wind_turbulence=0.45, buoyancy=0.2, magnetic_field=0.6,
        time_of_day=17.5, fog_density=0.008, fog_color="#090c1c",
        sky_top="#02030a", sky_horizon="#151b38", sky_bottom="#050712",
        sun_color="#fef3c7", sun_intensity=3.0, ambient_color="#312e81", ambient_intensity=0.62,
        terrain_type="orbital_ring", terrain_amplitude=2.4, terrain_frequency=0.052,
        terrain_color_low="#334155", terrain_color_high="#cbd5e1", terrain_roughness=0.45, terrain_metalness=0.52,
        fluid_type="plasma_ring", fluid_color="#60a5fa", fluid_emissive="#818cf8", fluid_emissive_intensity=0.62,
        fluid_level=-1.1, fluid_wave_amp=0.28, fluid_wave_freq=1.1,
        prop_theme="asteroid_ring", particle_kind="ring_debris", particle_color="#fde68a",
        body_color="#e2e8f0", body_accent="#fbbf24",
    ),
)

WORLD_BY_ID: dict[str, dict[str, Any]] = {w["id"]: w for w in WORLD_PRESETS}
WORLD_BY_NAME: dict[str, dict[str, Any]] = {w["name"].lower(): w for w in WORLD_PRESETS}


def resolve_world(name_or_id: str) -> dict[str, Any]:
    key = name_or_id.strip()
    if key in WORLD_BY_ID:
        return WORLD_BY_ID[key]
    low = key.lower()
    if low in WORLD_BY_NAME:
        return WORLD_BY_NAME[low]
    slug = low.replace("-", "_").replace(" ", "_").replace("/", "_")
    if slug in WORLD_BY_ID:
        return WORLD_BY_ID[slug]
    raise KeyError(f"Unknown world preset: {name_or_id!r}")


@dataclass
class WorldRecipe:
    recipe_id: str
    name: str
    tagline: str
    category: str
    render_style: str
    physics: dict[str, float]
    environment: dict[str, Any]
    seed: int = 0
    lineage: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.render_style not in RENDER_STYLES:
            raise ValueError(f"Invalid render_style {self.render_style!r}; valid={RENDER_STYLES}")
        for k in ("gravity_g", "elasticity", "fluid_viscosity", "wind_turbulence", "buoyancy", "magnetic_field"):
            self.physics[k] = round(_clamp(self.physics.get(k, 0.0), k), 4)
        self.environment["time_of_day"] = round(_clamp(self.environment.get("time_of_day", 12.0), "time_of_day"), 3)
        self.environment["fog_density"] = round(_clamp(self.environment.get("fog_density", 0.02), "fog_density"), 5)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "recipe_id": self.recipe_id,
            "name": self.name,
            "tagline": self.tagline,
            "category": self.category,
            "render_style": self.render_style,
            "seed": int(self.seed),
            "physics": copy.deepcopy(self.physics),
            "environment": copy.deepcopy(self.environment),
            "lineage": copy.deepcopy(self.lineage),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    def content_hash(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WorldRecipe":
        return cls(
            recipe_id=str(data["recipe_id"]),
            name=str(data["name"]),
            tagline=str(data.get("tagline", "")),
            category=str(data.get("category", "exotic_physics")),
            render_style=str(data.get("render_style", "photoreal_pbr")),
            physics=copy.deepcopy(data["physics"]),
            environment=copy.deepcopy(data["environment"]),
            seed=int(data.get("seed", 0)),
            lineage=copy.deepcopy(data.get("lineage", {})),
        )

    @classmethod
    def from_json(cls, text: str) -> "WorldRecipe":
        return cls.from_dict(json.loads(text))


def world_recipe_from_preset(name_or_id: str, seed: int = 0) -> WorldRecipe:
    w = resolve_world(name_or_id)
    return WorldRecipe(
        recipe_id=f"world_{w['id']}",
        name=w["name"],
        tagline=w["tagline"],
        category=w["category"],
        render_style=w["render_style"],
        physics=copy.deepcopy(w["physics"]),
        environment=copy.deepcopy(w["environment"]),
        seed=seed,
        lineage={"op": "preset", "world_id": w["id"]},
    )


def mutate_world(world: WorldRecipe, strength: float = 0.35, seed: int = 11) -> WorldRecipe:
    """Deterministically mutate physics laws, atmosphere, colors, and optionally render style."""
    s = max(0.0, min(1.0, float(strength)))
    rng = random.Random(seed)
    phys = copy.deepcopy(world.physics)
    env = copy.deepcopy(world.environment)
    style = world.render_style

    if s > 0.0:
        phys["gravity_g"] = _clamp(phys["gravity_g"] + rng.uniform(-1.6, 1.6) * s, "gravity_g")
        phys["elasticity"] = _clamp(phys["elasticity"] + rng.uniform(-0.55, 0.55) * s, "elasticity")
        # Log-space viscosity mutation for smooth feel across 0.01..10.0
        log_v = math.log10(max(0.01, phys["fluid_viscosity"]))
        phys["fluid_viscosity"] = _clamp(10.0 ** (log_v + rng.uniform(-1.1, 1.1) * s), "fluid_viscosity")
        phys["wind_turbulence"] = _clamp(phys["wind_turbulence"] + rng.uniform(-1.1, 1.1) * s, "wind_turbulence")
        phys["magnetic_field"] = _clamp(phys["magnetic_field"] + rng.uniform(-0.8, 1.0) * s, "magnetic_field")

        env["time_of_day"] = (env["time_of_day"] + rng.uniform(-8.0, 8.0) * s) % 24.0
        env["fog_density"] = _clamp(env["fog_density"] + rng.uniform(-0.025, 0.030) * s, "fog_density")
        env["terrain_amplitude"] = round(max(1.2, min(10.0, env["terrain_amplitude"] * (1.0 + rng.uniform(-0.35, 0.45) * s))), 3)
        env["fluid_wave_amp"] = round(max(0.02, min(0.85, env["fluid_wave_amp"] * (1.0 + rng.uniform(-0.4, 0.6) * s))), 3)

        donor = rng.choice(WORLD_PRESETS)["environment"]
        blend_t = 0.35 * s
        for ck in ("fog_color", "sky_top", "sky_horizon", "terrain_color_low", "terrain_color_high", "fluid_color", "particle_color"):
            env[ck] = _lerp_hex(env[ck], donor[ck], blend_t)

        if s >= 0.45 and rng.random() < s:
            style = rng.choice(RENDER_STYLES)

    tag = hashlib.sha256(f"{world.recipe_id}:{s:.4f}:{seed}".encode()).hexdigest()[:8]
    return WorldRecipe(
        recipe_id=f"wmut_{tag}",
        name=f"{world.name} [Mut {int(round(s * 100))}%]",
        tagline=f"Mutated physics: g={phys['gravity_g']:+.2f}g, e={phys['elasticity']:.2f}, visc={phys['fluid_viscosity']:.2f}",
        category=world.category,
        render_style=style,
        physics=phys,
        environment=env,
        seed=seed,
        lineage={"op": "mutate_world", "parent": world.recipe_id, "strength": round(s, 4), "seed": seed},
    )


def crossbreed_worlds(
    world_a: WorldRecipe,
    world_b: WorldRecipe,
    ratio: float = 0.5,
    seed: int = 19,
) -> WorldRecipe:
    """Deterministically blend two worlds' physics laws, terrain, fluid, atmosphere & palette."""
    r = max(0.0, min(1.0, float(ratio)))
    rng = random.Random(seed)
    phys = {}
    for k in ("gravity_g", "elasticity", "fluid_viscosity", "wind_turbulence", "buoyancy", "magnetic_field"):
        va, vb = world_a.physics[k], world_b.physics[k]
        if k == "fluid_viscosity":
            # Geometric interpolation for viscosity scale
            phys[k] = _clamp(math.exp(math.log(max(0.01, va)) * (1.0 - r) + math.log(max(0.01, vb)) * r), k)
        else:
            phys[k] = _clamp(va * (1.0 - r) + vb * r, k)

    ea, eb = world_a.environment, world_b.environment
    env = copy.deepcopy(eb if r > 0.5 else ea)
    for num_k in ("fog_density", "sun_intensity", "ambient_intensity", "terrain_amplitude", "terrain_frequency",
                  "terrain_roughness", "terrain_metalness", "fluid_emissive_intensity", "fluid_level",
                  "fluid_wave_amp", "fluid_wave_freq"):
        env[num_k] = round(float(ea[num_k]) * (1.0 - r) + float(eb[num_k]) * r, 4)

    # Shortest circular arc for time_of_day (mod 24h)
    da = (eb["time_of_day"] - ea["time_of_day"] + 12.0) % 24.0 - 12.0
    env["time_of_day"] = round((ea["time_of_day"] + da * r) % 24.0, 3)

    for col_k in ("fog_color", "sky_top", "sky_horizon", "sky_bottom", "sun_color", "ambient_color",
                  "terrain_color_low", "terrain_color_high", "fluid_color", "fluid_emissive",
                  "particle_color", "body_color", "body_accent"):
        env[col_k] = _lerp_hex(ea[col_k], eb[col_k], r)

    # Pick discrete structural props from either parent weighted by ratio
    env["terrain_type"] = eb["terrain_type"] if rng.random() < r else ea["terrain_type"]
    env["prop_theme"] = eb["prop_theme"] if rng.random() < r else ea["prop_theme"]
    env["particle_kind"] = eb["particle_kind"] if rng.random() < r else ea["particle_kind"]
    style = world_b.render_style if r > 0.5 else world_a.render_style

    tag = hashlib.sha256(f"{world_a.recipe_id}:{world_b.recipe_id}:{r:.4f}:{seed}".encode()).hexdigest()[:8]
    return WorldRecipe(
        recipe_id=f"wxbreed_{tag}",
        name=f"{world_a.name.split()[0]} × {world_b.name.split()[0]} ({int(round(r * 100))}%)",
        tagline=f"Hybrid biome: {world_a.name} × {world_b.name}",
        category="hybrid",
        render_style=style,
        physics=phys,
        environment=env,
        seed=seed,
        lineage={"op": "crossbreed_worlds", "parent_a": world_a.recipe_id, "parent_b": world_b.recipe_id, "ratio": round(r, 4), "seed": seed},
    )


def sample_worlds(n: int = 12, seed: int = 42) -> list[WorldRecipe]:
    """Deterministic stratified sampler across all 12 biomes and 5 render styles."""
    if n <= 0:
        return []
    rng = random.Random(seed)
    base_list = list(WORLD_PRESETS)
    rng.shuffle(base_list)
    styles = list(RENDER_STYLES)
    out: list[WorldRecipe] = []
    for i in range(n):
        base = world_recipe_from_preset(base_list[i % len(base_list)]["id"], seed=seed + i)
        mut = mutate_world(base, strength=0.22, seed=seed * 31 + i)
        mut.render_style = styles[(i + seed) % len(styles)]
        mut.recipe_id = f"wsample_{seed}_{i + 1:02d}"
        out.append(mut)
    return out


def simulate_physics_step(
    world: WorldRecipe,
    bodies: list[dict[str, float]],
    dt: float = 0.016,
    floor_y: float = 0.0,
    ceiling_y: float = 16.0,
) -> list[dict[str, float]]:
    """
    Reference alternate-physics integrator shared conceptually with World-Physics-Studio.html.

    Handles positive/negative/zero gravity, elastic/super-elastic restitution,
    fluid viscosity drag & buoyancy, and wind turbulence impulse.
    """
    g_acc = -9.81 * world.physics["gravity_g"]
    e = world.physics["elasticity"]
    visc = world.physics["fluid_viscosity"]
    buoy = world.physics["buoyancy"]
    wind = world.physics["wind_turbulence"]
    fluid_y = float(world.environment["fluid_level"])

    updated: list[dict[str, float]] = []
    for idx, b in enumerate(bodies):
        x = float(b.get("x", 0.0))
        y = float(b.get("y", 4.0))
        vx = float(b.get("vx", 0.0))
        vy = float(b.get("vy", 0.0))
        radius = float(b.get("radius", 0.45))

        # Gravity + wind lateral gust
        vy += g_acc * dt
        vx += math.sin(y * 0.7 + idx * 1.3) * wind * 2.4 * dt

        # Fluid buoyancy & viscosity drag when submerged
        if y - radius < fluid_y:
            submersion = min(1.0, (fluid_y - (y - radius)) / max(0.2, 2.0 * radius))
            vy += abs(g_acc) * buoy * 0.65 * submersion * dt
            drag = math.exp(-visc * 0.85 * submersion * dt)
            vx *= drag
            vy *= drag
        else:
            air_drag = math.exp(-0.08 * dt)
            vx *= air_drag
            vy *= air_drag

        x += vx * dt
        y += vy * dt

        # Floor bounce with elasticity / super-elastic restitution (capped safely)
        if y - radius < floor_y:
            y = floor_y + radius
            if vy < 0.0:
                vy = min(28.0, -vy * e)
        # Ceiling containment for negative gravity / super-elastic launches
        if y + radius > ceiling_y:
            y = ceiling_y - radius
            if vy > 0.0:
                vy = max(-24.0, -vy * min(0.95, e))

        updated.append({"x": x, "y": y, "vx": vx, "vy": vy, "radius": radius})
    return updated


def export_worlds_bundle(output_path: Path | None = None) -> Path:
    root = Path(__file__).resolve().parent
    target = output_path or (root / "recipes" / "world_12_biomes.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "world_count": len(WORLD_PRESETS),
        "render_styles": list(RENDER_STYLES),
        "render_style_labels": RENDER_STYLE_LABELS,
        "physics_bounds": PHYSICS_BOUNDS,
        "worlds": list(WORLD_PRESETS),
    }
    target.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return target


if __name__ == "__main__":
    out = export_worlds_bundle()
    print(f"Exported {len(WORLD_PRESETS)} world & alternate-physics presets -> {out}")
