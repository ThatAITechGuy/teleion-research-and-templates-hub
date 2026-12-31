# Drop-In Pickup & Fork Briefing — ChatGPT GPT Astra 6.3

*Paste this entire document (or attach it alongside `$HOME/NORTH_STAR.md`) to start a ChatGPT GPT Astra 6.3 session cleanly where Teleion Phases 1–37 left off.*

---

## 1. Mission & Current Verified State (`Phases 1–37`)

You are continuing **Teleion Labs'** creative, 3D, Blood-Wasm, Rust-infra, and open-research workspace under `$HOME` (`$HOME/NORTH_STAR.md` is canonical strategy: never frame strategy around selling Teleion Labs; strictly enforce `MLS Grid AI Use Addendum §§ 1(d) & 3`).

**What is already built, live-verified, and ready to fork (zero-copy!):**
- **`21` Compiled Blood `v0.0.28` Zero-Import `.wasm` Engines** (`$HOME/.cache/understory-blood/0.0.28/blood`, `0` Wasm imports across every module): Phonk DAW (`26A`), Vision Stylizer/GD Learner (`26B`), 3D Phonk Factory (`26C`), Multi-Genre 4-Stem Synth (`27A`), 3-PDE Cymatics/Fluid (`27B`), Procedural Architecture (`27C`), Colonial Viper 6-DOF Flight (`28B`), Watertight Manifold `.STL` + 8-SFX Forge (`29B`), Unity-API Core (`30A`), WebGL2/Zero-GPU Software Rasterizer `BloodGL` (`30B`, `93.53/100`), Scrapers/PII/BM25/SHA-256 (`31A`), Spectral Photon Path Tracer (`31B`, `93.16/100` Guard v2 / `93.00` Guard v3), Catmull-Clark Polygon + Guard v2 Pixel Critic (`31C`), Airtable & OCI Twin Cores (`33C`), FFmpeg Codec/EBU R128 (`34A`), Profiler/CV/SAH-BVH (`34B`), `AP-R17` Edge-Glare Optics (`35A`/`35C`), and Anti-Goodhart `Guard v3` (`36A`) — plus Wave `37A` Combinatorial Vertex AI Selector and Wave `38A` Multi-Realm Portal Game.
- **`2` Native Apple Silicon ARM64 Rust 1.100.1 Infra Binaries:** `TeleionBase` (`33A`, Airtable relational DB + Formula AST + WAL + Grid/Kanban/Gallery) and `TeleionBox` (`33B`, OCI v1.1 image builder + FIPS 180-4 SHA-256 store + tamper check + sandbox + DAG supervisor).
- **Physical Realism Optics & Anti-Goodhart Critics (`Phases 35–36`):**
  - Drop-in Three.js r188 `AP-R17` optics: `$HOME/projects/phase35-atmosphere-ar-edge-optics-20261231/optics_core_v3/cinema_core_v3_optics.js` (Kaplanyan-Tokuyoshi specular AA, AR grazing damp, volumetric Mie shafts, soft-knee edge feathering; `-100%` harsh white edge glare!).
  - Anti-Goodhart `Guard v3`: `$HOME/projects/phase36-physical-realism-thickness-refraction-styles-20261231/guard_v3_physical_realism/guard_v3_physical_realism.py` (`--style auto|overcast_daylight|golden_hour_exterior|tactile_editorial|wet_noir_ar`).
  - Canonical Playbook (`AP-R17`–`AP-R22`): `$HOME/projects/phase36-physical-realism-thickness-refraction-styles-20261231/TELEION_PHYSICAL_REALISM_AP_R17_R22_PLAYBOOK.md`.
- **Ecosystem Atlases, Vaults & Media:** `64/64` Sci-Fi 3D Vault + `12` lawful NASA/Khronos `.glb` (`1.75M` tris), `174`-entry Game Dev/Blender/SFX/3D-Print Atlas (`163` live HTTP `200`), `13+` Voiced & Captioned Master Films (`Vol. 1–4`, `0` robotic TTS), B-Roll & Music Archives, and `70` live `intel.teleionlabs.com` bits + `115/115` Graph Weaver enrichments.

---

## 2. How to Discover & Fork Any Project Safely (Zero-Copy)

Never edit upstream projects in place or copy multi-GB assets. Always discover via tags and scaffold an isolated sibling fork:

```bash
cd "$HOME/TELEION_CROSS_AGENT_FORK_SYSTEM"

# Refresh live registry if new Blood/Rust builds landed
python3 -B build_tag_registry.py --self-test

# Query by any combination of the 8 tag namespaces (see TAG_TAXONOMY.md)
python3 -B fork_teleion_variant.py query --tag '#domain/visual-3d' --tag '#optics/cinema-core-v3'
python3 -B fork_teleion_variant.py inspect w36c_four_style_studio

# Create a collision-free fork workspace (mounts parent read-only at /parent/)
python3 -B fork_teleion_variant.py fork \
  --from w36c_four_style_studio \
  --agent astra-6.3 \
  --variant <your-kebab-slug> \
  --style <overcast_daylight|golden_hour_exterior|tactile_editorial|wet_noir_ar> \
  --out "$HOME/projects/fork-<your-kebab-slug>"

# Verify static, HTTP 206, Wasm MIME, antipattern, sanitizer & Guard v2/v3 gates
python3 -B "$HOME/projects/fork-<your-kebab-slug>/verify_fork.py" --self-test
python3 -B "$HOME/projects/fork-<your-kebab-slug>/verify_fork.py" --image renders/hero.png --style overcast_daylight
```

---

## 3. Non-Negotiable Quality, Realism & Host-Safety Contracts

1. **`AP-R17`–`AP-R22` (Anti-Goodhart Physical Realism):**
   - `edge_white_glare_ratio <= 3.5%` (target `<= 2.5%`), `highlight_clip_ratio <= 0.8%` (`<= 0.4%`), `OKLab P90 <= 0.145`.
   - Solid physical thickness (`>= 18–42 mm` glass, `>= 25 mm` beveled returns, `>= 150 mm` recessed reveals, `2–5 mm` shadow gaps — ZERO `DoubleSide` paper shells).
   - Roughness-blurred, capillary-rippled, contact-occluded wet reflections (ZERO sharp pinhole chrome-mirror floors).
   - Thick glass uses `transmission: 1.0`, physical `ior` (`1.45–2.42`), Beer-Lambert `attenuationColor`/`attenuationDistance`, and dispersion (ZERO milky `opacity: 0.3` sheets).
   - Break dark-obsidian monoculture: score each scene against its declared `Guard v3` style idiom (`overcast_daylight`, `golden_hour_exterior`, `tactile_editorial`, or `wet_noir_ar`) AND visually inspect Hero 3/4 + 3 macro crops by eye!
2. **`QV-01`–`QV-12` (Quality & Useful Variables):**
   - Every studio exposes `>= 8` real interactive useful controls (verified via DOM mutation, not decorative dead sliders), uses `request_queue_size = 128`, HTTP `206` Range, exact `Content-Type: application/wasm`, **`0` external CDNs**, **`0` `backdrop-filter` over canvas**, **`0` robotic OS TTS** (`say`/`espeak`/`pyttsx3`/`gTTS`/`SAPI`/`speechSynthesis` permanently banned), `-14.0` or `-16.0 LUFS` (`TP <= -1.5 dBFS`, `sub120 >= 0.85`), `0` hardcoded home-dir leaks, `0` `__pycache__`.
3. **Host, Disk & Multi-Agent Guardrails:**
   - Verify `df -h / >= 10 GiB` free before heavy renders; abort if `< 5 GiB`.
   - **Strictly 1 heavy renderer host-wide** (Chrome Metal, FFmpeg encode, or Blender Cycles Metal); claim a serialized baton (`$HOME/CODEX_ASTRA_HANDOFF_2026-12-30/run_astra_jobs.py` or swarm `@triage-ops`) before rendering.
   - **NEVER touch:** `$HOME/Documents/Visual-Offload-20261229/STOP`, `~/.gitconfig`, `$HOME/.codex/AGENTS.md`, `$HOME/GEMINI.md`, `$HOME/NORTH_STAR.md`, `world-atlas.json`, `$HOME/projects/teleion-research/state/`, or live `Studio-Rclone` uploads. Never run `git push` without explicit user profile approval per `$HOME/GITHUB_PROFILES.md`.

---

## 4. `20` Concrete High-Leverage Fork & Variety Briefs Ready to Execute

Pick any brief below, run the listed `fork` parent + style, apply the **Frozen Reality Anchor + 7 Mutable Axes** cookbook (`04_VARIATION_AND_REALISM_RECIPES.md`), and ship!

| # | Fork Variety Idea | `--from` Parent ID | `--style` Idiom | Primary Variation Axes |
|---:|---|---|---|---|
| **01** | **Overcast Nordic Brutalist Basilica** — re-light Blood Arch Mesh (`27C`) into diffused Scandinavian daylight w/ lime plaster & white-oak pews | `w27c_blood_architecture` | `overcast_daylight` | `4-idiom-lighting`, `material-pbr-swap`, `structural-grammar` |
| **02** | **Fixed `AP-R19` Wet-Noir Blood Phonk Tunnel** — upgrade `26C`'s `97.28` tunnel from mirror-floor (`WARN_V3`) to roughness-blurred capillary rain asphalt + `cinema_core_v3` | `w26c_blood_3d_phonk_factory` | `wet_noir_ar` | `lens-personality`, `weathering-patina`, `blood-audio-bpm` |
| **03** | **Tactile Editorial Horology Macro Catalog** — re-stage `22D` Flying Tourbillon on 600gsm cotton plinth under north-window softbox (`AP-R17` zero highlight clip) | `w22_horology_tourbillon` | `tactile_editorial` | `4-idiom-lighting`, `lens-personality`, `weathering-patina` |
| **04** | **Golden-Hour Travertine Cymatics Courtyard** — move `27B` Blood Gray-Scott/Chladni resonator into `14°` Mediterranean limestone sunlight + dusty Mie haze | `w27b_cymatics_fluid_lab` | `golden_hour_exterior` | `4-idiom-lighting`, `material-pbr-swap`, `structural-grammar` |
| **05** | **Emerald Soda-Lime Fluted Glass Conservatory** — expand `36B` thick-glass Beer-Lambert lab into a full walkable sunlit atrium with cast refracted parallax | `w36b_thick_glass_lab` | `overcast_daylight` | `structural-grammar`, `material-pbr-swap`, `human-scale-props` |
| **06** | **Golden-Hour Aerospace Hangar Cutaway** — graft `cinema_core_v3_optics.js` + `AP-R17` AR grazing damp onto `23B` Meridian M201 Alpenglow jet | `w23_meridian_cutaway_v2` | `golden_hour_exterior` | `lens-personality`, `weathering-patina`, `human-scale-props` |
| **07** | **Tactile Industrial Camera & Audio Monolith** — fork `36C` S3 Editorial into a 3-product Rams/Leica hardware catalog with 32 mm mineral glass & knurled dials | `w36c_four_style_studio` | `tactile_editorial` | `structural-grammar`, `material-pbr-swap`, `weathering-patina` |
| **08** | **Zero-GPU Pure-Blood Spectral Jewelry Bench** — extend `31B` `blood_photon_materials.wasm` with opal thin-film + emerald Beer-Lambert + brushed platinum | `w31b_photon_materials` | `tactile_editorial` | `material-pbr-swap`, `lens-personality` |
| **09** | **Daylight Museum Showcase for NASA 3D Vault** — re-stage `28A`'s `12` NASA/Khronos `.glb`s (`1.75M` tris) inside a bright daylight aerospace gallery | `w28a_scifi_vault` | `overcast_daylight` | `4-idiom-lighting`, `human-scale-props`, `lens-personality` |
| **10** | **Parametric 3D-Printable Mechanical Gear Clockwork** — fork `29B` STL/SFX Forge to emit interlocking planetary gear trains + detent click SFX (`0` naked edges) | `w29b_stl_sfx_forge` | `tactile_editorial` | `structural-grammar`, `material-pbr-swap`, `blood-audio-bpm` |
| **11** | **Catmull-Clark Organic Ceramic Vessel Series** — fork `31C` `blood_polygon_pixel.wasm` to sculpt & `.STL`-export 6 creased stoneware silhouettes | `w31c_polygon_pixel` | `overcast_daylight` | `structural-grammar`, `weathering-patina` |
| **12** | **Combinatorial Acoustic Concert Shell** — fork `37A` Combinatorial Vertex AI Selector to evolve timber-ribbed acoustic halls from 2D section blueprints | `w37a_combinatorial_vertex_studio` | `golden_hour_exterior` | `combinatorial-vertex`, `blueprint-sdf`, `structural-grammar` |
| **13** | **Split-Wipe Editorial vs Wet-Noir Look-Dev Comparator** — fork `35B` to compare `S1 Daylight` vs `S4 Wet-Noir` live on the same geometry & camera | `w35b_atmosphere_ar_studio` | `tactile_editorial` | `4-idiom-lighting`, `lens-personality` |
| **14** | **Pure-Blood Zero-GPU Orbital Physics Short** — fork `32A` Zero-GPU Capstone to choreograph a 3-body satellite sling + Blood Synthwave `27A` stem score | `w32a_zero_gpu_capstone` | `wet_noir_ar` | `blood-audio-bpm`, `lens-personality`, `genre-style-presets` |
| **15** | **Unity-API Procedural Puzzle Sandbox** — fork `30C` `Blood-Engine-Studio` into a raycast-mirror/physics-lever playable level exporting `.bloodscene.json` | `w30c_blood_engine_sdk` | `tactile_editorial` | `structural-grammar`, `human-scale-props` |
| **16** | **Ambient Japanese Rain & Cedar Multi-Stem DAW** — fork `27A` Multi-Genre Forge with pentatonic koto/rhodes/rain-foley stems (`-16.0 LUFS`, `sub120 >= 0.98`) | `w27a_multigenre_forge` | `overcast_daylight` | `blood-audio-bpm`, `genre-style-presets` |
| **17** | **Blender 5.3.1 Mediterranean Architectural Kit** — fork `29C` Blender Asset DB to build 6 carved travertine & bronze architectural modules + 24-angle dump | `w29c_blender_asset_db` | `golden_hour_exterior` | `structural-grammar`, `weathering-patina`, `material-pbr-swap` |
| **18** | **TeleionBase Creative Shot-List & Guard v3 Tracker** — fork `33A` Rust `TeleionBase` pre-seeded with shot lists, `Guard v3` scores & auto-calculated pass formulas | `w33a_teleion_base_rust` | `tactile_editorial` | `genre-style-presets` |
| **19** | **TeleionBox Reproducible Render-Worker Bundles** — fork `33B` Rust `TeleionBox` to package deterministic `Teleionfile` recipes for Blood Wasm CI verification | `w33b_teleion_box_rust` | `tactile_editorial` | `genre-style-presets` |
| **20** | **Voiced Vol. 5 Documentary: Physical Realism & Guard v3** — fork `27D` Voiced Theater to produce an EN+ES narrated mini-doc contrasting `Guard v2` vs `Guard v3` | `w27d_voiced_vol4` | `golden_hour_exterior` | `blood-audio-bpm`, `lens-personality`, `4-idiom-lighting` |
