# Teleion Tag Taxonomy (`8` Namespaces)

**Generated:** `2026-12-31T19:37:50Z` by `build_tag_registry.py` · **Registry:** `TELEION_PROJECT_TAGS.json`  
**Indexed:** `216` entries = `64` curated flagships (`64` on disk) + `22` live-scanned Blood engines (`22` zero-import) + `2` Rust binaries + `128` legacy organizer items · `75` distinct tags in use.

## Rules

1. A tag is `#<namespace>/<value>`. Only values listed below are valid; `build_tag_registry.py --self-test` rejects anything else.
2. Every entry carries at least one `#domain/*`, one `#fork-policy/*`, one `#agent-origin/*`, and one `#output/*` tag.
3. `tag_confidence: curated` means a human/agent assigned the tags; `section-derived` means they were inferred from the organizer section and path keywords. Treat the second kind as hints.
4. To add a value: add it to `TAXONOMY` in `build_tag_registry.py` with a one-line meaning, re-run the builder, and commit the regenerated JSON and this file together.
5. Query with `python3 -B fork_teleion_variant.py query --tag <tag> [--tag <tag2>]` (AND) or `--any` (OR).

## `#domain/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#domain/visual-3d` | 104 | Real-time or offline 3D scenes, look-dev studios, hero renders |
| `#domain/phonk` | 16 | Phonk music, Phonk visual worlds and Phonk factories |
| `#domain/audio-dsp` | 18 | Music synthesis, stems, mastering, SFX and audio QA |
| `#domain/game-engine` | 8 | Playable games, ECS runtimes, physics and game loops |
| `#domain/webgl-raster` | 4 | WebGL2-compatible state machines and software rasterizers |
| `#domain/photon-materials` | 3 | Spectral path tracing and physically based materials science |
| `#domain/polygon-cad` | 9 | Procedural meshes, subdivision, SDF polygonizers, CAD geometry |
| `#domain/3d-print-stl` | 5 | Watertight manifold solids and slicer-ready STL/3MF output |
| `#domain/ffmpeg-media` | 2 | Codec math, filtergraphs, containers and broadcast audio metering |
| `#domain/profiler-cv` | 4 | Instrumentation profilers and computer-vision / image analysis |
| `#domain/airtable-db` | 4 | Relational table stores, formula engines and multi-view data studios |
| `#domain/oci-docker` | 4 | OCI image building, content-addressed stores, sandboxes, supervisors |
| `#domain/scifi-vault` | 3 | Sci-fi lore assets, Battlestar-inspired fleets and open 3D vaults |
| `#domain/voiced-cinema` | 4 | Voiced, word-captioned broadcast films and theaters |
| `#domain/intel-graph` | 3 | intel.teleionlabs.com bits, Graph Weaver edges, scrapers and retrieval |
| `#domain/combinatorial-ai` | 2 | Combinatorial over-generation with learned selectors |
| `#domain/stylizer-video` | 6 | Pixel/video stylizers, recreation labs and multi-style factories |
| `#domain/design-system` | 4 | Graphic design, typography, UI motion and editorial systems |
| `#domain/optics-qa` | 16 | Optical realism critics, glare/edge fixes and quality gates |
| `#domain/broll-archive` | 8 | Indexed B-roll and music archives with zero-copy playback |
| `#domain/research-atlas` | 14 | Curated research bibles, ecosystem atlases and surveys |
| `#domain/ops-dashboard` | 34 | Command centers, CLIs, health checks and handoff indexes |
| `#domain/storefront` | 1 | Asset packaging and monetization tooling |

## `#runtime/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#runtime/blood-wasm-zero-import` | 46 | Compiled Blood v0.0.28 -> wasm32 with 0 Wasm imports |
| `#runtime/rust-native-arm64` | 5 | Native Apple Silicon ARM64 Rust binaries (std-only) |
| `#runtime/threejs-r188` | 23 | Three.js r188 browser studios (cinema_core_v2/v3 stack) |
| `#runtime/blender-5.3-metal` | 7 | Headless Blender 5.3.1 bpy / Cycles Metal pipelines |
| `#runtime/python-stdlib` | 41 | Python 3 standard-library tooling, servers and verifiers |
| `#runtime/node-esm` | 23 | Node.js ESM bridges, self-tests and exporters |

## `#style/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#style/overcast-daylight` | 3 | AP-R21 S1 bright diffused Scandinavian daylight |
| `#style/golden-hour` | 2 | AP-R21 S2 low warm sun + cool fill exterior telephoto |
| `#style/tactile-editorial` | 5 | AP-R21 S3 north-window industrial / print editorial |
| `#style/wet-noir-ar` | 3 | AP-R21 S4 anamorphic wet-noir with AP-R17..R20 fixes |
| `#style/cel-pbr` | 1 | Cel-shaded PBR / anime-adjacent look |
| `#style/brutalist-arch` | 3 | Brutalist concrete, travertine and architectural light |
| `#style/horology-macro` | 1 | Macro horology, precision mechanisms and jewelry-grade metals |
| `#style/scifi-bsg` | 4 | Sci-fi fleets, hangars and Battlestar-inspired worlds |
| `#style/phonk-nocturne` | 2 | Nocturnal Phonk tunnels, viaducts and drift worlds |
| `#style/oled-ambient` | 2 | OLED-safe ambient loops and wallpapers |

## `#optics/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#optics/cinema-core-v2` | 16 | AgX + hardware GTAO + Kodak 2383 + LEADR stack |
| `#optics/cinema-core-v3` | 3 | cinema_core_v3_optics.js AP-R17 drop-in optics |
| `#optics/guard-v2` | 26 | Canonical guard_v2.py visual fidelity gate |
| `#optics/guard-v3` | 7 | Anti-Goodhart Guard v3 physical-realism critic |
| `#optics/ap-r17-ar-glare-free` | 8 | AR grazing damp + edge feathering + atmosphere |
| `#optics/ap-r18-thick-solid` | 6 | Closed thick solids, beveled returns, shadow gaps |
| `#optics/ap-r19-blurred-reflections` | 3 | Roughness-blurred, contact-occluded reflections |
| `#optics/ap-r20-beer-lambert` | 4 | Thick-glass Beer-Lambert absorption, IOR, TIR, dispersion |
| `#optics/zero-gpu-software` | 5 | Rendered entirely on CPU inside compiled Blood Wasm |

## `#variation-axes/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#variation-axes/combinatorial-vertex` | 2 | Vertex super-graph over-generation + selection |
| `#variation-axes/structural-grammar` | 4 | Bays, ribs, spans, louvers and structural rhythm |
| `#variation-axes/weathering-patina` | 1 | Wear, patina, dust and roughness breakup |
| `#variation-axes/4-idiom-lighting` | 5 | Switch between the 4 AP-R21 lighting idioms |
| `#variation-axes/human-scale-props` | 1 | Scale references, props and set dressing |
| `#variation-axes/lens-personality` | 6 | Focal length, DOF, halation and print LUT choices |
| `#variation-axes/blood-audio-bpm` | 7 | BPM, genre, stems and Blood-synthesized scores |
| `#variation-axes/blueprint-sdf` | 2 | 2D parametric blueprints encoded as SDFs |
| `#variation-axes/genre-style-presets` | 3 | Named look/genre presets in a factory |
| `#variation-axes/material-pbr-swap` | 6 | Material, finish and PBR stack substitution |

## `#fork-policy/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#fork-policy/fork-safe-zero-copy` | 214 | Fork by mounting the parent read-only; never copy heavy binaries |
| `#fork-policy/read-only-git-upstream` | 2 | Parent has its own git history; never write inside it |
| `#fork-policy/shared-baton-required` | 33 | Heavy Chrome/ffmpeg/Blender proofs need a serialized render baton |

## `#agent-origin/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#agent-origin/antigravity` | 204 | Built by Antigravity swarm workers |
| `#agent-origin/codex` | 4 | Built by Codex CLI sessions |
| `#agent-origin/gemini` | 0 | Built by Gemini sessions |
| `#agent-origin/dual-rust-blood` | 8 | Rust host + Blood core dual-runtime work |
| `#agent-origin/claude` | 0 | Built by Claude Code / Claude sessions (fork origin) |
| `#agent-origin/chatgpt-astra` | 0 | Built by ChatGPT GPT Astra 6.3 sessions (fork origin) |

## `#output/*`

| Tag | Entries | Meaning |
|---|---:|---|
| `#output/interactive-html` | 88 | Offline interactive HTML studio (0 CDNs) |
| `#output/mp4-broadcast` | 52 | Broadcast-mastered H.264 MP4 deliverables |
| `#output/wasm-c11` | 44 | Zero-import .wasm + generated C11 ABI header |
| `#output/native-binary` | 4 | Native executable |
| `#output/stl-manifold` | 5 | Watertight binary STL / OBJ exports |
| `#output/glb-mesh` | 3 | glTF 2.0 .glb meshes |
| `#output/m4a-wav-stems` | 4 | Mastered M4A/WAV tracks, stems and SFX |
| `#output/intel-bits` | 1 | Live intel.teleionlabs.com bits or Graph Weaver edges |
| `#output/markdown-doctrine` | 32 | Canonical markdown doctrine, playbooks and guides |
| `#output/json-catalog` | 22 | Machine-readable JSON catalogs and receipts |
| `#output/cli-tool` | 14 | Command-line tools, launchers and helper scripts |

