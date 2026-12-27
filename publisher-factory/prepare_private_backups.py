#!/usr/bin/env python3
"""Private Vaults & Systems Backup Preparer for ThatAITechGuy.

Safe by default (--dry-run). Read-only on all user source workspaces; never
modifies or deletes source files, never leaks secrets/PII, never stages raw
chats, .sqlite databases, or oversized binaries, and NEVER mutates GitHub
unless both --push and --live are explicitly passed.

Usage examples:
  python3 prepare_private_backups.py --dry-run
  python3 prepare_private_backups.py --dry-run --repos teleion-private-recovery-vault
  python3 prepare_private_backups.py --push --github-owner ThatAITechGuy --pace-seconds 45 --live
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

import publish_all
import sanitizer
from publish_all import collect_repo_candidates

HERE = Path(__file__).resolve().parent
HOME = Path.home()
PROJECTS_DIR = HOME / "projects"

MANIFEST_OUT = HERE / "PRIVATE_BACKUP_MANIFEST.json"
LIVE_REPORT_OUT = HERE / "PRIVATE_BACKUP_LIVE_REPORT.json"
SYSTEM_SNAPSHOT_PATH = HERE / "templates" / "SYSTEM_SETUP_SNAPSHOT.md"
TRADING_STATUS_PATH = HERE / "private_vault_docs" / "TRADING_OSINT_LOCAL_SKELETON_STATUS.md"

DEFAULT_MAX_FILE_MB = 2.0
HARD_MAX_FILE_MB = 15.0

# Common directory & artifact excludes applied across private backup repos so
# collect_repo_candidates prunes virtualenvs, bundled runtimes, heavy media,
# databases, and auto-generated run dumps in O(1).
COMMON_PRIVATE_EXCLUDES: list[str] = [
    "**/.git/**",
    "**/.venv/**",
    "**/venv/**",
    "**/*-venv/**",
    "*-venv/**",
    "**/.evolution-venv/**",
    "**/.qa-venv/**",
    "**/.data-venv/**",
    "**/.poc-venv/**",
    "**/.orchestration-dev-venv/**",
    "**/.validation-venv/**",
    "**/.sparse-*/**",
    "**/node_modules/**",
    "**/__pycache__/**",
    "**/.pytest_cache/**",
    "**/.ruff_cache/**",
    "**/.tools/**",
    ".tools/**",
    "**/.openai/**",
    ".openai/**",
    "**/private/**",
    "private/**",
    "**/credentials/**",
    "credentials/**",
    "**/renders/**",
    "renders/**",
    "**/state/**",
    "state/**",
    "**/.env",
    ".env",
    "**/.DS_Store",
    ".DS_Store",
    "**/*.sqlite",
    "**/*.sqlite3",
    "**/*.sqlite-shm",
    "**/*.sqlite-wal",
    "**/*.db",
    "**/*.db-shm",
    "**/*.db-wal",
    "**/*.mp4",
    "**/*.mov",
    "**/*.mkv",
    "**/*.webm",
    "**/*.wav",
    "**/*.mp3",
    "**/*.m4a",
    "**/*.png",
    "**/*.jpg",
    "**/*.jpeg",
    "**/*.gif",
    "**/*.webp",
    "**/*.zip",
    "**/*.tar",
    "**/*.tar.gz",
    "**/*.tgz",
    "**/*.gz",
    "**/*.7z",
    "**/*.blend",
    "**/*.blend1",
    "**/*.pdf",
    "**/*.pid",
    "**/*.lock",
]


def build_private_backup_specs() -> list[dict[str, Any]]:
    """Define strictly sanitized source_mappings for all 4 private backup repos."""
    legacy_code_globs = [
        "README*",
        "RUNBOOK*",
        "WORKING*",
        "COMPLETION*",
        "OPERATIONS*",
        "GOAL.json",
        "MANIFEST.json",
        "Makefile",
        "ff",
        "config.json",
        "*.py",
        "*.md",
        "*.txt",
        "*.json",
        "*.js",
        "*.mjs",
        "*.ts",
        "*.css",
        "*.html",
        "*.sh",
        "*.csv",
        "source/**/*.py",
        "source/**/*.md",
        "source/**/*.txt",
        "source/**/*.json",
        "source/**/*.js",
        "source/**/*.mjs",
        "source/**/*.ts",
        "source/**/*.html",
        "source/**/*.css",
        "source/**/*.sh",
        "src/**/*.py",
        "src/**/*.js",
        "src/**/*.mjs",
        "src/**/*.ts",
        "src/**/*.md",
        "engines/**/*.py",
        "engines/**/*.md",
        "engines/**/*.json",
        "engines/**/*.txt",
        "tools/**/*.py",
        "tools/**/*.ts",
        "tools/**/*.js",
        "tools/**/*.mjs",
        "tools/**/*.json",
        "tools/**/*.md",
        "research/**/*.md",
        "research/**/*.txt",
        "research/**/*.json",
        "research/**/*.py",
        "licenses/**/*",
        "scenes/**/*.py",
        "scenes/**/*.json",
        "scenes/**/*.md",
        "configs/**/*.json",
        "design/**/*.py",
        "design/**/*.json",
        "design/**/*.md",
        "physics/**/*.py",
        "physics/**/*.json",
        "physics/**/*.md",
        "workflow/**/*.py",
        "workflow/**/*.json",
        "workflow/**/*.md",
        "editorial/**/*.py",
        "editorial/**/*.json",
        "editorial/**/*.md",
        "spatial/**/*.py",
        "spatial/**/*.json",
        "spatial/**/*.md",
        "gallery/**/*.json",
        "gallery/**/*.md",
        "art-series/**/*.py",
        "art-series/**/*.json",
        "motion-series/**/*.py",
        "motion-series/**/*.json",
        "fabric-series/**/*.py",
        "fabric-series/**/*.json",
        "procedure-series/**/*.py",
        "procedure-series/**/*.json",
        "art/**/*.py",
        "art/**/*.json",
        "metadata/**/*.json",
        "metadata/**/*.csv",
        "metadata/**/*.md",
        "records/**/*.json",
        "records/**/*.md",
        "public/**/*.json",
        "public/**/*.md",
        "public/**/*.txt",
        "api/**/*.json",
        "api/**/*.py",
        "acceptance_audits/**/*.json",
        "reference_kit/**/*.py",
        "reference_kit/**/*.md",
        "reference_kit/**/*.json",
        "tasks/**/*.py",
        "tasks/**/*.md",
        "tasks/**/*.json",
        "tasks/**/*.sql",
        "corrections/**/*.py",
        "corrections/**/*.md",
        "corrections/**/*.json",
        "benchmark-review/**/*.py",
        "benchmark-review/**/*.md",
        "benchmark-review/**/*.json",
        "reliability-review/**/*.py",
        "reliability-review/**/*.md",
        "reliability-review/**/*.json",
        "verification_probe/**/*.py",
        "verification_probe/**/*.json",
        "visual_runtime_preflight/**/*.py",
        "visual_runtime_preflight/**/*.json",
        "sandbox-probe/**/*.py",
        "sandbox-probe/**/*.json",
    ]
    legacy_excludes = COMMON_PRIVATE_EXCLUDES + [
        "logs/**",
        "**/logs/**",
        "review/**",
        "**/review/**",
        "films/**",
        "audio/**",
        "thumbnails/**",
        "originals/**",
        "local-import/**",
        "restored/**",
        "iterations/**",
        "receipts/**",
        "submissions/**",
        "sources/**",
        "cycles/**",
        "artifacts/**",
        "dist/**",
        "qa/**",
        "**/*.log",
        "**/*.jsonl",
        "**/*.srt",
        "**/*.vtt",
        "**/*.svg",
        "**/*.strings",
        "**/*.headers",
        "**/*.plist",
        "**/*.blob",
    ]

    return [
        # 1. teleion-private-recovery-vault (PRIVATE)
        {
            "repo_name": "teleion-private-recovery-vault",
            "visibility": "private",
            "tier": "private_backup",
            "title": "Teleion Private Recovery, System Setup & Internal Ops Vault",
            "description": "Strictly sanitized private backup of macOS system setup snapshot, Crash-Session-Recovery runbooks/outputs, and clean code/docs from research-operations, teleon-work-intake, work-reviews, and non-private Grokbot-Recovery scripts.",
            "topics": ["private-backup", "recovery-vault", "system-setup", "teleion-ops"],
            "license": "PROPRIETARY",
            "source_mappings": [
                {
                    "src": str(HERE / "templates"),
                    "dest": ".",
                    "include_globs": ["SYSTEM_SETUP_SNAPSHOT.md"],
                    "exclude_globs": [],
                },
                {
                    "src": str(HOME / "Crash-Session-Recovery-2026-12-27"),
                    "dest": "crash-session-recovery-2026-12-27",
                    "include_globs": [
                        "README.md",
                        "00_MASTER_RECOVERY_AND_RESTART_PLAN.md",
                        "01_WORK_ITEMS_CHUNKED/*",
                        "02_RESTART_PROMPTS_AND_RUNBOOKS/*",
                        "05_WORKSPACE_AND_SYSTEM_STATE/*",
                        "06_EXECUTION_OUTPUTS/*.md",
                        "06_EXECUTION_OUTPUTS/*.json",
                        "06_EXECUTION_OUTPUTS/pricing_fixes/*",
                        "06_EXECUTION_OUTPUTS/org_brain_benchmark/*.md",
                        "06_EXECUTION_OUTPUTS/org_brain_benchmark/*.py",
                        "06_EXECUTION_OUTPUTS/org_brain_benchmark/*.json",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "03_CODEX_SESSIONS/**",
                        "04_AGY_SESSIONS/**",
                        "**/*.jsonl",
                    ],
                },
                {
                    "src": str(
                        PROJECTS_DIR
                        / "research-operations/2026-10-22/backups/20261022-203956/snapshot/baltor"
                    ),
                    "dest": "research-operations/2026-10-22-snapshot-baltor",
                    "include_globs": [
                        "**/*.py",
                        "**/*.md",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "**/merge-inputs/**",
                        "**/*.jsonl",
                        "**/*.log",
                    ],
                },
                {
                    "src": str(PROJECTS_DIR / "teleon-work-intake"),
                    "dest": "teleon-work-intake",
                    "include_globs": ["*.py", "*.txt", "*.md", "*.json"],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "Runtime/**",
                        "runtime/**",
                        "**/*.jsonl",
                        "**/*.log",
                    ],
                },
                {
                    "src": str(PROJECTS_DIR / "work-review-2026-10-19"),
                    "dest": "work-review-2026-10-19",
                    "include_globs": ["**/*.py", "**/*.md", "**/*.txt", "**/*.json"],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + ["**/*.jsonl", "**/*.log"],
                },
                {
                    "src": str(PROJECTS_DIR / "work-review-2026-10-25"),
                    "dest": "work-review-2026-10-25",
                    "include_globs": [
                        "*.py",
                        "*.txt",
                        "*.md",
                        "deep-review-20261025-2130/*.py",
                        "deep-review-20261025-2130/*.txt",
                        "deep-review-20261025-2130/*.md",
                        "deep-review-20261025-2130/recovered-runtime/**/*.py",
                        "deep-review-20261025-2130/recovered-runtime/**/*.md",
                        "deep-review-20261025-2130/recovered-runtime/**/*.txt",
                        "deep-review-20261025-2130/recovered-runtime/**/*.json",
                        "improvement-20261025-192755/*.txt",
                        "recursive-folders-20261025-202235/*.txt",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "**/*sessions*.json",
                        "**/*drive_root*.json",
                        "**/*.jsonl",
                        "**/*.log",
                    ],
                },
                {
                    "src": str(HOME / "Grokbot-Recovery-20261226"),
                    "dest": "grokbot-recovery-20261226",
                    "include_globs": [
                        "README.md",
                        "coverage.json",
                        "tools/*.py",
                        "tools/*.md",
                        "public/*.md",
                        "public/*.json",
                        "projects/*.md",
                        "projects/*.py",
                        "projects/*.csv",
                        "mentions/*.md",
                        "archives/README.md",
                        "archives/*.py",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "private/**",
                        "drive/**",
                        "work-notes/**",
                        "archives/drive/**",
                        "pilot/**",
                        "previous/**",
                        "**/Open.html",
                        "**/*.jsonl",
                        "**/*.log",
                        "**/*.blob",
                    ],
                },
            ],
        },
        # 2. teleion-trading-and-osint-private (PRIVATE)
        {
            "repo_name": "teleion-trading-and-osint-private",
            "visibility": "private",
            "tier": "private_backup",
            "title": "Teleion Quant Trading, Screening, OSINT & ML Platform (Private Backup)",
            "description": "Strictly sanitized private code/config-example/docs backup of alpha-101, alpha-radar, cpsh_screen, opencode-osint-v2, and my-ml-platform (excluding credentials/, venvs, SQLite, .env, and oversized data blobs).",
            "topics": ["private-backup", "quant-research", "osint", "ml-platform"],
            "license": "PROPRIETARY",
            "source_mappings": [
                {
                    "src": str(HERE / "private_vault_docs"),
                    "dest": ".",
                    "include_globs": ["TRADING_OSINT_LOCAL_SKELETON_STATUS.md"],
                    "exclude_globs": [],
                },
                *[
                    {
                        "src": str(src_path),
                        "dest": dest_name,
                        "include_globs": [
                            "**/*.py",
                            "**/*.md",
                            "**/*.txt",
                            "**/*.sql",
                            "**/*.tf",
                            "**/*.yaml",
                            "**/*.yml",
                            "**/*.toml",
                            "**/*.json",
                            "**/*.csv",
                            "**/*.sh",
                            "**/.env.example",
                            "**/.env.template",
                            "**/.env.sample",
                        ],
                        "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                            "data/raw/**",
                            "data/logs/**",
                            "**/*.log",
                            "**/*.jsonl",
                        ],
                    }
                    for src_path, dest_name in [
                        (PROJECTS_DIR / "alpha-101", "alpha-101"),
                        (PROJECTS_DIR / "alpha-radar", "alpha-radar"),
                        (HOME / "cpsh_screen", "cpsh_screen"),
                        (PROJECTS_DIR / "opencode-osint-v2", "opencode-osint-v2"),
                        (PROJECTS_DIR / "my-ml-platform", "my-ml-platform"),
                    ]
                ],
            ],
        },
        # 3. teleion-legacy-labs-archive-private (PRIVATE)
        {
            "repo_name": "teleion-legacy-labs-archive-private",
            "visibility": "private",
            "tier": "private_backup",
            "title": "Teleion Historical Labs Code & Metadata Archive (14 Labs, Private)",
            "description": "Strictly sanitized code/markdown/JSON private archive of 14 historical November 2026 motion, cinema, arcade, file-forge, and worker labs (excluding venvs, renders, videos, audio, images, zips, and SQLite DBs).",
            "topics": ["private-backup", "legacy-archive", "motion-labs", "teleion-labs"],
            "license": "PROPRIETARY",
            "source_mappings": [
                *[
                    {
                        "src": str(src_path),
                        "dest": dest_name,
                        "include_globs": legacy_code_globs,
                        "exclude_globs": legacy_excludes,
                    }
                    for src_path, dest_name in [
                        (PROJECTS_DIR / "motion-lab-2026-11-07", "motion-lab-2026-11-07"),
                        (PROJECTS_DIR / "motion-lab-2026-11-08", "motion-lab-2026-11-08"),
                        (PROJECTS_DIR / "motion-lab-2026-11-08-studio", "motion-lab-2026-11-08-studio"),
                        (PROJECTS_DIR / "teleion-gallery-cinema-2026-11-09", "teleion-gallery-cinema-2026-11-09"),
                        (PROJECTS_DIR / "teleion-social-batch-2026-11-09", "teleion-social-batch-2026-11-09"),
                        (PROJECTS_DIR / "teleion-variant-lab-2026-11-09", "teleion-variant-lab-2026-11-09"),
                        (PROJECTS_DIR / "teleion-visual-studies-2026-11-06", "teleion-visual-studies-2026-11-06"),
                        (PROJECTS_DIR / "teleion-volume-two-2026-11-06", "teleion-volume-two-2026-11-06"),
                        (PROJECTS_DIR / "tensorart-library-2026-11-08", "tensorart-library-2026-11-08"),
                        (PROJECTS_DIR / "lumen-arcade-2026-11-06", "lumen-arcade-2026-11-06"),
                        (HOME / "file-forge", "file-forge"),
                        (PROJECTS_DIR / "herma-history-2026-11-01", "herma-history-2026-11-01"),
                        (PROJECTS_DIR / "herma-history-worker", "herma-history-worker"),
                    ]
                ],
                # 14th legacy lab: teleion-worker (all worker/module code & manifests + challenge .py/.md; excludes 11k deep run JSONs)
                {
                    "src": str(PROJECTS_DIR / "teleion-worker"),
                    "dest": "teleion-worker",
                    "include_globs": [
                        "worker.py",
                        "loop_policy.json",
                        "local_queue_requirements.json",
                        "current_claim.json",
                        "change_monitor/**/*.py",
                        "change_monitor/**/*.md",
                        "change_monitor/**/*.json",
                        "local_fabric/**/*.py",
                        "local_fabric/**/*.md",
                        "local_fabric/**/*.json",
                        "real_estate/**/*.py",
                        "real_estate/**/*.md",
                        "real_estate/**/*.json",
                        "challenges/**/*.py",
                        "challenges/**/*.md",
                    ],
                    "exclude_globs": legacy_excludes + [
                        "**/target/**",
                        "**/bundle/**",
                        "**/vendor/**",
                        "**/build/**",
                        "**/output/**",
                        "**/outputs/**",
                        "**/*.rs",
                        "**/*.h",
                        "**/*.awk",
                        "**/*.ok",
                    ],
                },
            ],
        },
        # 4. teleion-active-git-mirrors-private (PRIVATE)
        {
            "repo_name": "teleion-active-git-mirrors-private",
            "visibility": "private",
            "tier": "private_backup",
            "title": "Teleion Active Workspaces Sanitized Private Mirror (Baltor, Omni-Kaggle, Fabric-Layers)",
            "description": "Clean sanitized mirror snapshot of unpushed local code and docs from baltor, omni-kaggle-testbed, and teleion-fabric-layers (branch feature/trace-guided-weight-edits), excluding .git, venvs, node_modules, zips, and heavy assets > 2 MiB.",
            "topics": ["private-backup", "git-mirror", "teleion-fabric", "omni-kaggle", "baltor"],
            "license": "PROPRIETARY",
            "source_mappings": [
                {
                    "src": str(PROJECTS_DIR / "baltor"),
                    "dest": "baltor",
                    "include_globs": [
                        "agent-kits/*.py",
                        "agent-kits/*.json",
                        "agent-kits/*.html",
                        "agent-kits/tests/*.py",
                        "job-discovery/expanded-boards.json",
                        "venture-studio/skills/**/*.py",
                        "venture-studio/skills/**/*.md",
                        "venture-studio/skills/**/*.yaml",
                        "video-lab/Makefile",
                        "video-lab/README.md",
                        "video-lab/render.sh",
                        "video-lab/receipt.json",
                        "video-lab/content/*",
                        "video-lab/docs/*",
                        "video-lab/source/*",
                        "video-lab/src/*.py",
                        "video-lab/storyboards/*.json",
                        "video-lab/report/*.html",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "**/artifacts/**",
                        "**/runs/**",
                        "**/results/**",
                        "**/out/**",
                        "**/archives/**",
                        "**/logs/**",
                        "**/*.jsonl",
                    ],
                },
                {
                    "src": str(PROJECTS_DIR / "omni-kaggle-testbed"),
                    "dest": "omni-kaggle-testbed",
                    "include_globs": [
                        "README.md",
                        "AGENTS.md",
                        "*.py",
                        "address_lab/**/*.py",
                        "address_lab/**/*.md",
                        "address_lab/**/*.json",
                        "cpu_lab/**/*.py",
                        "cpu_lab/**/*.md",
                        "cpu_lab/**/*.json",
                        "data_factory/**/*.py",
                        "data_factory/**/*.md",
                        "data_factory/**/*.json",
                        "decision_rag/**/*.py",
                        "decision_rag/**/*.md",
                        "decision_rag/**/*.json",
                        "development-mvp/**/*.py",
                        "development-mvp/**/*.md",
                        "development-mvp/**/*.json",
                        "frontier_edit/**/*.py",
                        "frontier_edit/**/*.md",
                        "frontier_edit/**/*.json",
                        "lab/**/*.py",
                        "lab/**/*.md",
                        "long_edit/**/*.py",
                        "long_edit/**/*.md",
                        "long_edit/**/*.json",
                        "main_showcase/**/*.py",
                        "main_showcase/**/*.md",
                        "name_lab/**/*.py",
                        "name_lab/**/*.md",
                        "orchestration_lab/**/*.py",
                        "orchestration_lab/**/*.md",
                        "poc_lab/**/*.py",
                        "poc_lab/**/*.md",
                        "population_lab/**/*.py",
                        "population_lab/**/*.md",
                        "portfolio_lab/**/*.py",
                        "portfolio_lab/**/*.md",
                        "research/*.py",
                        "research/*.md",
                        "research/*/*.py",
                        "research/*/*.md",
                        "retrieval_edits/**/*.py",
                        "retrieval_edits/**/*.md",
                        "router_lab/**/*.py",
                        "router_lab/**/*.md",
                        "semantic_assembly/**/*.py",
                        "semantic_assembly/**/*.md",
                        "testbed/**/*.py",
                        "testbed/**/*.md",
                        "tests/**/*.py",
                        "tests_address/**/*.py",
                        "tests_names/**/*.py",
                        "tests_population/**/*.py",
                        "visual_lab/**/*.py",
                        "visual_lab/**/*.md",
                        "weight_framework/**/*.py",
                        "weight_framework/**/*.md",
                        "weight_lab/**/*.py",
                        "weight_lab/**/*.md",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + [
                        "kaggle-*/**",
                        "*-smoke*/**",
                        "*output*/**",
                        "verification/**",
                        "site/**",
                        "Drive-Archive/**",
                        "**/logs/**",
                        "**/*.log",
                        "**/*.jsonl",
                        "**/*.csv",
                    ],
                },
                {
                    "src": str(PROJECTS_DIR / "teleion-fabric-layers"),
                    "dest": "teleion-fabric-layers",
                    "include_globs": [
                        "README.md",
                        "LICENSE",
                        ".gitignore",
                        "docs/**/*",
                        "agents/**/*",
                        "agent-prompt/**/*",
                        "film-engine/**/*",
                        "hackathon/**/*",
                        "layout-lab/**/*",
                        "omninode/**/*",
                        "sandbox/**/*",
                        "scripts/**/*",
                        "teleionlabs/**/*",
                        "templates/**/*",
                        "tests/**/*",
                        "tools/**/*",
                    ],
                    "exclude_globs": COMMON_PRIVATE_EXCLUDES + ["**/*.jsonl", "**/*.log"],
                },
            ],
        },
    ]


def _sanitize_path_display(path_str: str) -> str:
    return path_str.replace(str(HOME), "$HOME")


def summarize_quarantine_reasons(quarantined: list[dict[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for item in quarantined:
        codes = {r.get("code", "unknown") for r in item.get("reasons", [])}
        for code in codes:
            counts[code] += 1
    return dict(sorted(counts.items()))


def render_private_repo_readme(
    repo_spec: dict[str, Any], owner: str, file_count: int, total_bytes: int
) -> str:
    topics = ", ".join(f"`{t}`" for t in repo_spec.get("topics", []))
    lines = [
        f"# {repo_spec['title']}",
        "",
        f"> Strictly sanitized **PRIVATE** backup repository (`{owner}/{repo_spec['repo_name']}`).",
        "",
        repo_spec["description"],
        "",
        "## Backup Snapshot Summary",
        "",
        f"- **Visibility:** `private` (enforced)",
        f"- **Verified Sanitized Files:** `{file_count}` (`{total_bytes / 1024:.1f} KiB`)",
        f"- **Topics:** {topics}",
        "",
        "## Security & Sanitization Guarantee",
        "",
        "Every file in this private backup passed `sanitizer.py` with `0` blocking violations before staging and again on the final staged tree before push. Raw secrets, OAuth credentials, `.env` files, personal emails, private Google Drive URLs, raw chat session dumps, `.sqlite` databases, virtualenvs, and binaries above the configured size cap are strictly excluded.",
        "",
    ]
    return "\n".join(lines)


def push_private_repo_live(
    repo_spec: dict[str, Any],
    collection: dict[str, Any],
    owner: str,
    *,
    max_file_bytes: int,
    viewer: tuple[str, int] | None = None,
    step_pause_seconds: float = 2.5,
) -> dict[str, Any]:
    """Stage one strictly PRIVATE repo in temp dir, verify sanitizer.scan_tree, create --private if needed, and push."""
    if repo_spec.get("visibility") != "private":
        raise RuntimeError(
            f"SAFETY ABORT: {repo_spec['repo_name']} visibility is not 'private'!"
        )
    repo_name = repo_spec["repo_name"]
    repo_full = f"{owner}/{repo_name}"
    if not collection["post_filter_ok"]:
        raise RuntimeError(f"Refusing to push {repo_full}: post-filter sanitizer failed!")
    if collection["file_count"] == 0:
        return {"repo": repo_full, "status": "skipped_empty"}

    started_utc = dt.datetime.now(dt.timezone.utc).isoformat()
    with tempfile.TemporaryDirectory(prefix=f"priv-stage-{repo_name}-") as tmpdir:
        stage_root = Path(tmpdir)
        for src_path, archive_rel, _ in collection["passed_files"]:
            dst = stage_root / archive_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst)

        gitignore_src = HERE / "templates" / "gitignore.teleion"
        if gitignore_src.exists() and not (stage_root / ".gitignore").exists():
            shutil.copy2(gitignore_src, stage_root / ".gitignore")
        if not (stage_root / "README.md").exists():
            (stage_root / "README.md").write_text(
                render_private_repo_readme(
                    repo_spec, owner, collection["file_count"], collection["total_bytes"]
                ),
                encoding="utf-8",
            )

        # Mandatory final gate: scan the ENTIRE staged directory before git init/push!
        final_scan = sanitizer.scan_tree(
            stage_root, max_file_bytes=max_file_bytes, prune_forbidden_dirs=False
        )
        if not final_scan.ok:
            raise RuntimeError(
                f"ABORTED LIVE PUSH for {repo_full}: final staged scan failed "
                f"with {final_scan.files_blocked} blocked files"
            )

        # Extra strict local-path check on SYSTEM_SETUP_SNAPSHOT.md if staged
        staged_snap = stage_root / "SYSTEM_SETUP_SNAPSHOT.md"
        if staged_snap.exists():
            snap_ok, snap_findings, _ = sanitizer.scan_file(
                staged_snap,
                "SYSTEM_SETUP_SNAPSHOT.md",
                max_file_bytes=max_file_bytes,
                strict_local_paths=True,
            )
            if not snap_ok:
                raise RuntimeError(
                    f"ABORTED LIVE PUSH for {repo_full}: SYSTEM_SETUP_SNAPSHOT.md failed strict_local_paths ({len(snap_findings)} findings)"
                )

        def run_git(*cmd: str) -> None:
            subprocess.run(["git", "-C", str(stage_root), *cmd], check=True)

        run_git("init", "-b", "main")
        # GitHub noreply commit author so personal email is never written to git history
        if viewer and owner.lower() == viewer[0].lower():
            run_git("config", "user.name", viewer[0])
            run_git("config", "user.email", f"{viewer[1]}+{viewer[0]}@users.noreply.github.com")
        else:
            run_git("config", "user.name", owner)
            run_git("config", "user.email", f"{owner}@users.noreply.github.com")

        # Homebrew curl/osxkeychain HTTPS pack push fix (prevents HTTP 401 rewind on >1 MiB packs)
        run_git("config", "http.postBuffer", "104857600")
        run_git("config", "http.version", "HTTP/1.1")

        run_git("add", "-A")
        run_git("commit", "-m", f"Initial sanitized private backup: {repo_name}")

        # Check if remote repo exists; if not, create STRICTLY --private
        exists_proc = subprocess.run(
            ["gh", "repo", "view", repo_full, "--json", "isPrivate"],
            capture_output=True,
            text=True,
        )
        created_new = False
        if exists_proc.returncode != 0:
            create_target = (
                repo_name if (viewer and owner.lower() == viewer[0].lower()) else repo_full
            )
            subprocess.run(
                [
                    "gh",
                    "repo",
                    "create",
                    create_target,
                    "--private",
                    "--description",
                    repo_spec["description"][:350],
                ],
                check=True,
            )
            created_new = True
            if step_pause_seconds > 0:
                time.sleep(step_pause_seconds)
        else:
            # Guardrail: refuse to push a private backup into an existing PUBLIC repo!
            try:
                meta = json.loads(exists_proc.stdout)
                if meta.get("isPrivate") is not True:
                    raise RuntimeError(
                        f"SAFETY ABORT: Existing repo {repo_full} is NOT private (isPrivate={meta.get('isPrivate')})!"
                    )
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Could not verify visibility of existing {repo_full}: {exc}")

        remote_url = f"https://github.com/{repo_full}.git"
        run_git("remote", "add", "origin", remote_url)
        subprocess.run(
            [
                "git",
                "-C",
                str(stage_root),
                "-c",
                "credential.helper=",
                "-c",
                "credential.https://github.com.helper=!/opt/homebrew/bin/gh auth git-credential",
                "push",
                "-u",
                "origin",
                "main",
            ],
            check=True,
        )

        # Verify remote visibility & branch via GitHub API
        verify_proc = subprocess.run(
            ["gh", "api", f"repos/{repo_full}", "--jq", "{html_url, default_branch, visibility, private, size}"],
            capture_output=True,
            text=True,
        )
        verified_meta: dict[str, Any] = {}
        if verify_proc.returncode == 0 and verify_proc.stdout.strip():
            try:
                verified_meta = json.loads(verify_proc.stdout)
            except Exception:
                verified_meta = {"raw": verify_proc.stdout.strip()}

    return {
        "repo": repo_full,
        "url": f"https://github.com/{repo_full}",
        "visibility": "private",
        "status": "pushed",
        "created_new": created_new,
        "started_utc": started_utc,
        "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "files": collection["file_count"],
        "bytes": collection["total_bytes"],
        "final_staged_scan_ok": True,
        "verified": verified_meta,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Prepare & verify strictly sanitized private backup repositories (dry-run by default)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run read-only collection, sanitizer verification, and write PRIVATE_BACKUP_MANIFEST.json (default).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Execute live private GitHub repo creation & push (requires --push and gh auth login).",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Enable push stage (dry-run audits only unless --live is also passed).",
    )
    parser.add_argument(
        "--github-owner",
        default="ThatAITechGuy",
        help="Target GitHub owner for private backup repos (default: ThatAITechGuy).",
    )
    parser.add_argument(
        "--repos",
        help="Comma-separated subset of private backup repo names to process (default: all 4).",
    )
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=DEFAULT_MAX_FILE_MB,
        help=f"Maximum single file size in MiB (default: {DEFAULT_MAX_FILE_MB}, ceiling: {HARD_MAX_FILE_MB}).",
    )
    parser.add_argument(
        "--pace-seconds",
        type=float,
        default=45.0,
        help="Human-paced wait in seconds (with ±15%% jitter) between live repo pushes (default: 45.0).",
    )
    args = parser.parse_args(argv)

    if args.live and args.dry_run:
        print("Error: cannot combine --live and --dry-run", file=sys.stderr)
        return 2
    if args.max_file_mb > HARD_MAX_FILE_MB or args.max_file_mb <= 0:
        print(f"Error: --max-file-mb must be in (0, {HARD_MAX_FILE_MB}]", file=sys.stderr)
        return 2

    live = bool(args.live) and bool(args.push)
    if args.live and not args.push:
        print("Note: --live passed without --push; running dry-run audit only.", flush=True)

    max_file_bytes = int(args.max_file_mb * 1024 * 1024)
    owner = args.github_owner

    # Verify SYSTEM_SETUP_SNAPSHOT.md & TRADING_OSINT_LOCAL_SKELETON_STATUS.md with strict_local_paths=True
    strict_doc_checks: dict[str, Any] = {}
    for label, doc_path in [
        ("SYSTEM_SETUP_SNAPSHOT.md", SYSTEM_SNAPSHOT_PATH),
        ("TRADING_OSINT_LOCAL_SKELETON_STATUS.md", TRADING_STATUS_PATH),
    ]:
        if not doc_path.exists():
            strict_doc_checks[label] = {"exists": False, "ok": False, "findings": ["missing_file"]}
        else:
            ok, findings, sz = sanitizer.scan_file(
                doc_path, label, max_file_bytes=max_file_bytes, strict_local_paths=True
            )
            strict_doc_checks[label] = {
                "exists": True,
                "ok": ok,
                "size_bytes": sz,
                "size_kib": round(sz / 1024.0, 2),
                "findings": [f.to_dict() for f in findings],
            }

    specs = build_private_backup_specs()
    if args.repos:
        wanted = {r.strip() for r in args.repos.split(",") if r.strip()}
        specs = [s for s in specs if s["repo_name"] in wanted]
        if not specs:
            print(f"Error: no matching private backup repos for --repos={args.repos}", file=sys.stderr)
            return 2

    # Never invoke `gh` network calls during dry-run!
    viewer: tuple[str, int] | None = None
    if live:
        gh_authed, gh_msg = publish_all.check_gh_auth()
        if not gh_authed:
            print("ABORT: GitHub CLI is not authenticated. Run `gh auth login` first.", file=sys.stderr)
            print(gh_msg, file=sys.stderr)
            return 2
        viewer = publish_all.get_gh_viewer()

    mode_label = "LIVE-PUSH" if live else "DRY-RUN"
    print(
        f"=== Teleion Private Backups Preparer [{mode_label}] | owner={owner} | "
        f"max_file_mb={args.max_file_mb:.1f} | pace={args.pace_seconds:.1f}s ===",
        flush=True,
    )

    print("\n--- Strict Sanitized System Snapshot Checks (strict_local_paths=True) ---", flush=True)
    all_strict_docs_ok = True
    for label, info in strict_doc_checks.items():
        all_strict_docs_ok = all_strict_docs_ok and bool(info["ok"])
        print(
            f"  {label:40s} | size={info.get('size_kib', 0):6.2f} KiB | "
            f"findings={len(info['findings'])} | {'PASS' if info['ok'] else 'FAIL'}",
            flush=True,
        )

    collections: dict[str, dict[str, Any]] = {}
    push_results: list[dict[str, Any]] = []
    total_files = 0
    total_bytes = 0
    total_quarantined = 0
    all_post_filter_ok = True

    print("\n--- Private Backup Repositories (Sanitizer-Verified) ---", flush=True)
    print(
        f"{'Repository':40s} | {'Vis':>7s} | {'Files':>5s} | {'Clean KiB':>10s} | {'Quarantined':>11s} | {'Gate':>6s}",
        flush=True,
    )
    print("-" * 94, flush=True)

    for idx, spec in enumerate(specs):
        assert spec["visibility"] == "private", f"Non-private spec rejected: {spec['repo_name']}"
        coll = collect_repo_candidates(spec, max_file_bytes=max_file_bytes)
        collections[spec["repo_name"]] = coll
        total_files += coll["file_count"]
        total_bytes += coll["total_bytes"]
        total_quarantined += coll["quarantined_count"]
        all_post_filter_ok = all_post_filter_ok and bool(coll["post_filter_ok"])
        gate = "PASS" if coll["post_filter_ok"] else "FAIL"
        print(
            f"{spec['repo_name']:40s} | {'private':>7s} | {coll['file_count']:5d} | "
            f"{coll['total_bytes'] / 1024:10.1f} | {coll['quarantined_count']:11d} | {gate:>6s}",
            flush=True,
        )
        if live:
            if idx > 0 and args.pace_seconds > 0:
                jitter = random.uniform(-0.15, 0.15) * args.pace_seconds
                wait_s = max(5.0, args.pace_seconds + jitter)
                print(
                    f"    [human pace] waiting {wait_s:.1f}s before next private repo ({idx + 1}/{len(specs)})...",
                    flush=True,
                )
                time.sleep(wait_s)
            res = push_private_repo_live(
                spec,
                coll,
                owner,
                max_file_bytes=max_file_bytes,
                viewer=viewer,
            )
            push_results.append(res)
            print(
                f"    -> LIVE [{idx + 1}/{len(specs)}] {res['url']} "
                f"(visibility={res.get('visibility')}, created={res.get('created_new')}, files={res.get('files')})",
                flush=True,
            )

    print("-" * 94, flush=True)
    print(
        f"{'TOTAL (' + str(len(specs)) + ' private backup repos)':40s} | {'private':>7s} | "
        f"{total_files:5d} | {total_bytes / 1024:10.1f} | {total_quarantined:11d} | "
        f"{'PASS' if all_post_filter_ok else 'FAIL':>6s}",
        flush=True,
    )

    per_repo_manifest: dict[str, Any] = {}
    for spec in specs:
        rname = spec["repo_name"]
        coll = collections[rname]
        q_reasons = summarize_quarantine_reasons(coll["quarantined"])
        per_repo_manifest[rname] = {
            "repo_name": rname,
            "target_repo": f"{owner}/{rname}",
            "visibility": "private",
            "title": spec["title"],
            "description": spec["description"],
            "topics": spec["topics"],
            "source_count": len(spec["source_mappings"]),
            "sources": [
                {
                    "src": _sanitize_path_display(m["src"]),
                    "dest": m["dest"],
                }
                for m in spec["source_mappings"]
            ],
            "file_count": coll["file_count"],
            "total_bytes": coll["total_bytes"],
            "total_kib": round(coll["total_bytes"] / 1024.0, 2),
            "total_mib": round(coll["total_bytes"] / (1024.0 * 1024.0), 2),
            "quarantined_count": coll["quarantined_count"],
            "quarantined_reasons_summary": q_reasons,
            "quarantined_sample": [
                {
                    "archive_rel": q["archive_rel"],
                    "size_bytes": q["size_bytes"],
                    "codes": sorted({r.get("code", "unknown") for r in q.get("reasons", [])}),
                }
                for q in coll["quarantined"][:25]
            ],
            "missing_sources": [_sanitize_path_display(ms) for ms in coll["missing_sources"]],
            "post_filter_ok": coll["post_filter_ok"],
            "post_filter_blocks": coll["post_filter_blocks"],
            "passed_files_sample": [rel for _, rel, _ in coll["passed_files"][:25]],
        }

    manifest_payload = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": mode_label,
        "github_owner": owner,
        "enforced_visibility": "private",
        "max_file_mb": args.max_file_mb,
        "max_file_bytes": max_file_bytes,
        "pace_seconds": args.pace_seconds,
        "strict_doc_checks": strict_doc_checks,
        "all_strict_docs_ok": all_strict_docs_ok,
        "summary": {
            "repo_count": len(specs),
            "total_clean_files": total_files,
            "total_clean_bytes": total_bytes,
            "total_clean_kib": round(total_bytes / 1024.0, 2),
            "total_clean_mib": round(total_bytes / (1024.0 * 1024.0), 2),
            "total_quarantined_files": total_quarantined,
            "all_post_filter_ok": all_post_filter_ok,
        },
        "repos": per_repo_manifest,
        "push_results": push_results,
    }

    out_path = LIVE_REPORT_OUT if live else MANIFEST_OUT
    out_path.write_text(
        json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"\nWrote manifest: {out_path}", flush=True)

    # Also verify that our written manifest itself contains zero secrets / zero local home paths!
    man_ok, man_findings, _ = sanitizer.scan_file(
        out_path, out_path.name, max_file_bytes=HARD_MAX_FILE_MB * 1024 * 1024, strict_local_paths=True
    )
    print(
        f"Manifest self-scan (strict_local_paths=True): {'PASS' if man_ok else 'FAIL'} "
        f"(findings={len(man_findings)})",
        flush=True,
    )

    if not all_post_filter_ok or not all_strict_docs_ok or not man_ok:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
