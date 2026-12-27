# Multilayer, Combinatorial Variation & Dual-Tier Privacy Architecture

This document presents the unified public systems architecture connecting the three flagship pillars of the **Teleion / ThatAITechGuy** open-source suite:

1. **Radically Flexible Layer-Between-Layer (LBL) Scene Graph** (`teleion-neural-scene-lab`, `teleion-omnilayer-look-studio`, `teleion-game-rendering-lexicon`)
2. **Combinatorial Variation Factory & Custom Harness Scaffolder** (`teleion-variation-factory`, `teleion-phonk-cinema-studio`, `teleion-public-data-and-story-lab`)
3. **Dual-Tier Privacy-Firewalled Intel Loop & Publisher Gate** (`teleion-mac-ops-and-backup-kit`, `teleion-research-and-templates-hub`, `teleion-open-showcase`)

---

## 1. Radically Flexible Layer-Between-Layer (LBL) Architecture

Conventional video and 3D pipelines hard-code a brittle foreground/background split or flatten edits destructively into screen pixels. The **Layer-Between-Layer** model keeps appearance, depth, semantic mattes, tissue physics, neural material shaders, and stereo projection on orthogonal channels so any intermediate sublayer `L_{k + 0.5}` can be inserted, measured, edited, or swapped without breaking geometry or temporal lock.

### Core Invariants

1. **Calibrated Camera Setpoint Lock (`yaw = 0 deg, pitch = 0 deg`):** Preserves an objective pixel-space reference frame (`SSIM`, `PSNR`, `MAE`, `Sobel Edge`) before and after every sublayer edit.
2. **T-Junction-Free Balanced-Fan Quadtree (`256x256` base, adaptive `L3-L7`):** Allocates triangles where Laplacian detail, silhouette edges, and residual energy concentrate while guaranteeing zero cracks across level transitions.
3. **UV / Quadtree-Stable Coordinate Anchoring:** Stores painted polygon overrides in normalized UV triangles `[[u0,v0],[u1,v1],[u2,v2]] in [0,1]^2` instead of transient triangle IDs, ensuring dynamic mesh subdivision never corrupts edits.
4. **Silhouette & Mask Bleed Guardrails:** Evaluates screen-space derivatives before alpha discard and multiplies bloom/scattering/recolor kernels by target 6-class semantic masks (`hair`, `body`, `face`, `clothing`, `other`, `background`) — verified at `0` protected pixels altered across `279,217` editable pixels in the Basalt neural material study.
5. **Explicit Disocclusion & Temporal Cut Controls:** Tracks forward/backward round-trip warp error, invalidates history buffers on hard cuts, and applies horizontal/Telea background occlusion-fill (`0.0%` post-inpaint disocclusion in VR DIBR stereo).

```mermaid
flowchart TD
    subgraph IN["1. Multi-Modal Source & Telemetry Ingress"]
        RGB["Calibrated RGB Frames (30 Hz)"]
        DEPTH["Guided Depth Stream (10 Hz uint16)"]
        SEG["6-Class Semantic Masks (5,047 Lossless PNGs)"]
        GIS["Public GIS / Telemetry (USGS DEM, NWS, AIS, ATC)"]
    end

    subgraph GEO["2. Canonical Geometry & Coordinate Frame"]
        QT["Balanced-Fan Quadtree (256x256, L3-L7, Zero Cracks)"]
        UV["Normalized UV Polygon Anchor Store [0,1]^2"]
        EDGE["Edge-Confidence & Occlusion Risk Map"]
    end

    subgraph LBL["3. Arbitrary Layer-Between-Layer Stack"]
        L0["L0: Background Plate + Horizontal/Telea Occlusion Fill"]
        L1A["L1a: Subskin & Soft-Tissue Elasticity (Kinematic / Spring / Lag)"]
        L1B["L1b: Skin Micro-Detail & Subsurface Scattering"]
        L1C["L1c: Hair Physics, Lift & Selective Bloom"]
        L1D["L1d: Wardrobe Recolor, Iridescence & Neural Materials"]
        L2["L2: UV-Stable Per-Polygon Brush & Bilinear Neural Heads"]
        L3["L3: Ortho-Stereo DIBR, Full-SBS 3D & WebXR Projection"]
    end

    subgraph QA["4. Objective Setpoint Verification"]
        MET["Metrics Gate (SSIM 0.9775, PSNR 34.71 dB, Stereo 37.31 dB)"]
        OUT["Zero-CDN HTML Studios + Compact Proof Clips + JSON Presets"]
    end

    RGB --> QT
    DEPTH --> QT
    SEG --> EDGE
    DEPTH --> EDGE
    QT --> L0
    L0 --> L1A
    L1A --> L1B
    L1B --> L1C
    L1C --> L1D
    SEG --> L1C
    SEG --> L1D
    UV --> L2
    L1D --> L2
    EDGE --> L2
    L2 --> L3
    L3 --> MET
    MET --> OUT
    GIS --> OUT
```

---

## 2. Combinatorial Variation Factory Architecture

Instead of treating visual looks, physical worlds, procedural audio, and multi-platform story pacing as disconnected silos, **Teleion Variation Factory** models creative production as a **seeded, schema-validated combinatorial matrix** that also scaffolds new domain harnesses on demand.

```mermaid
flowchart LR
    SEED["Deterministic Seed + Provenance Digest"] --> VIS["24-Preset Visual Look Playground"]
    SEED --> WLD["12-Biome World & Alternate-Physics Studio"]
    SEED --> AUD["12-Genre Audio Variation Deck (-14 LUFS)"]
    SEED --> STY["6-Profile Multi-Platform Story Transformer"]

    VIS --> CRIT["Allowance-Aware Fidelity Critic (6 Profiles)"]
    WLD --> CRIT
    AUD --> CRIT
    STY --> CRIT

    CRIT -->|"PASS / GOLD / PLATINUM"| EXP["Exportable JSON Recipes + Zero-CDN HTML Studios"]
    CRIT -->|"FAIL / ANTI-SLOP"| MUT["Bounded Parameter Mutation Loop"]
    MUT --> VIS

    SCAF["Custom Harness Scaffolder"] -->|"Generates"| NEW["New Python CLI Harness + Provenance Tests + SKILL.md"]
```

### Cross-Suite Interoperability Contracts

| Producer | JSON / File Contract | Downstream Consumers |
|---|---|---|
| `teleion-variation-factory` | Visual look JSON preset recipes | `teleion-neural-scene-lab`, `teleion-omnilayer-look-studio`, `teleion-game-rendering-lexicon` |
| `teleion-phonk-cinema-studio` | 5-stem WAV + `-14 LUFS` mastered beds | `teleion-neural-scene-lab` (Audio-Mesh & comparison renders), `teleion-public-data-and-story-lab` |
| `teleion-public-data-and-story-lab` | Validated `StoryPackage` (`story.json` + `provenance.json`) | `teleion-variation-factory` (6-profile multi-platform transformer) |
| `teleion-media-and-comfy-workbench` | Verified PBR normal/depth maps + ComfyUI v0.4 graphs | `teleion-neural-scene-lab`, `teleion-omnilayer-look-studio` |
| `teleion-game-rendering-lexicon` | 2,918-term lexicon + 239 synonym clusters + SIREN GLSL | Shader authors, prompt studios, and agent skills across all graphics repos |

---

## 3. Dual-Tier Privacy-Firewalled Intel Loop & Publisher Gate

Public open-source collaboration and private workstation memory must **never** share a mutable data path. The Teleion Dual-Tier Architecture enforces a strict one-way security firewall separating local private recall from public GitHub and `intel.teleionlabs.com` publishing.

```mermaid
flowchart LR
    subgraph T1["Tier 1: Strictly Local Private Org Brain (Never Published)"]
        PRIV["Local Notes, Private Logs, Work-Intake & Catalogs"]
        MCP["intel_local.py (Zero-Dep Stdio MCP Server)"]
        BACKUP["Copy-Only rclone Checksum Offload (media-offload)"]
        PRIV --> MCP
        PRIV -.->|"Encrypted / Private Remote Only"| BACKUP
    end

    subgraph FW["Mandatory Air-Gap & Multi-Stage Sanitizer Firewall"]
        SAN["sanitizer.py (--strict-paths, < 1.8 MiB, 0 Secrets/PII)"]
        REV["review_draft.py (Offline Source & Numeric Anchor Check)"]
        DEDUP["dedup.py (3-Source Cross-Workstream Deduplicator)"]
        CHK["POST /bits/check (Non-Saving Schema Validation)"]
        SAN --> REV --> DEDUP --> CHK
    end

    subgraph T2["Tier 2: 100% Public Knowledge & Open-Source Release"]
        GH["12 Public GitHub Repos (ThatAITechGuy/*)"]
        PAGES["GitHub Pages Showcase (teleion-open-showcase)"]
        FEED["Public graph/items.jsonl + Typed Graph Weaver Edges"]
        INTEL["intel.teleionlabs.com Public Commons"]
    end

    T1 -.->|"BLOCKED: Never Crosses Firewall"| FW
    PUBSRC["Curated Public Code, Benchmarks & Public URLs"] --> SAN
    CHK -->|"0 BLOCK Violations"| GH
    CHK -->|"0 BLOCK Violations"| PAGES
    CHK -->|"0 BLOCK Violations"| FEED
    FEED --> INTEL
```

### Firewall Policy Enforcement Table

| Layer | What Is Blocked Automatically | Enforcement Mechanism |
|---|---|---|
| **Secrets & Credentials** | `sk-`, `ghp_`/`gho_`/`github_pat_`, `AIza`, `AKIA`/`ASIA`, `xox*`, `hf_`, PEM private keys, hardcoded Bearer/OAuth tokens, signed URLs | `sanitizer.py` regex gate + `21` unit tests |
| **Personal & Private PII** | Personal email domains, private Google Drive/Docs links, US SSNs, contact suppression spreadsheets, private chat directories | `sanitizer.py` + `pii_firewall.py` |
| **Local Path Hygiene** | Hardcoded macOS home paths, symlinks escaping repo root, `.env`, `.sqlite`/`.db`, `private/`, `state/`, `credentials/` | `sanitizer.py --strict-paths` + `verify_showcase.py` |
| **Binary & Media Limits** | Files `> 1.8 MiB` in public showcase (`15 MiB` hard ceiling), multi-GB renders (`.mp4`, `.mov`, `.wav`, `.zip`, `.safetensors`, `.ckpt`) | `sanitizer.py --max-mb 1.8` + `.gitignore` |
| **Claim & Graph Integrity** | Undated generalities, URLs inside `connections[].why`, float edge strengths, dangling targets, duplicate IDs, mismatched SHA-256 shards | `review_draft.py` + `verify_showcase.py` + `POST /bits/check` |
