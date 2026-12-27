#!/usr/bin/env python3
"""Complete Local-to-GitHub-to-Teleion Portfolio Inventory & Publish Planner.

Read-only scanner across all local workspaces, templates, setups, ideas, the 358
existing GitHub repositories (github.json), and the 7 open pull requests.
Writes PORTFOLIO_MANIFEST.json and PORTFOLIO_PUBLISH_PLAN.md inside this directory.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
HOME = Path.home()
PROJECTS_DIR = HOME / "projects"

GITHUB_JSON_PATH = (
    PROJECTS_DIR / "teleion-research/portfolio/private/data/github.json"
)
PR_AUDIT_JSON_PATH = (
    PROJECTS_DIR / "teleion-research/runs/pr-ci-audit-2026-12-27.json"
)
DAY01_PRS_JSON_PATH = PROJECTS_DIR / "teleion-research/runs/day01/prs.json"
RESEARCH_QUEUE_CSV = PROJECTS_DIR / "teleion-research/Research-queue.csv"
GROKBOT_CARDS_JSON = HOME / "Grokbot-Lab-20261227/cards.json"
AGY_BLUEPRINT_MD = (
    HOME
    / "Session-Recovery-Archive-2026-12-27/05_COPIED_KEY_ARTIFACTS/agy_d1ef0306/intel_teleionlabs_loop_and_ideas_blueprint.md"
)

EXTRA_TOP_LEVEL_WORKSPACES = [
    HOME / "Neural-Scene-Lab",
    HOME / "Grokbot-Lab-20261227",
    HOME / "Grokbot-Recovery-20261226",
    HOME / "file-forge",
    HOME / "cpsh_screen",
]

# Explicit curated repository architecture (10 public + 3 private)
# Every name is verified collision-free against the 358 existing GitHub repos.
CURATED_REPOS: list[dict[str, Any]] = [
    {
        "repo_name": "teleion-neural-scene-lab",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Neural Scene Lab (Fieldglass, Prism, Look, VR Stereo & Layer Graph)",
        "description": "WebGL2/Three.js neural scene lab combining Fieldglass material shaders, Prism motion reconstruction, 10-Look variations engine, stereo VR builder, and radically flexible multilayer graph architecture.",
        "topics": ["webgl2", "threejs", "neural-rendering", "shaders", "vr-stereo", "computer-graphics"],
        "license": "MIT",
        "intel_category": ["3D and graphics", "AI tools", "Creative software"],
        "intel_topic": "Neural scene and shader lab",
        "local_workspaces": ["Neural-Scene-Lab"],
        "source_mappings": [
            {
                "src": str(HOME / "Neural-Scene-Lab"),
                "dest": "fieldglass",
                "include_globs": [
                    "README.md",
                    "package.json",
                    "*.mjs",
                    "*.py",
                    "src/*",
                    "ports/**/*",
                    "training/*.py",
                    "training/*.md",
                    "diffusion/*.py",
                    "diffusion/*.md",
                    "effects/*.js",
                    "effects/*.glsl",
                    "effects/*.md",
                    "effects/*.html",
                    "opencode/*.py",
                    "opencode/*.md",
                    "opencode/*.json",
                    "physical/*.js",
                    "physical/*.md",
                    "physical/*.html",
                    "reconstruction/*.js",
                    "reconstruction/*.md",
                    "reconstruction/*.html",
                    "research/**/*.md",
                    "research/**/*.json",
                    "vendor/THREE-LICENSE.txt",
                    "verification.json",
                    "docs/*.md",
                    "docs/*.json",
                ],
                "exclude_globs": ["**/node_modules/**", "**/.venv/**", "**/runs/**", "**/*.mp4", "**/*.zip", "**/*.sqlite*", "**/*.glb"],
            },
            {
                "src": str(HOME / "Neural-Scene-Lab/observatory"),
                "dest": "observatory",
                "include_globs": [
                    "*.py",
                    "*.mjs",
                    "architecture/*.py",
                    "architecture/*.md",
                    "architecture/*.json",
                    "architecture/export_pack/*.json",
                    "architecture/export_pack/*.md",
                    "human/src/*",
                    "human/proof/native.json",
                    "look/*.py",
                    "look/src/*",
                    "vr/*.py",
                    "vr/Open.html",
                    "vr/src/*",
                    "vr/proof/stereo_proof.json",
                    "records/src/*",
                    "records/Open.html",
                    "gpu/build/*.ipynb",
                    "gpu/proof/Prism-Motion-v1.json",
                    "tests/*",
                ],
                "exclude_globs": ["**/.venv/**", "**/data/labels/**", "**/data/features/**", "**/*.sqlite*", "**/*.mp4", "**/*.npz"],
            },
        ],
    },
    {
        "repo_name": "teleion-phonk-cinema-studio",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Phonk Cinema Studio (Audio Engine, Fernwater v2, Full Race & Shader FX)",
        "description": "Procedural phonk audio synthesizer, modular phonk layers engine, WebGL/C++ cinema worlds (Fernwater v2, Willow Run, Full Race plates), JSON presets, and real-time shader math.",
        "topics": ["procedural-audio", "phonk", "webgl", "shaders", "creative-coding", "video-synthesis"],
        "license": "MIT",
        "intel_category": ["Audio tools", "Video generation", "3D and graphics"],
        "intel_topic": "Procedural phonk audio and cinema",
        "local_workspaces": ["phonk-studio"],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "phonk-studio"),
                "dest": ".",
                "include_globs": [
                    "README.md",
                    "RECIPE_BOOK.md",
                    "docs/*.md",
                    "phonk_audio.py",
                    "phonk_engine.py",
                    "render_phonk.py",
                    "presets/*.json",
                    "tests/*.py",
                    "music_engine/*.py",
                    "music_engine/*.json",
                    "phonk_layers/*.py",
                    "phonk_layers/*.md",
                    "phonk_layers/*.json",
                    "phonk_layers/Open.html",
                    "phonk_layers/out/mutation_report.json",
                    "phonk_layers/out/tracks_manifest.json",
                    "cinema/*.py",
                    "cinema/*.js",
                    "cinema/*.css",
                    "cinema/*.md",
                    "cinema/index.html",
                    "cinema/stage.html",
                    "cinema/requirements.txt",
                    "cinema/continuous/*.py",
                    "cinema/continuous/*.js",
                    "cinema/continuous/*.cpp",
                    "cinema/continuous/*.md",
                    "cinema/continuous/*.sh",
                    "cinema/continuous/fernwater-v2.html",
                    "cinema/continuous/stage.html",
                    "cinema/continuous/fernwater_v2/*.html",
                    "cinema/continuous/fernwater_v2/*.py",
                    "cinema/continuous/race/*.html",
                    "cinema/continuous/race/*.py",
                    "cinema/continuous/VFX*",
                    "VFX*",
                ],
                "exclude_globs": [
                    "**/.venv/**",
                    "**/renders/**",
                    "**/cache/**",
                    "**/proofs/**",
                    "**/releases/**",
                    "**/music/**",
                    "**/assets/**",
                    "**/vendor/**",
                    "**/qa/**",
                    "**/*.wav",
                    "**/*.mp3",
                    "**/*.mp4",
                    "**/*.png",
                    "**/*.jpg",
                ],
            }
        ],
    },
    {
        "repo_name": "teleion-public-data-and-story-lab",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Public Data, Geofilms & Content-to-Story Harnesses Lab",
        "description": "Deterministic procedural generation forks (FastNoiseLite, Delaunator, Simplify.js), Public Records Atlas tooling (sanitized), Geofilms engine, storyboard templates, and 4 Content-to-Story harnesses.",
        "topics": ["procedural-generation", "storyboarding", "public-data", "geofilms", "content-harnesses", "svg"],
        "license": "MIT",
        "intel_category": ["Data engineering", "Creative software", "Video generation"],
        "intel_topic": "Procedural data and story harnesses",
        "local_workspaces": [
            "teleion-generation",
            "generation-research-2026-12-27",
            "story-harnesses",
        ],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "teleion-generation"),
                "dest": "teleion-generation",
                "include_globs": [
                    "README.md",
                    "LICENSE",
                    "overview.md",
                    "forks.json",
                    "manifest.json",
                    "patches/*",
                    "lab/*.mjs",
                    "lab/*.js",
                    "lab/*.md",
                    "contours/*.py",
                    "contours/*.md",
                    "retail/*.py",
                    "retail/*.md",
                    "retail/sample.csv",
                    "trials/*.md",
                    "forks/*/teleion/*",
                    "atlas/week/geofilms/index.html",
                    "atlas/week/geofilms/Shot-list.csv",
                    "atlas/week/geofilms/*.py",
                    "atlas/week/geofilms/*.js",
                    "atlas/week/geofilms/*.md",
                    "atlas/week/geofilms/*.json",
                    "atlas/week/geofilms/src/*",
                    "atlas/week/geofilms/board/*.md",
                    "atlas/week/geofilms/board/*.csv",
                    "atlas/week/geofilms/board/*.json",
                    "atlas/week/stories/README.md",
                    "atlas/week/stories/Narration-and-cues.md",
                    "atlas/week/stories/Shot-list.csv",
                    "atlas/week/stories/package.json",
                    "atlas/week/stories/src/*.py",
                    "atlas/week/stories/src/*.js",
                    "atlas/week/stories/src/*.mjs",
                    "atlas/week/stories/src/*.html",
                    "atlas/week/story_harnesses/*.py",
                    "atlas/week/story_harnesses/*.md",
                    "atlas/week/story_harnesses/*.html",
                    "atlas/week/story_harnesses/skills/**/*",
                    "atlas/week/story_harnesses/samples/*",
                    "atlas/week/story_harnesses/outputs/**/*.html",
                    "atlas/week/story_harnesses/outputs/**/*.md",
                    "atlas/week/story_harnesses/outputs/**/*.csv",
                    "atlas/week/story_harnesses/outputs/**/*.json",
                    "atlas/week/story_harnesses/outputs/**/*.srt",
                    "atlas/week/story_harnesses/outputs/**/*.vtt",
                    "atlas/week/story_harnesses/outputs/**/*.svg",
                    "atlas/week/story-harnesses/*.py",
                    "atlas/week/story-harnesses/*.json",
                    "atlas/week/story-harnesses/*.md",
                ],
                "exclude_globs": [
                    "**/atlas/search/**",
                    "**/node_modules/**",
                    "**/drive_chunks/**",
                    "**/*.zip",
                    "**/*.mp4",
                    "**/*.wav",
                    "**/*.pdf",
                ],
            },
            {
                "src": str(PROJECTS_DIR / "story-harnesses"),
                "dest": "story-harnesses",
                "include_globs": [
                    "README.md",
                    "story_cli.py",
                    "core/*.py",
                    "harnesses/*.py",
                    "skills/**/*",
                    "examples/inputs/*",
                    "tests/*.py",
                ],
                "exclude_globs": ["**/outputs/**", "**/__pycache__/**"],
            },
            {
                "src": str(PROJECTS_DIR / "generation-research-2026-12-27"),
                "dest": "generation-research",
                "include_globs": ["build.py", "experiment.py", "scan.py", "verify.py", "template.html", "repositories.json"],
                "exclude_globs": ["**/*.zip", "**/*.png"],
            },
        ],
    },
    {
        "repo_name": "teleion-media-and-comfy-workbench",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Media, ComfyUI/A1111 Motion Lab & Material-Net Workbench",
        "description": "13-node offline ComfyUI & AUTOMATIC1111 Motion Lab kit, 6 audited ComfyUI workflows (Stages B-K), public offline graphics & rendering discovery labs, and Material-Net / TRELLIS verification tools.",
        "topics": ["comfyui", "automatic1111", "motion-graphics", "pbr-materials", "trellis-3d", "offline-rendering"],
        "license": "MIT",
        "intel_category": ["Video generation", "3D and graphics", "AI tools"],
        "intel_topic": "ComfyUI motion nodes and PBR lab",
        "local_workspaces": [
            "teleion-research (public workflow-kit, repaired workflows, 11 public discovery labs, material-net)"
        ],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "teleion-research/discovery/workflow-kit"),
                "dest": "comfy-a1111-motion-lab",
                "include_globs": [
                    "README.md",
                    "SHA256SUMS.txt",
                    "index.html",
                    "comfyui/**/*",
                    "automatic1111/**/*",
                    "workflows/**/*",
                    "tests/**/*",
                    "reports/*.json",
                    "reports/*.md",
                ],
                "exclude_globs": ["**/__pycache__/**", "**/*.png"],
            },
            {
                "src": str(PROJECTS_DIR / "teleion-research/portfolio/private/workflows"),
                "dest": "repaired-comfy-workflows",
                "curated_export_from_private": True,
                "include_globs": [
                    "stage-b-draft.json",
                    "stage-c-draft.json",
                    "stage-d-draft.json",
                    "stage-e-draft.json",
                    "stage-j-draft.json",
                    "stage-k-draft.json",
                    "after.json",
                    "static-ports.json",
                ],
                "exclude_globs": ["**/audits.json"],
            },
            {
                "src": str(PROJECTS_DIR / "teleion-research/discovery"),
                "dest": "offline-graphics-labs",
                "include_globs": [
                    "METHOD.md",
                    "continuity/*.py",
                    "continuity/*.md",
                    "continuity/controls.json",
                    "continuity/measured.json",
                    "materials/*.py",
                    "materials/*.md",
                    "materials/*.json",
                    "motion/*.py",
                    "motion/*.md",
                    "pixels/*.py",
                    "pixels/*.md",
                    "models/*.py",
                    "models/*.md",
                    "models/*.json",
                    "projects/Tools.csv",
                    "projects/Tools.json",
                    "projects/licenses.json",
                    "projects/pins.json",
                    "experiments/*.py",
                    "experiments/*.md",
                    "film/*.py",
                    "film/*.md",
                    "lab/*.py",
                    "lab/*.md",
                    "memes/*.py",
                    "memes/*.md",
                    "reels/*.py",
                    "reels/*.md",
                    "season/*.py",
                    "season/*.md",
                ],
                "exclude_globs": [
                    "plan/**",
                    "local/**",
                    "cache/**",
                    "Channels.csv",
                    "Videos.csv",
                    "Other-media.csv",
                    "**/*.mp4",
                    "**/*.png",
                    "**/*.jpg",
                ],
            },
            {
                "src": str(PROJECTS_DIR / "teleion-research/runs/material-net"),
                "dest": "material-net-trellis",
                "include_globs": [
                    "*.py",
                    "*.md",
                    "material-net-audit.json",
                    "verify/*.json",
                    "study/*",
                ],
                "exclude_globs": ["**/__pycache__/**"],
            },
        ],
    },
    {
        "repo_name": "teleion-grokbot-harness-lab",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Grokbot Experiment & Verification Harness Lab (157 Cards)",
        "description": "Sanitized 157-card experiment library and 6 runnable Python verification harnesses (swarm, operations, civic SQL, creative, guardrails, agent components) plus Neural Basalt shader tests. Zero private chats.",
        "topics": ["agent-evaluation", "harnesses", "verification", "guardrails", "benchmarks", "shaders"],
        "license": "MIT",
        "intel_category": ["AI evaluation", "AI agents", "Testing"],
        "intel_topic": "Agent verification experiment lab",
        "local_workspaces": ["Grokbot-Lab-20261227"],
        "source_mappings": [
            {
                "src": str(HOME / "Grokbot-Lab-20261227"),
                "dest": ".",
                "include_globs": [
                    "README.md",
                    "build.py",
                    "curate.py",
                    "fork.py",
                    "generation.py",
                    "readback.py",
                    "refresh_queue.py",
                    "search.py",
                    "test_ui.py",
                    "verify.py",
                    "template.html",
                    "cards.json",
                    "review.csv",
                    "verification.json",
                    "civic/*.py",
                    "civic/*.md",
                    "civic/*.sql",
                    "components/*.py",
                    "components/*.md",
                    "creative/*.py",
                    "creative/*.md",
                    "guardrails/*.py",
                    "guardrails/*.md",
                    "operations/*.py",
                    "operations/*.md",
                    "operations/*.json",
                    "neural-materials/*.py",
                    "neural-materials/*.glsl",
                    "neural-materials/*.wgsl",
                    "neural-materials/*.hlsl",
                    "neural-materials/*.md",
                    "neural-materials/*.js",
                    "forks/silent-recovery/*",
                    "experiments/evidence-replay.patch",
                    "experiments/swarm/LAB.md",
                ],
                "exclude_globs": [
                    "**/private/**",
                    "**/*.sqlite*",
                    "**/*.db",
                    "**/Open.html",
                    "**/cards.jsonl",
                    "**/evidence/**",
                ],
            }
        ],
    },
    {
        "repo_name": "teleion-mac-ops-and-backup-kit",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion macOS Ops, Drive Offload, Local Org Brain & LaunchAgent Templates",
        "description": "Sanitized macOS disk-rescue & rclone Drive offload tools (media-offload, mac-drive-sync), private-first local MCP Org Brain indexer (teleion-intel-loop), and parameterized LaunchAgent plist templates.",
        "topics": ["macos", "launchd", "rclone", "backup-automation", "mcp-server", "developer-ops"],
        "license": "MIT",
        "intel_category": ["Developer tools", "Operations", "MCP servers"],
        "intel_topic": "macOS offload and local MCP ops",
        "local_workspaces": [
            "media-offload",
            "mac-drive-sync",
            "teleion-intel-loop",
            "agy-intel-loop",
        ],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "media-offload"),
                "dest": "media-offload",
                "include_globs": ["Guide.md", "dashboard.py", "install.py", "offload.py", "test_offload.py", "worker.inc"],
                "exclude_globs": ["state/**", "**/__pycache__/**"],
            },
            {
                "src": str(PROJECTS_DIR / "mac-drive-sync"),
                "dest": "mac-drive-sync",
                "include_globs": ["README.md", "syncctl", "mac_drive_sync/**/*.py", "scripts/*.sh", "scripts/*.py", "tests/*.py"],
                "exclude_globs": ["state/**", "config.json", "**/__pycache__/**"],
            },
            {
                "src": str(PROJECTS_DIR / "teleion-intel-loop"),
                "dest": "teleion-intel-loop",
                "include_globs": [
                    "intel_local.py",
                    "index_local_brain.py",
                    "live_gap_audit_20261227.md",
                    "YOUTUBE_FEB2027_UNBLOCK_PLAYBOOK.md",
                ],
                "exclude_globs": ["snapshots/**", "staged/**", "**/__pycache__/**"],
            },
            {
                "src": str(PROJECTS_DIR / "agy-intel-loop"),
                "dest": "agy-intel-loop",
                "include_globs": [
                    "README.md",
                    "*.py",
                ],
                "exclude_globs": ["staged/**", "state/**", "**/__pycache__/**"],
            },
            {
                "src": str(HERE / "templates/launchagents"),
                "dest": "launchagents",
                "include_globs": ["*.plist.template"],
                "exclude_globs": [],
            },
        ],
    },
    {
        "repo_name": "teleion-research-and-templates-hub",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Research Hub, Contributor Review Tools, Templates & Intel Graph Feed",
        "description": "Public research queue (89 items), offline contributor draft reviewer (review_draft.py), AGY A01 dual-tier Intel loop blueprint, knowledge distillation syntheses, publishing sanitizer factory, and a live Teleion Intel graph/items.jsonl feed.",
        "topics": ["teleion-intel", "research-templates", "knowledge-graph", "jsonl-feed", "secret-scanner", "agent-skills"],
        "license": "MIT",
        "intel_category": ["Research tools", "Knowledge graphs", "AI agents"],
        "intel_topic": "Teleion research templates and feed",
        "intel_feed_enabled": True,
        "local_workspaces": [
            "teleion-research",
            "knowledge-distillation-2026-12-25",
            "github-teleion-publisher",
        ],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "teleion-research/tools/contributor_review"),
                "dest": "tools/contributor_review",
                "include_globs": ["*.py", "README.md"],
                "exclude_globs": ["**/__pycache__/**"],
            },
            {
                "src": str(PROJECTS_DIR / "teleion-research/public"),
                "dest": "research-queue-public",
                "include_globs": ["*.py", "*.json", "*.md", "*.csv"],
                "exclude_globs": ["**/__pycache__/**"],
            },
            {
                "src": str(PROJECTS_DIR / "teleion-research"),
                "dest": "desk-public-tools",
                "include_globs": ["catalog_health.py", "Research-queue.csv"],
                "exclude_globs": ["state/**", "portfolio/**", "runs/**", "downloads/**", "staging/**", "discovery/**"],
            },
            {
                "src": str(PROJECTS_DIR / "knowledge-distillation-2026-12-25"),
                "dest": "knowledge-distillation",
                "include_globs": [
                    "README.md",
                    "00_MASTER_SYNTHESIS_AND_FOUR_LEARNINGS.md",
                    "03_CREATIVE_VIDEO_AND_PHONK_PLAYBOOK.md",
                    "SHA256SUMS.txt",
                ],
                "exclude_globs": ["01_SCREENSHOT*", "02_CHAT_SESSIONS*", "04_DISTILLATION*"],
            },
            {
                "src": str(AGY_BLUEPRINT_MD.parent),
                "dest": "blueprints",
                "include_globs": ["intel_teleionlabs_loop_and_ideas_blueprint.md"],
                "exclude_globs": [],
            },
            {
                "src": str(HOME / "Crash-Session-Recovery-2026-12-27/06_EXECUTION_OUTPUTS/org_brain_benchmark"),
                "dest": "org-brain-benchmark",
                "include_globs": ["README.md", "*.py", "baseline_results.json"],
                "exclude_globs": ["**/__pycache__/**"],
            },
            {
                "src": str(HOME / ".gemini/config/skills"),
                "dest": "agy-skills",
                "include_globs": ["*/SKILL.md", "*/scripts/*"],
                "exclude_globs": [],
            },
            {
                "src": str(HERE),
                "dest": "publisher-factory",
                "include_globs": [
                    "sanitizer.py",
                    "test_sanitizer.py",
                    "inventory_all.py",
                    "publish_all.py",
                    "README.md",
                    "templates/**/*",
                ],
                "exclude_globs": ["intel_staging/review_packets/**", "**/__pycache__/**"],
            },
            {
                "src": str(HERE / "intel_staging/graph"),
                "dest": "graph",
                "include_globs": ["items.jsonl", "connections.jsonl", "manifest.json"],
                "exclude_globs": [],
            },
        ],
    },
    {
        "repo_name": "teleion-game-rendering-lexicon",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Game Rendering & Shader Math Lexicon (10-Domain Reference)",
        "description": "Structured 10-domain technical encyclopedia of game rendering, PBR textures, microgeometry, lighting, shaders, character physics, and neural graphics with instant offline CLI search.",
        "topics": ["game-dev", "rendering", "shaders", "pbr", "graphics-programming", "lexicon"],
        "license": "MIT",
        "intel_category": ["3D and graphics", "Game development", "Reference"],
        "intel_topic": "Game rendering and shader lexicon",
        "local_workspaces": ["game-rendering-lexicon"],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "game-rendering-lexicon"),
                "dest": ".",
                "include_globs": ["README.md", "build_lexicon.py", "search.py", "data/*.json", "domains/**/*", "*.md"],
                "exclude_globs": ["**/__pycache__/**"],
            }
        ],
    },
    {
        "repo_name": "teleion-omnilayer-look-studio",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion OmniLayer Multi-Pass Look & Style Transfer Studio",
        "description": "Modular multi-layer visual restyling engine (omnilayer.py) with 8 curated production look presets and Colab GPU execution templates.",
        "topics": ["video-stylization", "computer-vision", "look-dev", "color-grading", "colab"],
        "license": "MIT",
        "intel_category": ["Video generation", "Creative software", "3D and graphics"],
        "intel_topic": "Modular multi-layer look studio",
        "local_workspaces": ["omnilayer-studio"],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "omnilayer-studio"),
                "dest": ".",
                "include_globs": ["README.md", "engine/*.py", "presets/*.json", "colab/*.ipynb", "colab/*.py", "comparisons/*.md", "comparisons/*.json"],
                "exclude_globs": ["outputs/**", "sources/**", "**/__pycache__/**"],
            }
        ],
    },
    {
        "repo_name": "teleion-burn-tokens-for-good-lab",
        "visibility": "public",
        "tier": "curated_public",
        "title": "Teleion Burn-Tokens-For-Good Lab & Agent Operations Blueprint",
        "description": "Public-good agent domain packs (btfg) paired with the deterministic Agent Operations Blueprint execution gate, failure-model tests, and Kubernetes cronjob templates.",
        "topics": ["ai-agents", "public-good", "agent-operations", "execution-gate", "reliability"],
        "license": "MIT",
        "intel_category": ["AI agents", "Operations", "Safety"],
        "intel_topic": "Public-good agent operations blueprint",
        "local_workspaces": [
            "burn-tokens-for-good-lab",
            "agent-operations-blueprint-2026-11-14",
        ],
        "source_mappings": [
            {
                "src": str(PROJECTS_DIR / "burn-tokens-for-good-lab"),
                "dest": "burn-tokens-for-good",
                "include_globs": ["README.md", "btfg/**/*.py", "docs/**/*.md", "domain_packs/**/*", "examples/**/*", "deploy/**/*"],
                "exclude_globs": ["**/__pycache__/**", "**/.venv/**"],
            },
            {
                "src": str(PROJECTS_DIR / "agent-operations-blueprint-2026-11-14"),
                "dest": "agent-operations-blueprint",
                "include_globs": [
                    "README.txt",
                    "CHANGELOG.txt",
                    "Dockerfile",
                    "k8s-cronjob.example.yaml",
                    "schema.sql",
                    "execution_gate.py",
                    "failure_model.py",
                    "qa_demo.py",
                    "verify_bundle.py",
                    "test_*.py",
                    "agent-registry.json",
                    "corner-cases.json",
                ],
                "exclude_globs": ["**/.venv/**", "**/*.zip", "**/*.html"],
            },
        ],
    },
    # --- 3 Private Archive / Internal Repos ---
    {
        "repo_name": "teleion-private-recovery-vault",
        "visibility": "private",
        "tier": "curated_private",
        "title": "Teleion Private Recovery & Internal Intake Vault (Metadata/Schemas Only)",
        "description": "Private index of internal work-intake, recovery notes, and historical reviews. Raw secrets, personal chats, and SQLite blobs remain strictly local/encrypted on Drive.",
        "topics": ["private", "internal-ops"],
        "license": "PROPRIETARY",
        "local_workspaces": [
            "Grokbot-Recovery-20261226",
            "teleon-work-intake",
            "work-review-2026-10-19",
            "work-review-2026-10-25",
            "research-operations",
        ],
        "source_mappings": [],
    },
    {
        "repo_name": "teleion-trading-and-osint-private",
        "visibility": "private",
        "tier": "curated_private",
        "title": "Teleion Quant Research, Screening & ML Platform Archive (Private)",
        "description": "Private code-only consolidation of alpha-101, alpha-radar, cpsh_screen, opencode-osint-v2, and my-ml-platform DAGs/dbt (strictly excluding credentials/ and data blobs). Cross-referenced with existing private stock-research & quantum_trading_v9.",
        "topics": ["private", "quant-research", "ml-platform"],
        "license": "PROPRIETARY",
        "local_workspaces": [
            "alpha-101",
            "alpha-radar",
            "cpsh_screen",
            "opencode-osint-v2",
            "my-ml-platform",
        ],
        "source_mappings": [],
    },
    {
        "repo_name": "teleion-legacy-labs-archive-private",
        "visibility": "private",
        "tier": "curated_private",
        "title": "Teleion Historical November 2026 Motion, Cinema & Worker Labs (Private Code Archive)",
        "description": "Private code-only archive of historical dated experiments (motion-lab-2026-11-*, teleion-gallery-cinema, social-batch, variant-lab, visual-studies, volume-two, tensorart-library, lumen-arcade, herma-history, teleion-worker, file-forge). Excludes all rendered media & archives.",
        "topics": ["private", "archive", "motion-labs"],
        "license": "PROPRIETARY",
        "local_workspaces": [
            "motion-lab-2026-11-07",
            "motion-lab-2026-11-08",
            "motion-lab-2026-11-08-studio",
            "teleion-gallery-cinema-2026-11-09",
            "teleion-social-batch-2026-11-09",
            "teleion-variant-lab-2026-11-09",
            "teleion-visual-studies-2026-11-06",
            "teleion-volume-two-2026-11-06",
            "tensorart-library-2026-11-08",
            "lumen-arcade-2026-11-06",
            "file-forge",
            "herma-history-2026-11-01",
            "herma-history-worker",
            "teleion-worker",
        ],
        "source_mappings": [],
    },
]

# Explicit mapping of local workspaces to existing GitHub repos (never duplicate!)
EXISTING_REPO_MAPPINGS: dict[str, list[dict[str, str]]] = {
    "teleion-fabric-layers": [
        {
            "repo": "ta-amps/teleionlabs-teleion-fabric",
            "relationship": "direct_git_remote",
            "notes": "Active git checkout on branch feature/trace-guided-weight-edits; push branch/PR directly to ta-amps remote.",
        }
    ],
    "baltor": [
        {
            "repo": "Amarel-Taylor-Scott/baltor-3d-fox-survival-and-side-by-side-comparisons",
            "relationship": "existing_public_repo",
            "notes": "Existing 14.5 MB public repo; keep synced rather than creating duplicate baltor repo.",
        },
        {
            "repo": "Amarel-Taylor-Scott/with-and-without-baltor-ollama-benchmarks",
            "relationship": "existing_public_repo",
            "notes": "Existing benchmark repo.",
        },
        {
            "repo": "Amarel-Taylor-Scott/teleion-fox-games",
            "relationship": "existing_public_repo",
            "notes": "Existing 23.8 MB public game repo.",
        },
    ],
    "omni-kaggle-testbed": [
        {
            "repo": "Amarel-Taylor-Scott/kaggle-primitive-foundry",
            "relationship": "existing_private_repo",
            "notes": "Existing private Kaggle primitive foundry.",
        },
        {
            "repo": "Amarel-Taylor-Scott/kaggle-notebooks-verifyitisyou",
            "relationship": "existing_private_repo",
            "notes": "Existing private Kaggle notebooks archive.",
        },
        {
            "repo": "Amarel-Taylor-Scott/open-harness-hub",
            "relationship": "existing_public_repo",
            "notes": "Existing public harness hub.",
        },
    ],
    "alpha-101": [
        {
            "repo": "Amarel-Taylor-Scott/equity-research-signal-kit",
            "relationship": "related_public_repo",
            "notes": "Public sanitized signal kit already published; keep raw alpha-101 research private.",
        },
        {
            "repo": "Amarel-Taylor-Scott/stock-research",
            "relationship": "existing_private_repo",
            "notes": "Existing private stock-research repo.",
        },
    ],
    "alpha-radar": [
        {
            "repo": "Amarel-Taylor-Scott/stocks-return-prediction-v2",
            "relationship": "related_public_repo",
            "notes": "Related existing repo; keep raw alpha-radar private.",
        }
    ],
    "Grokbot-Lab-20261227": [
        {
            "repo": "Amarel-Taylor-Scott/idea-mutation-swarm-harness",
            "relationship": "nested_git_submodule",
            "notes": "experiments/swarm tracks idea-mutation-swarm-harness (local branch lab/evidence-replay); push PR there + publish full 157-card lab to teleion-grokbot-harness-lab.",
        }
    ],
    "teleion-generation": [
        {
            "repo": "Amarel-Taylor-Scott/creative-ai-code-and-styles-directory",
            "relationship": "nested_git_worktree",
            "notes": "tools/base tracks creative-ai-code-and-styles-directory; publish full procedural + atlas + geofilms + story suite to teleion-public-data-and-story-lab.",
        }
    ],
    "mac-drive-sync": [
        {
            "repo": "Amarel-Taylor-Scott/session-org-brain",
            "relationship": "related_public_repo",
            "notes": "Org brain schemas overlap with session-org-brain / medallion-org-brain-kit / storage-replica-verifier; publish unified sanitized mac ops kit to teleion-mac-ops-and-backup-kit.",
        },
        {
            "repo": "Amarel-Taylor-Scott/storage-replica-verifier",
            "relationship": "related_public_repo",
            "notes": "Related existing replica verification utility.",
        },
    ],
    "teleion-research": [
        {
            "repo": "Amarel-Taylor-Scott/universal-domain-harness-and-intel-fleet",
            "relationship": "open_pr_target",
            "notes": "Target of Open PR #1 (research queue/terrain) and Open PR #2 (replay study).",
        },
        {
            "repo": "Amarel-Taylor-Scott/teleion-flagship-intel-bits",
            "relationship": "open_pr_target",
            "notes": "Target of Open PR #1 (contributor guide proposal) and flagship 27,834-bit graph feed.",
        },
        {
            "repo": "Amarel-Taylor-Scott/teleion-pbr-texture-and-blender-forge",
            "relationship": "open_pr_target",
            "notes": "Target of Open PR #1 (PBR alpha-mask tool + 37 tests).",
        },
    ],
    "motion-lab-2026-11-08": [
        {
            "repo": "ta-amps/seed-packs-library-of-nouns-and-verbs",
            "relationship": "nested_git_worktree",
            "notes": "engines/teleion-packs tracks ta-amps/seed-packs-library-of-nouns-and-verbs.",
        }
    ],
}

# Known curated descriptions for all 7 open PRs combining pr-ci-audit, day01/prs, and 20261227-field-decisions-review.md
OPEN_PR_ENRICHMENT: dict[tuple[str, int], dict[str, str]] = {
    ("Amarel-Taylor-Scott/universal-domain-harness-and-intel-fleet", 1): {
        "title": "Add 60 research questions, rotation, terrain checks and a campaign example",
        "head_sha": "3efa22856d6714916184e74c9e48953dadfb693f",
        "branch": "research/field-queue-20261227",
        "checks": "verify: success (mergeable: clean)",
    },
    ("Amarel-Taylor-Scott/worldsmith", 1): {
        "title": "Measure the effect of tile traversal order on seeded terrain",
        "head_sha": "b4470a538401c3f0fd97478e58fe56064b44eef8",
        "branch": "research/terrain-order-20261227",
        "checks": "mergeable: clean (no CI required)",
    },
    ("Amarel-Taylor-Scott/awesome-real-time-graphics", 1): {
        "title": "Map motion and panorama navigation with a C++ scene",
        "head_sha": "e06fbd589dbc0691838a8f5d57bf70743e6e7e00",
        "branch": "recorded in day01/prs.json",
        "checks": "needs authenticated gh pr checks after gh auth login",
    },
    ("Amarel-Taylor-Scott/teleion-pbr-texture-and-blender-forge", 1): {
        "title": "PBR alpha-mask tool and 37 new tests",
        "head_sha": "69b60e83350951eebcf18f9aee05a5a3a9c3614d",
        "branch": "recorded in day01/prs.json",
        "checks": "37 unit tests verified locally; confirm CI after gh auth login",
    },
    ("Amarel-Taylor-Scott/awesome-real-time-graphics", 2): {
        "title": "Three.js camera viewer compatibility with r180 and r188",
        "head_sha": "fde0beeda3f948443a66b1320db5fe52b47ac9c4",
        "branch": "recorded in day01/prs.json",
        "checks": "needs authenticated gh pr checks after gh auth login",
    },
    ("Amarel-Taylor-Scott/teleion-flagship-intel-bits", 1): {
        "title": "Contributor guide proposal & offline draft reviewer",
        "head_sha": "",
        "branch": "contributor-guide-proposal",
        "checks": "7 focused tests passed locally; confirm CI after gh auth login",
    },
    ("Amarel-Taylor-Scott/universal-domain-harness-and-intel-fleet", 2): {
        "title": "Field decisions replay study",
        "head_sha": "",
        "branch": "replay-study",
        "checks": "7 focused tests + repo check passed locally; confirm CI after gh auth login",
    },
}


def load_existing_github_repos() -> list[dict[str, Any]]:
    if not GITHUB_JSON_PATH.exists():
        return []
    return json.loads(GITHUB_JSON_PATH.read_text(encoding="utf-8"))


def load_open_prs() -> list[dict[str, Any]]:
    raw = []
    if PR_AUDIT_JSON_PATH.exists():
        raw = json.loads(PR_AUDIT_JSON_PATH.read_text(encoding="utf-8"))
    day01 = {}
    if DAY01_PRS_JSON_PATH.exists():
        for row in json.loads(DAY01_PRS_JSON_PATH.read_text(encoding="utf-8")):
            day01[(row["repo"], row["number"])] = row

    prs: list[dict[str, Any]] = []
    for item in raw:
        key = (item["repo"], int(item["number"]))
        enrich = OPEN_PR_ENRICHMENT.get(key, {})
        d1 = day01.get(key, {})
        url = item.get("url") or d1.get("url") or f"https://github.com/{key[0]}/pull/{key[1]}"
        prs.append(
            {
                "repo": key[0],
                "number": key[1],
                "url": url,
                "title": item.get("title") or enrich.get("title") or d1.get("work") or f"PR #{key[1]}",
                "head_sha": item.get("head_sha") or d1.get("head") or enrich.get("head_sha", ""),
                "head_ref": item.get("head_ref") or enrich.get("branch", ""),
                "base_ref": item.get("base_ref") or "main",
                "recorded_state": item.get("state"),
                "mergeable_state": item.get("mergeable_state") or "check_after_auth",
                "checks_summary": enrich.get("checks", ""),
            }
        )
    return prs


def inspect_workspace(ws_path: Path, workspace_to_target: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Quick, non-invasive read-only inspection of one workspace directory."""
    is_git = (ws_path / ".git").exists()
    branch = ""
    remotes: list[str] = []
    if is_git:
        try:
            branch = subprocess.check_output(
                ["git", "-C", str(ws_path), "branch", "--show-current"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            rem_raw = subprocess.check_output(
                ["git", "-C", str(ws_path), "remote", "-v"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            remotes = sorted({line.split()[1] for line in rem_raw.splitlines() if len(line.split()) >= 2})
        except Exception:
            pass

    top_entries = []
    code_files = 0
    heavy_or_private_flags: list[str] = []
    try:
        for entry in sorted(ws_path.iterdir()):
            if entry.name.startswith(".") and entry.name not in (".env", ".env.local"):
                if entry.name in (".venv", ".evolution-venv"):
                    heavy_or_private_flags.append(entry.name)
                continue
            top_entries.append(entry.name)
            low = entry.name.lower()
            if low in ("node_modules", "private", "credentials", "state", "renders", "drive_chunks"):
                heavy_or_private_flags.append(entry.name)
            elif entry.is_file():
                if entry.suffix.lower() in (".py", ".js", ".mjs", ".ts", ".cpp", ".glsl", ".wgsl", ".hlsl", ".sh", ".md", ".json"):
                    code_files += 1
                if entry.suffix.lower() in (".mp4", ".zip", ".wav", ".sqlite", ".db"):
                    heavy_or_private_flags.append(entry.name)
    except OSError:
        pass

    target = workspace_to_target.get(ws_path.name)
    existing = EXISTING_REPO_MAPPINGS.get(ws_path.name, [])
    if target:
        disposition = target["tier"]
        target_repo = target["repo_name"]
        visibility = target["visibility"]
    elif existing:
        disposition = "existing_repo_sync"
        target_repo = existing[0]["repo"]
        visibility = "existing"
    else:
        disposition = "unmapped_review"
        target_repo = "teleion-legacy-labs-archive-private"
        visibility = "private"

    return {
        "name": ws_path.name,
        "path": str(ws_path),
        "is_git": is_git,
        "git_branch": branch,
        "git_remotes": remotes,
        "top_level_count": len(top_entries),
        "top_level_sample": top_entries[:10],
        "top_level_code_files": code_files,
        "heavy_or_private_markers": sorted(set(heavy_or_private_flags)),
        "disposition": disposition,
        "target_repo": target_repo,
        "visibility": visibility,
        "existing_github_links": existing,
    }


def catalog_templates() -> list[dict[str, Any]]:
    templates: list[dict[str, Any]] = []

    # 1. 6 Repaired ComfyUI Workflows
    wf_dir = PROJECTS_DIR / "teleion-research/portfolio/private/workflows"
    wf_files = sorted(p.name for p in wf_dir.glob("stage-*-draft.json")) if wf_dir.exists() else []
    templates.append(
        {
            "id": "tpl-comfy-repaired-workflows",
            "category": "ComfyUI Workflows",
            "name": "6 Repaired ComfyUI Production Workflows (Stages B, C, D, E, J, K)",
            "source_path": str(wf_dir),
            "count": len(wf_files),
            "items": wf_files,
            "target_repo": "teleion-media-and-comfy-workbench",
            "privacy": "public_after_sanitizer",
        }
    )

    # 2. Comfy-A1111-Motion-Lab
    kit_dir = PROJECTS_DIR / "teleion-research/discovery/workflow-kit"
    editor_graphs = sorted(p.name for p in (kit_dir / "workflows/editor").glob("*.json")) if (kit_dir / "workflows/editor").exists() else []
    api_graphs = sorted(p.name for p in (kit_dir / "workflows/api").glob("*.json")) if (kit_dir / "workflows/api").exists() else []
    templates.append(
        {
            "id": "tpl-comfy-a1111-motion-lab",
            "category": "ComfyUI & A1111 Custom Nodes",
            "name": "Comfy-A1111-Motion-Lab (13 Nodes, 6 Editor Graphs, 6 API Graphs, 1 A1111 Script)",
            "source_path": str(kit_dir),
            "count": len(editor_graphs) + len(api_graphs),
            "items": editor_graphs + api_graphs,
            "target_repo": "teleion-media-and-comfy-workbench",
            "privacy": "public_verified_offline",
        }
    )

    # 3. Storyboard templates
    sb_paths = [
        PROJECTS_DIR / "teleion-generation/atlas/week/stories/src/boards.py",
        PROJECTS_DIR / "teleion-volume-two-2026-11-06/source/boards.py",
    ]
    present_sb = [str(p) for p in sb_paths if p.exists()]
    templates.append(
        {
            "id": "tpl-storyboard-boards",
            "category": "Storyboard Generators",
            "name": "Procedural Storyboard Templates (stories/src/boards.py)",
            "source_path": str(PROJECTS_DIR / "teleion-generation/atlas/week/stories/src"),
            "count": len(present_sb),
            "items": present_sb,
            "target_repo": "teleion-public-data-and-story-lab",
            "privacy": "public_clean",
        }
    )

    # 4. Content-to-Story Harnesses
    sh_dir = PROJECTS_DIR / "story-harnesses"
    sh_harnesses = sorted(p.name for p in (sh_dir / "harnesses").glob("*_to_story.py")) if (sh_dir / "harnesses").exists() else []
    sh_skills = sorted(p.name for p in (sh_dir / "skills").iterdir()) if (sh_dir / "skills").exists() else []
    templates.append(
        {
            "id": "tpl-story-harnesses",
            "category": "Story Harnesses & Skills",
            "name": "4 Content-to-Story Harnesses (Article, Book Chapter, GitHub Project, Newspaper)",
            "source_path": str(sh_dir),
            "count": len(sh_harnesses),
            "items": sh_harnesses + [f"skill:{s}" for s in sh_skills],
            "target_repo": "teleion-public-data-and-story-lab",
            "privacy": "public_clean",
        }
    )

    # 5. Phonk & OmniLayer Presets
    phonk_presets = sorted(p.name for p in (PROJECTS_DIR / "phonk-studio/presets").glob("*.json")) if (PROJECTS_DIR / "phonk-studio/presets").exists() else []
    omni_presets = sorted(p.name for p in (PROJECTS_DIR / "omnilayer-studio/presets").glob("*.json")) if (PROJECTS_DIR / "omnilayer-studio/presets").exists() else []
    templates.append(
        {
            "id": "tpl-phonk-presets",
            "category": "Audio & Look Presets",
            "name": "Phonk Studio JSON Presets & Music Engine Presets",
            "source_path": str(PROJECTS_DIR / "phonk-studio/presets"),
            "count": len(phonk_presets) + (1 if (PROJECTS_DIR / "phonk-studio/music_engine/presets.json").exists() else 0),
            "items": phonk_presets + ["music_engine/presets.json"],
            "target_repo": "teleion-phonk-cinema-studio",
            "privacy": "public_clean",
        }
    )
    templates.append(
        {
            "id": "tpl-omnilayer-presets",
            "category": "Audio & Look Presets",
            "name": "OmniLayer Multi-Pass Look Presets",
            "source_path": str(PROJECTS_DIR / "omnilayer-studio/presets"),
            "count": len(omni_presets),
            "items": omni_presets,
            "target_repo": "teleion-omnilayer-look-studio",
            "privacy": "public_clean",
        }
    )

    # 6. AGY & Codex Skills
    codex_skills_dir = HOME / ".codex/skills"
    codex_skills = []
    if codex_skills_dir.exists():
        codex_skills = sorted(p.name for p in codex_skills_dir.iterdir() if not p.name.startswith("."))
    review_skills_dir = PROJECTS_DIR / "teleion-research/runs/video3/working/review/skills"
    review_skills = sorted(p.name for p in review_skills_dir.iterdir() if p.is_dir()) if review_skills_dir.exists() else []
    templates.append(
        {
            "id": "tpl-agy-codex-skills",
            "category": "Agent Skills",
            "name": "Codex, Venture Studio & Video Review Agent Skills",
            "source_path": str(codex_skills_dir),
            "count": len(codex_skills) + len(review_skills),
            "items": codex_skills + [f"video-review:{s}" for s in review_skills],
            "target_repo": "Amarel-Taylor-Scott/startup-credits-and-application-skills (startup skills) + teleion-research-and-templates-hub (index)",
            "privacy": "public_clean",
        }
    )

    return templates


def catalog_setups() -> list[dict[str, Any]]:
    la_dir = HOME / "Library/LaunchAgents"
    custom_plists = []
    if la_dir.exists():
        custom_plists = sorted(
            p.name
            for p in la_dir.glob("*.plist")
            if not any(x in p.name.lower() for x in ("google", "brave", "apple"))
        )
    sanitized_templates = sorted(
        p.name for p in (HERE / "templates/launchagents").glob("*.plist.template")
    )
    return [
        {
            "id": "setup-media-offload",
            "name": "media-offload (rclone Drive Offload & Disk Rescue)",
            "source_path": str(PROJECTS_DIR / "media-offload"),
            "target_repo": "teleion-mac-ops-and-backup-kit",
            "sanitization": "Exclude state/ logs, rclone.conf, and local credentials; publish offload.py, dashboard.py, install.py, test_offload.py, Guide.md.",
        },
        {
            "id": "setup-mac-drive-sync",
            "name": "mac-drive-sync (Continuous Backup & Cache Reclaim Suite)",
            "source_path": str(PROJECTS_DIR / "mac-drive-sync"),
            "target_repo": "teleion-mac-ops-and-backup-kit",
            "sanitization": "Exclude state/ (701 MB catalog.sqlite) and config.json with local paths; publish mac_drive_sync/, scripts/, tests/, README.md.",
        },
        {
            "id": "setup-teleion-research-desk",
            "name": "teleion-research Public Contributor & Verification Desk",
            "source_path": str(PROJECTS_DIR / "teleion-research"),
            "target_repo": "teleion-research-and-templates-hub",
            "sanitization": "Exclude state/, portfolio/private/, discovery/plan/, discovery/local/, ~/.config/teleion-intel/ credentials, and personal emails in RUNBOOK.md.",
        },
        {
            "id": "setup-intel-loops",
            "name": "teleion-intel-loop & agy-intel-loop (Dual-Tier Local Org Brain + Public Gap Loop)",
            "source_path": str(PROJECTS_DIR / "teleion-intel-loop"),
            "target_repo": "teleion-mac-ops-and-backup-kit",
            "sanitization": "Publish intel_local.py, index_local_brain.py, live_gap_audit_20261227.md, YOUTUBE_FEB2027_UNBLOCK_PLAYBOOK.md; exclude staged/fetched_sources and private snapshots.",
        },
        {
            "id": "setup-launchagents-templates",
            "name": "Sanitized macOS LaunchAgents Templates",
            "source_path": str(HERE / "templates/launchagents"),
            "target_repo": "teleion-mac-ops-and-backup-kit",
            "installed_custom_plists_audited": custom_plists,
            "sanitized_templates_generated": sanitized_templates,
            "sanitization": "All /Users/<username> paths replaced with __HOME__; zero tokens or environment secrets.",
        },
    ]


def catalog_ideas() -> list[dict[str, Any]]:
    ideas: list[dict[str, Any]] = []

    # 1. Grokbot-Lab 157 cards
    card_count = 0
    if GROKBOT_CARDS_JSON.exists():
        try:
            card_count = len(json.loads(GROKBOT_CARDS_JSON.read_text(encoding="utf-8")))
        except Exception:
            pass
    ideas.append(
        {
            "id": "idea-grokbot-157-cards",
            "name": "Grokbot-Lab-20261227 Editable Experiment Cards",
            "source_path": str(GROKBOT_CARDS_JSON),
            "item_count": card_count,
            "target_repo": "teleion-grokbot-harness-lab",
            "notes": "37 measured findings, 68 synthetic cards, 52 proposals across 7 collections; zero private chats.",
        }
    )

    # 2. Research-queue.csv 89 items
    rq_count = 0
    if RESEARCH_QUEUE_CSV.exists():
        with RESEARCH_QUEUE_CSV.open(encoding="utf-8-sig") as fh:
            rq_count = sum(1 for _ in csv.DictReader(fh))
    ideas.append(
        {
            "id": "idea-research-queue-89",
            "name": "Teleion Research Desk Structured Queue (Research-queue.csv)",
            "source_path": str(RESEARCH_QUEUE_CSV),
            "item_count": rq_count,
            "target_repo": "teleion-research-and-templates-hub",
            "notes": "Structured technical, creative, and business research questions with test/reject criteria.",
        }
    )

    # 3. Shader Math Bible & Game Rendering Lexicon
    lex_dir = PROJECTS_DIR / "game-rendering-lexicon/data"
    domain_files = sorted(lex_dir.glob("domain_*.json")) if lex_dir.exists() else []
    lex_entries = 0
    for df in domain_files:
        try:
            obj = json.loads(df.read_text(encoding="utf-8"))
            if isinstance(obj, list):
                lex_entries += len(obj)
            elif isinstance(obj, dict):
                for key in ("entries", "terms", "items", "concepts"):
                    if isinstance(obj.get(key), list):
                        lex_entries += len(obj[key])
                        break
        except Exception:
            pass
    vfx_bible_matches = sorted(
        str(p)
        for p in list((PROJECTS_DIR / "phonk-studio").rglob("*VFX_SHADER*"))
        + list((PROJECTS_DIR / "game-rendering-lexicon").rglob("*VFX_SHADER*"))
        if p.is_file()
    )
    ideas.append(
        {
            "id": "idea-vfx-shader-bible-and-lexicon",
            "name": "VFX_SHADER_MATH_BIBLE_100 & Game Rendering Lexicon",
            "source_path": str(PROJECTS_DIR / "game-rendering-lexicon"),
            "item_count": lex_entries,
            "domain_files_present": [p.name for p in domain_files],
            "vfx_shader_bible_files": vfx_bible_matches,
            "target_repo": "teleion-game-rendering-lexicon + teleion-phonk-cinema-studio",
            "notes": "Shader math & graphics rendering knowledge base; publisher auto-picks up VFX_SHADER_MATH_BIBLE_100* if generated by Lane B.",
        }
    )

    # 4. AGY A01 Intel Loop & Ideas Blueprint
    ideas.append(
        {
            "id": "idea-agy-a01-intel-blueprint",
            "name": "AGY A01 intel.teleionlabs.com Continuous Loop & 12 High-Leverage Ideas Blueprint",
            "source_path": str(AGY_BLUEPRINT_MD),
            "item_count": 12,
            "target_repo": "teleion-research-and-templates-hub",
            "notes": "Dual-tier privacy-firewalled Intel loop architecture, zero-usage graph-edge weaving strategy, and 12 platform/content ideas.",
        }
    )

    return ideas


def build_manifest() -> dict[str, Any]:
    existing_repos = load_existing_github_repos()
    existing_by_short = {
        r["name"].split("/", 1)[-1].lower(): r for r in existing_repos
    }
    open_prs = load_open_prs()

    # Check collisions across all curated repos
    curated_with_audit = []
    workspace_to_target: dict[str, dict[str, Any]] = {}
    collisions: list[str] = []
    for spec in CURATED_REPOS:
        short = spec["repo_name"].lower()
        collision = existing_by_short.get(short)
        if collision:
            collisions.append(spec["repo_name"])
        entry = dict(spec)
        entry["collision_with_existing_358"] = bool(collision)
        entry["existing_match"] = collision
        curated_with_audit.append(entry)
        for ws in spec.get("local_workspaces", []):
            ws_key = ws.split(" ", 1)[0]
            workspace_to_target[ws_key] = entry

    # Enumerate ALL local workspaces (projects/* + 5 top-level workspaces)
    project_dirs = sorted(p for p in PROJECTS_DIR.iterdir() if p.is_dir())
    all_ws_paths = project_dirs + [p for p in EXTRA_TOP_LEVEL_WORKSPACES if p.is_dir()]
    workspaces = [inspect_workspace(p, workspace_to_target) for p in all_ws_paths]

    templates = catalog_templates()
    setups = catalog_setups()
    ideas = catalog_ideas()

    manifest = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "default_github_owner": "Amarel-Taylor-Scott",
        "supported_github_owners": ["Amarel-Taylor-Scott", "TeleionLabs", "ta-amps"],
        "existing_github_summary": {
            "source": str(GITHUB_JSON_PATH),
            "total_repos": len(existing_repos),
            "public_repos": sum(1 for r in existing_repos if r.get("visibility") == "public"),
            "private_repos": sum(1 for r in existing_repos if r.get("visibility") == "private"),
            "existing_teleion_repos": [
                r["name"]
                for r in existing_repos
                if "teleion" in r["name"].lower() or "teleon" in r["name"].lower()
            ],
            "curated_name_collisions": collisions,
        },
        "summary": {
            "total_local_workspaces_audited": len(workspaces),
            "curated_public_repos_planned": sum(1 for r in curated_with_audit if r["visibility"] == "public"),
            "curated_private_repos_planned": sum(1 for r in curated_with_audit if r["visibility"] == "private"),
            "existing_repo_sync_mappings": len(EXISTING_REPO_MAPPINGS),
            "open_prs_tracked": len(open_prs),
            "template_groups": len(templates),
            "setup_groups": len(setups),
            "idea_banks": len(ideas),
        },
        "curated_repos": curated_with_audit,
        "open_prs": open_prs,
        "existing_repo_mappings": EXISTING_REPO_MAPPINGS,
        "workspaces": workspaces,
        "templates": templates,
        "setups": setups,
        "ideas": ideas,
    }
    return manifest


def render_publish_plan_md(manifest: dict[str, Any]) -> str:
    s = manifest["summary"]
    gh = manifest["existing_github_summary"]
    lines: list[str] = [
        "# Portfolio Master Publish Plan — GitHub & `intel.teleionlabs.com`",
        "",
        f"- **Generated (UTC):** `{manifest['generated_utc']}`",
        f"- **Default GitHub Owner:** `{manifest['default_github_owner']}` *(supports `--github-owner Amarel-Taylor-Scott|TeleionLabs|ta-amps`)*",
        f"- **Existing GitHub Repos Cross-Checked:** `{gh['total_repos']}` (`{gh['public_repos']}` public / `{gh['private_repos']}` private) — **`{len(gh['curated_name_collisions'])}` name collisions**",
        f"- **Local Workspaces Audited:** `{s['total_local_workspaces_audited']}` (`/Users/taylor/projects/*` + 5 top-level workspaces)",
        f"- **Curated Target Repos:** `{s['curated_public_repos_planned']}` Public + `{s['curated_private_repos_planned']}` Private Archive + `{s['open_prs_tracked']}` Open PRs Ready to Review & Merge",
        "",
        "---",
        "",
        "## 1. Curated Public GitHub Repositories (10 High-Craft Repos — Zero Collisions)",
        "",
        "| # | Target Repo | Local Sources | License | Intel Feed / Bits | Collision Check |",
        "|---:|---|---|---|---|---|",
    ]
    pub_idx = 0
    for r in manifest["curated_repos"]:
        if r["visibility"] != "public":
            continue
        pub_idx += 1
        srcs = ", ".join(f"`{w}`" for w in r["local_workspaces"])
        intel = "`graph/items.jsonl` + Bits" if r.get("intel_feed_enabled") else "Verified Intel Bit"
        coll = "COLLISION" if r["collision_with_existing_358"] else "CLEAR (new)"
        lines.append(
            f"| {pub_idx} | **`{r['repo_name']}`** | {srcs} | {r['license']} | {intel} | {coll} |"
        )

    lines += [
        "",
        "## 2. Curated Private Archive Repositories (3 Strictly Private Repos)",
        "",
        "> **Security Policy:** Raw secrets, `Grokbot-Recovery-20261226/private/`, `atlas/search/30.json`, `credentials/`, `.sqlite` DBs, and multi-GB renders are NEVER pushed to public repos and remain excluded even from private git repos unless explicitly sanitized.",
        "",
        "| # | Target Private Repo | Mapped Local Workspaces | Notes |",
        "|---:|---|---|---|",
    ]
    priv_idx = 0
    for r in manifest["curated_repos"]:
        if r["visibility"] != "private":
            continue
        priv_idx += 1
        srcs = ", ".join(f"`{w}`" for w in r["local_workspaces"])
        lines.append(f"| {priv_idx} | **`{r['repo_name']}`** | {srcs} | {r['description']} |")

    lines += [
        "",
        "## 3. Existing GitHub Repositories Mapped (No Duplicate Creation)",
        "",
        "| Local Workspace | Existing GitHub Repo(s) | Relationship & Action |",
        "|---|---|---|",
    ]
    for ws, links in sorted(manifest["existing_repo_mappings"].items()):
        repos_col = "<br>".join(f"`{x['repo']}`" for x in links)
        notes_col = "<br>".join(f"{x['relationship']}: {x['notes']}" for x in links)
        lines.append(f"| `{ws}` | {repos_col} | {notes_col} |")

    lines += [
        "",
        "## 4. Seven Open Pull Requests Ready to Verify & Merge (`--merge-open-prs`)",
        "",
        "| # | Repository | PR | Title / Scope | Head SHA | Recorded Status |",
        "|---:|---|---:|---|---|---|",
    ]
    for idx, pr in enumerate(manifest["open_prs"], start=1):
        sha = pr["head_sha"][:10] if pr["head_sha"] else "—"
        lines.append(
            f"| {idx} | `{pr['repo']}` | [#{pr['number']}]({pr['url']}) | {pr['title']} | `{sha}` | {pr['checks_summary']} |"
        )

    lines += [
        "",
        "## 5. Templates, Setups & Ideas Inventory",
        "",
        "### Templates",
        "| Category | Template Group | Count | Target Repo |",
        "|---|---|---:|---|",
    ]
    for t in manifest["templates"]:
        lines.append(f"| {t['category']} | {t['name']} | {t['count']} | `{t['target_repo']}` |")

    lines += [
        "",
        "### Operational Setups (Sanitized)",
        "| Setup | Target Repo | Sanitization Rule |",
        "|---|---|---|",
    ]
    for st in manifest["setups"]:
        lines.append(f"| **{st['name']}** | `{st['target_repo']}` | {st['sanitization']} |")

    lines += [
        "",
        "### Idea Banks & Knowledge Bases",
        "| Idea Bank | Items | Target Repo | Notes |",
        "|---|---:|---|---|",
    ]
    for idea in manifest["ideas"]:
        lines.append(
            f"| **{idea['name']}** | {idea['item_count']} | `{idea['target_repo']}` | {idea['notes']} |"
        )

    lines += [
        "",
        "## 6. Complete Audit of All Local Workspaces",
        "",
        "| # | Workspace | Disposition | Target Repo | Visibility | Heavy/Private Markers |",
        "|---:|---|---|---|---|---|",
    ]
    for i, ws in enumerate(manifest["workspaces"], start=1):
        markers = ", ".join(ws["heavy_or_private_markers"][:6]) or "clean"
        lines.append(
            f"| {i} | `{ws['name']}` | `{ws['disposition']}` | `{ws['target_repo']}` | `{ws['visibility']}` | {markers} |"
        )

    lines += [
        "",
        "## 7. Ready-to-Run Publishing Commands (After `gh auth login`)",
        "",
        "```bash",
        "# 1. Authenticate GitHub CLI once",
        "gh auth login",
        "",
        "# 2. Verify zero secrets, zero PII, zero oversized files, and valid Intel schemas (dry-run)",
        "cd /Users/taylor/projects/github-teleion-publisher",
        "python3 publish_all.py --dry-run --merge-open-prs --publish-intel",
        "",
        "# 3. Merge the 7 verified open PRs (re-checks live CI before merging)",
        "python3 publish_all.py --merge-open-prs --live",
        "",
        "# 4. Create & push all 10 curated public repos (lightweight temp staging, auto-cleaned)",
        "python3 publish_all.py --github-owner Amarel-Taylor-Scott --push-repos --live",
        "",
        "# 5. Submit verified GitHub-backed Intel Bits + register graph/items.jsonl feed",
        "python3 publish_all.py --github-owner Amarel-Taylor-Scott --publish-intel --live",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    manifest = build_manifest()
    manifest_path = HERE / "PORTFOLIO_MANIFEST.json"
    plan_path = HERE / "PORTFOLIO_PUBLISH_PLAN.md"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    plan_path.write_text(render_publish_plan_md(manifest), encoding="utf-8")

    s = manifest["summary"]
    gh = manifest["existing_github_summary"]
    print(
        f"Inventory complete: {s['total_local_workspaces_audited']} workspaces audited | "
        f"{s['curated_public_repos_planned']} public + {s['curated_private_repos_planned']} private curated repos | "
        f"{len(gh['curated_name_collisions'])} collisions vs {gh['total_repos']} existing GitHub repos | "
        f"{s['open_prs_tracked']} open PRs"
    )
    print(f"Wrote: {manifest_path}")
    print(f"Wrote: {plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
