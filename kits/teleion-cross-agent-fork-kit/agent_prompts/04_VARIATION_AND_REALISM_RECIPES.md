# Variation & Physical Realism Recipes (`Frozen Reality Anchor + 7 Mutable Axes`)

*Design cookbook for any agent forking a Teleion project into fresh, non-monoculture varieties without ever regressing photographic realism.*

---

## 1. The Core Method: Freeze Reality, Mutate Design

Most AI-generated 3D variations fail in one of two ways: either every output looks identical (*dark obsidian + wet mirror + tungsten monoculture*), or changing the design breaks lighting/optics into plastic CG (*white edge glare, floating bases, paper-thin shells*).

**The Teleion Fork Recipe separates the two permanently:**
1. **LOCK the Frozen Physical Reality Anchor (`AP-R17`–`AP-R22`):**
   - Import `/optics-v3/cinema_core_v3_optics.js` (`applyAntiReflectionGrazingPatch`, `VolumetricAtmospherePass`, `AntiGlareEdgeFeatherPass`) — keeps `edge_white_glare_ratio <= 2.5%`, `highlight_clip_ratio <= 0.4%`, soft-knee ceiling `<= 0.90`.
   - Enforce real solid thickness (`>= 18–42 mm` glass, `>= 25 mm` beveled returns, `>= 150 mm` recessed reveals, `2–5 mm` shadow gaps, `0` `DoubleSide` planes).
   - Use 9-tap anisotropic roughness-blurred, capillary-rippled, contact-occluded reflections (`AP-R19`) + `GTAOPass` + base meniscus darkening (`AP-R22`).
   - Use `transmission: 1.0`, physical `IOR` (`1.45–2.42`), Beer-Lambert `attenuationColor`/`attenuationDistance`, and dispersion for all glass/crystal (`AP-R20`).
   - Score every render on BOTH `guard_v2.py` AND style-calibrated `guard_v3_physical_realism.py --style <idiom>`, then visually inspect Hero + 3 macro crops.
2. **MUTATE 2–4 of the 7 Orthogonal Variation Axes below** to create genuinely original work!

---

## 2. The `7` Mutable Variation Axes

| # | Axis Tag | What to Mutate | Concrete Parameter Levers | Guardrail to Keep Locked |
|---:|---|---|---|---|
| **1** | `#variation-axes/combinatorial-vertex` & `#variation-axes/blueprint-sdf` | **Form & Silhouette via Combinatorial Over-Generation** | Over-generate `2,048–4,096` candidate lattice vertices in Blood (`37A` pattern), encode a new 2D parametric blueprint SDF, and prune/stitch the winning subset into a closed thick solid. | `naked_edges == 0`, `non_manifold == 0`, signed volume `> 0`, min wall thickness `>= 25 mm`. |
| **2** | `#variation-axes/structural-grammar` | **Architectural & Mechanical Rhythm** | Vary bay count (`4–12`), vault span (`5–14 m`), louver pitch, column order (fluted, cantilevered, stepped), rib taper, and aperture aspect ratio. | Preserve `>= 150 mm` recessed reveals (`AP-R08`) and `2–5 mm` shadow-gap seams (`AP-R22`). |
| **3** | `#variation-axes/4-idiom-lighting` | **Non-Monoculture Photographic Lighting Idiom** | Switch between **`overcast_daylight`** (`Y 125–175`, diffused `6500K`), **`golden_hour_exterior`** (`14°` `3600K` sun + `8200K` sky + Mie haze), **`tactile_editorial`** (`5600K` north softbox + cotton plinth), and **`wet_noir_ar`** (`Y 42–82`, blurred wet asphalt + mist). | Pass `guard_v3_physical_realism.py --style <idiom>` (`0` dark-monoculture regressions). |
| **4** | `#variation-axes/material-pbr-swap` | **Physical Material & Optical Medium Swap** | Swap real CC0 Poly Haven / AmbientCG 2K PBR stacks: lime plaster, oiled white oak, matte terracotta, porous travertine, bead-blasted aluminum, aged bronze, soda-lime glass (`n=1.52`), sapphire (`n=1.77`), or Blood thin-film anodized titanium (`31B`). | `OKLab P90 <= 0.145`; never ship albedo-only plastic or fake `opacity: 0.3` glass. |
| **5** | `#variation-axes/weathering-patina` | **3-Scale Surface Imperfection & Patina** | Layer macro dampness/dust gradients + meso porosity/wear roughness maps (`Δr >= 0.08`) + micro `12×–24×` tiled detail normals + GPU LEADR roughness broadening. | Eliminate uniform zero-variance CG sheen (`flat_blocky_ratio <= 18%`). |
| **6** | `#variation-axes/human-scale-props` | **Human-Scale Grounding & Set Dressing** | Add calibrated real-world scale anchors (stone benches, timber stools, calibration rulers, recessed floor drains, hardware fasteners, ceramic vessels) grounded flush at `Y = 0`. | `contact_grounding_score` PASS (`GTAO` + base meniscus darkening, zero floating shadows). |
| **7** | `#variation-axes/lens-personality` & `#variation-axes/blood-audio-bpm` | **Cinema Lens Optics & Adaptive Blood Audio** | Vary focal length (`35 mm` documentary / `50 mm` architectural / `85 mm` product portrait), DOF bokeh, restrained halation, print LUT, and Blood-Wasm audio genre/BPM/stems (`26A`/`27A`/`29B`). | `FOV 26°–44°`, `bloom <= 0.35`, `-14/-16 LUFS`, `TP <= -1.5 dBFS`, `sub120 >= 0.85`, **0 robotic TTS**. |

---

## 3. Combinatorial Design Matrix (Fast Variety Generator)

Pick one row from each column to define an instant, collision-free fork brief:

- **Idiom:** `overcast_daylight` · `golden_hour_exterior` · `tactile_editorial` · `wet_noir_ar`
- **Primary Form Driver:** `Blood Arch Mesh (27C)` · `Catmull-Clark SubD / SDF (31C)` · `Combinatorial Vertex Lattice (37A)` · `Watertight STL Solid (29B)` · `Blender 5.3.1 Asset DB (29C)` · `Lawful NASA/Khronos GLB (28A)`
- **Signature Material Pair:** `Lime Plaster + White Oak` · `Carved Travertine + AR Bronze` · `Bead-Blasted Aluminum + 32 mm Soda-Lime Glass` · `Honed Basalt + Thin-Film Titanium + Sapphire`
- **Audio / Motion Layer:** `Blood Space Ambient 72 BPM (27A)` · `Blood Kyoto Lofi Rhodes 82 BPM (27A)` · `Blood Drift Phonk 132 BPM (26A)` · `Blood 8-SFX Soundboard (29B)` · `Silent Still Editorial Plate`

---

## 4. Five-Line Failure Checklist (Reject & Fix Before Handoff)

1. White 1-px streaks along curved bevels or rims? -> Increase `arGrazingDamp` (`0.45 -> 0.65`) and `edgeFeatherStrength` (`0.35 -> 0.55`) in `cinema_core_v3_optics.js`.
2. Floor looks like a dry pinhole mirror? -> Raise anisotropic vertical blur (`uReflectionBlurScale`) and break continuity with a variable dry/wet puddle mask (`AP-R19`).
3. Object base looks pasted-on or glowing? -> Add a `3 mm` recessed shadow gap and strengthen base contact-meniscus darkening (`AP-R22`).
4. Glass looks milky or flat? -> Switch off `transparent: true` opacity tricks; set `transmission: 1.0`, `thickness: 0.032`, `ior: 1.52`, and Beer-Lambert `attenuationColor` (`AP-R20`).
5. Bright daylight scene looks washed out or low-contrast? -> Add dark negative-fill bounce flags and deepen crevice `GTAOPass` radius rather than darkening the sky back into noir (`AP-R21`).
