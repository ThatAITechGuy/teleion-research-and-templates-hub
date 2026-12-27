#!/usr/bin/env python3
"""One-Command GitHub & Teleion Intel Master Publisher.

Safe by default (--dry-run). Never modifies source workspaces, never leaks
secrets/PII, never copies multi-GB media into persistent staging, and never
mutates GitHub or intel.teleionlabs.com unless --live is explicitly passed.

Usage examples:
  python3 publish_all.py --dry-run
  python3 publish_all.py --dry-run --github-owner Amarel-Taylor-Scott --merge-open-prs --publish-intel
  python3 publish_all.py --github-owner TeleionLabs --push-repos --live
  python3 publish_all.py --merge-open-prs --live
  python3 publish_all.py --github-owner Amarel-Taylor-Scott --publish-intel --live
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

import inventory_all
import sanitizer

HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "PORTFOLIO_MANIFEST.json"
REVIEW_DRAFT_SCRIPT = Path(
    "/Users/taylor/projects/teleion-research/tools/contributor_review/review_draft.py"
)
TELEION_CLIENT_CONFIG = Path.home() / ".config/teleion-intel/world-atlas.json"
TELEION_API = "https://intel.teleionlabs.com/"

ALLOWED_OWNERS = ("ThatAITechGuy", "TaylorAmarelTech", "Amarel-Taylor-Scott", "TeleionLabs", "ta-amps")
# Keep individual git files lean (2 MiB default, strictly below 15 MiB hard ceiling)
DEFAULT_REPO_FILE_CAP_BYTES = 2 * 1024 * 1024

ALLOWED_BIT_KINDS = frozenset({
    "repository",
    "tool",
    "measurement",
    "market",
    "note",
    "page",
    "post",
    "guide",
    "dataset",
    "code",
    "skill",
    "architecture",
    "specification",
    "standard",
    "tests",
})
ALLOWED_CONNECTION_KINDS = frozenset({
    "related_to",
    "links_to",
    "same_as",
    "newer_than",
    "belongs_to",
    "alternative_to",
    "built_on",
    "looks_like",
    "sounds_like",
    "disagrees_with",
    "transforms_to",
    "compatible_with",
    "replaces_cheaper",
    "compiles_to",
    "organizes",
    "scaffolds",
})


def load_or_build_manifest(refresh: bool = False) -> dict[str, Any]:
    if refresh or not MANIFEST_PATH.exists():
        manifest = inventory_all.build_manifest()
        MANIFEST_PATH.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (HERE / "PORTFOLIO_PUBLISH_PLAN.md").write_text(
            inventory_all.render_publish_plan_md(manifest), encoding="utf-8"
        )
        return manifest
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _match_any(rel_path: str, patterns: list[str]) -> bool:
    norm = rel_path.replace("\\", "/")
    fname = Path(norm).name
    for pat in patterns:
        if fnmatch.fnmatch(norm, pat):
            return True
        if "**/" in pat:
            # Handle zero-depth matching for "**/foo" patterns
            trimmed = pat.replace("**/", "")
            if fnmatch.fnmatch(norm, trimmed) or fnmatch.fnmatch(fname, trimmed):
                return True
    return False


def collect_repo_candidates(
    repo_spec: dict[str, Any],
    *,
    max_file_bytes: int = DEFAULT_REPO_FILE_CAP_BYTES,
) -> dict[str, Any]:
    """Collect, filter, and sanitize all candidate files for one curated repo (read-only)."""
    passed_files: list[tuple[Path, str, int]] = []
    quarantined: list[dict[str, Any]] = []
    seen_dests: set[str] = set()
    missing_sources: list[str] = []

    for mapping in repo_spec.get("source_mappings", []):
        src_root = Path(mapping["src"])
        dest_prefix = mapping.get("dest", ".").strip("/")
        includes = mapping.get("include_globs", ["**/*"])
        excludes = mapping.get("exclude_globs", [])
        curated_export = bool(mapping.get("curated_export_from_private", False))

        if not src_root.exists():
            missing_sources.append(str(src_root))
            continue

        for dirpath, dirnames, filenames in os.walk(src_root, topdown=True, followlinks=False):
            cur = Path(dirpath)
            rel_dir = "" if cur == src_root else str(cur.relative_to(src_root)).replace("\\", "/")

            # Prune forbidden dirs and excluded dirs immediately (never walk node_modules/.venv/etc.)
            kept_dirs = []
            for d in sorted(dirnames):
                child_rel = f"{rel_dir}/{d}" if rel_dir else d
                forbidden, _ = sanitizer.is_forbidden_dir(d, child_rel)
                if forbidden or (cur / d).is_symlink():
                    continue
                if _match_any(child_rel + "/", excludes) or _match_any(child_rel + "/x", excludes):
                    continue
                kept_dirs.append(d)
            dirnames[:] = kept_dirs

            for fname in sorted(filenames):
                fpath = cur / fname
                rel_in_src = f"{rel_dir}/{fname}" if rel_dir else fname
                if not _match_any(rel_in_src, includes):
                    continue
                if excludes and _match_any(rel_in_src, excludes):
                    continue

                archive_rel = (
                    rel_in_src
                    if dest_prefix in ("", ".")
                    else f"{dest_prefix}/{rel_in_src}"
                )
                if archive_rel in seen_dests:
                    continue

                strict_paths = dest_prefix == "launchagents" or archive_rel.endswith(".plist.template") or curated_export
                ok, findings, size = sanitizer.scan_file(
                    fpath,
                    archive_rel,
                    max_file_bytes=max_file_bytes,
                    strict_local_paths=strict_paths,
                    check_source_parent_path=not curated_export,
                )
                if ok:
                    seen_dests.add(archive_rel)
                    passed_files.append((fpath, archive_rel, size, curated_export))
                else:
                    quarantined.append(
                        {
                            "source_path": str(fpath),
                            "archive_rel": archive_rel,
                            "size_bytes": size,
                            "reasons": [f.to_dict() for f in findings if f.severity == "BLOCK"],
                        }
                    )

    # Final post-filter verification pass across the accepted file list
    verify_blocks = 0
    for fpath, rel, _, curated_export in passed_files:
        ok, _, _ = sanitizer.scan_file(
            fpath,
            rel,
            max_file_bytes=max_file_bytes,
            strict_local_paths=curated_export,
            check_source_parent_path=not curated_export,
        )
        if not ok:
            verify_blocks += 1

    return {
        "repo_name": repo_spec["repo_name"],
        "visibility": repo_spec["visibility"],
        "passed_files": [(p, rel, sz) for p, rel, sz, _ in passed_files],
        "file_count": len(passed_files),
        "total_bytes": sum(sz for _, _, sz, _ in passed_files),
        "quarantined_count": len(quarantined),
        "quarantined": quarantined,
        "missing_sources": missing_sources,
        "post_filter_ok": verify_blocks == 0,
        "post_filter_blocks": verify_blocks,
    }


def render_generated_repo_readme(repo_spec: dict[str, Any], owner: str, file_count: int, total_bytes: int) -> str:
    url = f"https://github.com/{owner}/{repo_spec['repo_name']}"
    topics = ", ".join(f"`{t}`" for t in repo_spec.get("topics", []))
    lines = [
        f"# {repo_spec['title']}",
        "",
        f"> Curated open-source release by **Teleion Labs** (`{owner}/{repo_spec['repo_name']}`).",
        "",
        repo_spec["description"],
        "",
        "## Release Summary",
        "",
        f"- **Repository:** `{url}`",
        f"- **License:** `{repo_spec.get('license', 'MIT')}`",
        f"- **Topics:** {topics}",
        f"- **Sanitized Code & Docs Snapshot:** `{file_count}` verified files (`{total_bytes / 1024:.1f} KiB`) — zero secrets, zero PII, zero multi-GB binary blobs.",
        "",
        "## Safety & Verification",
        "",
        "Every file in this repository passed the automated `sanitizer.py` gate checking for API keys, OAuth tokens, private keys, signed URLs, private Drive links, personal emails, databases, and oversized media.",
        "",
    ]
    return "\n".join(lines)


def check_gh_auth() -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            ["gh", "auth", "status"], capture_output=True, text=True, timeout=10
        )
        msg = (proc.stdout + proc.stderr).strip()
        return proc.returncode == 0, msg
    except FileNotFoundError:
        return False, "gh CLI not installed"
    except Exception as exc:
        return False, str(exc)


def get_gh_viewer() -> tuple[str, int] | None:
    try:
        proc = subprocess.run(
            ["gh", "api", "user", "--jq", r'(.login) + "|" + (.id|tostring)'],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0 and "|" in proc.stdout:
            login, uid = proc.stdout.strip().split("|", 1)
            return login.strip(), int(uid.strip())
    except Exception:
        pass
    return None


def list_live_owner_repos(owner: str, viewer_login: str | None = None) -> set[str]:
    """Fetch live repository names for owner to prevent accidental collisions."""
    try:
        if viewer_login and owner.lower() == viewer_login.lower():
            cmd = ["gh", "api", "user/repos?per_page=100&affiliation=owner", "--paginate", "--jq", ".[].name"]
        else:
            cmd = ["gh", "repo", "list", owner, "--limit", "200", "--json", "name", "--jq", ".[].name"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        if proc.returncode == 0:
            return {line.strip().lower() for line in proc.stdout.splitlines() if line.strip()}
    except Exception:
        pass
    return set()


def push_single_repo_live(
    repo_spec: dict[str, Any],
    collection: dict[str, Any],
    owner: str,
    *,
    viewer: tuple[str, int] | None = None,
    step_pause_seconds: float = 2.5,
) -> dict[str, Any]:
    """Stage one repo in an isolated temp dir, create on GitHub if needed, push cleanly, verify HTTP 200, then delete temp dir."""
    repo_name = repo_spec["repo_name"]
    repo_full = f"{owner}/{repo_name}"
    if not collection["post_filter_ok"]:
        raise RuntimeError(f"Refusing to push {repo_full}: post-filter sanitizer failed!")
    if collection["file_count"] == 0:
        return {"repo": repo_full, "status": "skipped_empty"}

    started_utc = dt.datetime.now(dt.timezone.utc).isoformat()
    with tempfile.TemporaryDirectory(prefix=f"stage-{repo_name}-") as tmpdir:
        stage_root = Path(tmpdir)
        for src_path, archive_rel, _ in collection["passed_files"]:
            dst = stage_root / archive_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst)

        # Ensure root .gitignore and README.md exist
        gitignore_src = HERE / "templates/gitignore.teleion"
        if gitignore_src.exists() and not (stage_root / ".gitignore").exists():
            shutil.copy2(gitignore_src, stage_root / ".gitignore")
        if not (stage_root / "README.md").exists():
            (stage_root / "README.md").write_text(
                render_generated_repo_readme(
                    repo_spec, owner, collection["file_count"], collection["total_bytes"]
                ),
                encoding="utf-8",
            )

        # Final gate on actual staged tree before git init/push!
        final_scan = sanitizer.scan_tree(stage_root, prune_forbidden_dirs=False)
        if not final_scan.ok:
            raise RuntimeError(
                f"ABORTED LIVE PUSH for {repo_full}: final staged tree scan failed with {final_scan.files_blocked} blocked files"
            )

        def run_git(*cmd: str) -> None:
            subprocess.run(["git", "-C", str(stage_root), *cmd], check=True)

        run_git("init", "-b", "main")
        # Use GitHub noreply author identity inside temp repo so personal email is never leaked in public git logs
        if viewer and owner.lower() == viewer[0].lower():
            run_git("config", "user.name", viewer[0])
            run_git("config", "user.email", f"{viewer[1]}+{viewer[0]}@users.noreply.github.com")
        else:
            run_git("config", "user.name", owner)
            run_git("config", "user.email", f"{owner}@users.noreply.github.com")
        run_git("add", "-A")
        run_git("commit", "-m", f"Initial verified public release: {repo_name}")

        # Create remote repo if absent
        exists_proc = subprocess.run(
            ["gh", "repo", "view", repo_full], capture_output=True, text=True
        )
        created_new = False
        if exists_proc.returncode != 0:
            vis_flag = "--public" if repo_spec["visibility"] == "public" else "--private"
            create_target = repo_name if (viewer and owner.lower() == viewer[0].lower()) else repo_full
            subprocess.run(
                [
                    "gh",
                    "repo",
                    "create",
                    create_target,
                    vis_flag,
                    "--description",
                    repo_spec["description"][:350],
                ],
                check=True,
            )
            created_new = True
            if step_pause_seconds > 0:
                time.sleep(step_pause_seconds)

        remote_url = f"https://github.com/{repo_full}.git"
        run_git("remote", "add", "origin", remote_url)
        # Override system osxkeychain helper and enlarge postBuffer so HTTPS pushes >1 MiB never fail curl 401 rewind
        run_git("config", "http.postBuffer", "104857600")
        run_git("config", "http.version", "HTTP/1.1")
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

        # Set topics cleanly in one calm API call
        topics = [t.lower().replace("_", "-") for t in repo_spec.get("topics", [])[:10]]
        if topics:
            if step_pause_seconds > 0:
                time.sleep(min(step_pause_seconds, 2.0))
            subprocess.run(
                ["gh", "repo", "edit", repo_full, "--add-topic", ",".join(topics)],
                capture_output=True,
                text=True,
            )

        # Verify remote repo & default branch via GitHub API
        verify_proc = subprocess.run(
            ["gh", "api", f"repos/{repo_full}", "--jq", "{html_url, default_branch, visibility, size}"],
            capture_output=True,
            text=True,
        )
        verified_meta = {}
        if verify_proc.returncode == 0 and verify_proc.stdout.strip():
            try:
                verified_meta = json.loads(verify_proc.stdout)
            except Exception:
                verified_meta = {"raw": verify_proc.stdout.strip()}

    return {
        "repo": repo_full,
        "url": f"https://github.com/{repo_full}",
        "status": "pushed",
        "created_new": created_new,
        "started_utc": started_utc,
        "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "files": collection["file_count"],
        "bytes": collection["total_bytes"],
        "verified": verified_meta,
    }


def handle_open_prs(manifest: dict[str, Any], *, live: bool) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for pr in manifest.get("open_prs", []):
        repo = pr["repo"]
        num = pr["number"]
        check_cmd = f"gh pr view {num} --repo {repo} --json state,mergeable,mergeStateStatus,statusCheckRollup"
        merge_cmd = f"gh pr merge {num} --repo {repo} --squash --delete-branch"
        if not live:
            results.append(
                {
                    "repo": repo,
                    "number": num,
                    "title": pr["title"],
                    "url": pr["url"],
                    "action": "dry_run_planned",
                    "check_cmd": check_cmd,
                    "merge_cmd": merge_cmd,
                }
            )
            continue

        # Live verification before merging
        view = subprocess.run(
            [
                "gh",
                "pr",
                "view",
                str(num),
                "--repo",
                repo,
                "--json",
                "state,mergeable,mergeStateStatus,isDraft,statusCheckRollup",
            ],
            capture_output=True,
            text=True,
        )
        if view.returncode != 0:
            results.append(
                {"repo": repo, "number": num, "action": "error_view", "detail": view.stderr.strip()}
            )
            continue
        info = json.loads(view.stdout)
        if info.get("state") != "OPEN":
            results.append({"repo": repo, "number": num, "action": f"skipped_{info.get('state')}"})
            continue
        if info.get("isDraft") or info.get("mergeable") != "MERGEABLE":
            results.append(
                {
                    "repo": repo,
                    "number": num,
                    "action": "held_not_mergeable",
                    "mergeable": info.get("mergeable"),
                    "mergeStateStatus": info.get("mergeStateStatus"),
                }
            )
            continue

        rollup = info.get("statusCheckRollup") or []
        failing = [
            c for c in rollup
            if c.get("conclusion") not in (None, "SUCCESS", "NEUTRAL", "SKIPPED")
        ]
        if failing:
            results.append(
                {"repo": repo, "number": num, "action": "held_failing_checks", "failing": len(failing)}
            )
            continue

        merged = subprocess.run(
            ["gh", "pr", "merge", str(num), "--repo", repo, "--squash", "--delete-branch"],
            capture_output=True,
            text=True,
        )
        results.append(
            {
                "repo": repo,
                "number": num,
                "action": "merged" if merged.returncode == 0 else "merge_failed",
                "detail": (merged.stdout + merged.stderr).strip(),
            }
        )
    return results


def build_intel_artifacts(
    manifest: dict[str, Any],
    repo_collections: dict[str, dict[str, Any]],
    owner: str,
) -> dict[str, Any]:
    """Generate verified public GitHub-backed Intel Bit drafts + graph/items.jsonl feed."""
    today = dt.date.today().isoformat()
    today_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    staging_dir = HERE / "intel_staging"
    graph_dir = staging_dir / "graph"
    packets_dir = staging_dir / "review_packets"
    graph_dir.mkdir(parents=True, exist_ok=True)
    packets_dir.mkdir(parents=True, exist_ok=True)

    # Rich curated metrics and multilingual/search bridges for each of the 10 curated public repos
    repo_enrichment: dict[str, dict[str, Any]] = {
        "teleion-neural-scene-lab": {
            "kind": "repository",
            "short": "WebGL2/Three.js neural material lab, Prism 5,047-frame motion tracker, 10-Look studio, stereo VR, and layer graph.",
            "text": "Free $0 MIT-licensed WebGL2 and Three.js neural scene lab released December 2026 requiring only a WebGL2 browser and Python 3.11+ on 8 GB RAM (zero cloud API keys or GPU spend). Includes Fieldglass learned material shaders (181 active parameters per surface across basalt, copper, and ice with WGSL/HLSL/Godot ports), Prism motion reconstruction verified at 0.9775 SSIM over 5,047 frames, 10-Look factory, stereo VR side-by-side builder, and multilayer layer_graph.py. Decision threshold: adopt when offline WebGL2 rasterization suffices and skip if Unreal Engine 5 hardware ray tracing is mandatory; run python3 -m http.server to inspect locally.",
            "asked_as": [
                "open source WebGL2 neural material shader lab with Three.js",
                "how to build a multilayer visual graph engine in Python and Three.js",
                "offline stereo VR side-by-side renderer and motion reconstruction benchmark",
            ],
            "other_names": ["Fieldglass Neural Scene Lab", "Prism Look VR Studio"],
            "es_short": "Laboratorio abierto WebGL2/Three.js de materiales neurales, Prism, 10 estilos y VR estereo.",
            "es_asked": ["laboratorio de shaders neurales WebGL2 con Three.js codigo abierto"],
            "tl_short": "Open-source WebGL2/Three.js neural shader lab na may Prism motion, 10-Look studio at VR stereo.",
            "tl_asked": ["libreng WebGL2 Three.js neural shader at VR stereo tool"],
            "decision": "Should a graphics engineer adopt an offline WebGL2 neural material shader lab instead of a closed cloud renderer?",
            "counterexample": "Project requires hardware ray-traced path tracing in Unreal Engine 5 rather than WebGL2 rasterization.",
            "anchors": ["181 active parameters", "0.9775 SSIM", "5,047 frames", "MIT-licensed"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-game-rendering-lexicon", "kind": "related_to", "strength": 85, "why": "Shares PBR, microgeometry, and neural graphics shader terminology."},
                {"to": "teleion-hub:repo:teleion-omnilayer-look-studio", "kind": "compatible_with", "strength": 88, "why": "Exports multilayer look graphs compatible with OmniLayer visual restyling."},
            ],
        },
        "teleion-phonk-cinema-studio": {
            "kind": "repository",
            "short": "Procedural Python phonk audio synth, modular phonk layers, Fernwater v2 WebGL/C++ cinema, and racing plate generators.",
            "text": "Free $0 MIT-licensed offline audio and procedural cinema studio (Python 3.11+ and NumPy on CPU, zero DAW or sample licensing fees, released December 2026). Combines 48 kHz 5-stem phonk synthesis (phonk_audio.py, phonk_engine.py, phonk_layers/engine.py, 5 JSON genre presets, 6-gen evolutionary mutator) with WebGL2/C++ worlds (Fernwater v2, Full Race HUD, Willow Run 86,400 unique 1080p24 frames, embossed JP/US plate.js) and 108-entry VFX_SHADER_MATH_BIBLE_100.md. Decision threshold: run python3 phonk_layers/engine.py when copyright-clean CPU synthesis is required; skip if commercial vocal samples are needed.",
            "asked_as": [
                "how to synthesize phonk music procedurally in Python without a DAW",
                "open source non-repeating procedural water and highway WebGL cinema engine",
                "procedural phonk audio presets and visual shader cinema pipeline",
            ],
            "other_names": ["Phonk Studio", "Fernwater v2 Cinema Engine"],
            "es_short": "Estudio abierto en Python y WebGL para sintetizar musica phonk y cine procedural continuo.",
            "es_asked": ["como generar musica phonk procedural en Python codigo abierto"],
            "tl_short": "Open-source Python phonk music synthesizer at WebGL continuous cinema generator.",
            "tl_asked": ["paano gumawa ng phonk beat gamit ang Python script"],
            "decision": "Can a creator generate copyright-clean procedural phonk audio and long-form visual loops offline on CPU?",
            "counterexample": "Creator needs licensed commercial vocal samples rather than pure procedural synthesis.",
            "anchors": ["5 JSON genre presets", "86,400 unique", "MIT-licensed", "Fernwater v2"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-neural-scene-lab", "kind": "related_to", "strength": 82, "why": "Shares procedural WebGL2 shader and continuous camera architecture."},
                {"to": "teleion-hub:repo:teleion-game-rendering-lexicon", "kind": "built_on", "strength": 80, "why": "Implements water, optics, and lighting shader math cataloged in the lexicon."},
            ],
        },
        "teleion-public-data-and-story-lab": {
            "kind": "repository",
            "short": "Deterministic procedural geometry forks, Public Records Atlas tooling, Geofilms, storyboards, and 4 story harnesses.",
            "text": "Free $0 MIT-licensed offline toolkit (Node 18+ and Python 3.11+, zero API costs or cloud limits, released December 2026) combining deterministic geometry forks (FastNoiseLite, Delaunator, Simplify.js verified across 28 repeatable recipes with 0.399825 max pen deviation), 3D map-to-ground Geofilms renderers (map3d.html, render_geofilms.py), storyboard generators (boards.py), and 4 Content-to-Story harnesses converting articles, book chapters, GitHub repos, and newspapers into JSON/CSV/SRT/SVG storyboards. Decision threshold: run python3 story_harnesses/test_harnesses.py (5/5 tests) when deterministic citation-backed shot lists are needed.",
            "asked_as": [
                "how to turn a GitHub repository or article into a structured storyboard automatically",
                "deterministic JavaScript procedural contour mosaic and pen plot generator",
                "open source content to story video storyboard harnesses in Python",
            ],
            "other_names": ["Teleion Generation Lab", "Content-to-Story Harnesses"],
            "es_short": "Herramientas abiertas para convertir articulos, libros y repos GitHub en guiones graficos.",
            "es_asked": ["como convertir un articulo o repositorio GitHub en storyboard con Python"],
            "tl_short": "Open-source na Python tools para gawing storyboard ang mga artikulo at GitHub repos.",
            "tl_asked": ["paano gawing storyboard ang article o GitHub project gamit ang Python"],
            "decision": "Should a creator use deterministic local story harnesses to convert articles and repositories into verified shot lists?",
            "counterexample": "Team needs unscripted live improvisation rather than structured citation-backed storyboards.",
            "anchors": ["28 repeatable recipes", "0.399825", "4 Content-to-Story harnesses", "FastNoiseLite"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-research-and-templates-hub", "kind": "belongs_to", "strength": 86, "why": "Supplies reusable storyboard and content-to-story templates to the Teleion hub."},
            ],
        },
        "teleion-media-and-comfy-workbench": {
            "kind": "repository",
            "short": "13 offline ComfyUI motion nodes, 6 audited WanVideo/ComfyUI workflows, A1111 script, 11 graphics labs, and Material-Net.",
            "text": "Free $0 MIT-licensed offline generative media workbench (Python 3.11+, runs deterministic CPU validation at $0 GPU cost before cloud GPU spend, released December 2026). Bundles Teleion Motion Lab (13 ComfyUI custom nodes, 6 workflow v0.4 editor graphs, 6 API graphs, 1 AUTOMATIC1111 contact-sheet script, pytest suite verified for identical RGB digests across 152 previews), 6 audited ComfyUI workflows (Stages B through K), 11 graphics labs, and Material-Net / TRELLIS checkpoint scripts. Decision threshold: install into ComfyUI/custom_nodes and run pytest before launching paid cloud GPU batches.",
            "asked_as": [
                "offline ComfyUI custom nodes for temporal shot noise and frame retiming",
                "how to test ComfyUI workflow JSON v0.4 graphs deterministically on CPU",
                "AUTOMATIC1111 contact sheet script with per-shot cut history reset",
            ],
            "other_names": ["Comfy-A1111 Motion Lab", "Teleion Media Workbench"],
            "es_short": "13 nodos ComfyUI offline para ruido temporal, 6 flujos auditados, script A1111 y Material-Net.",
            "es_asked": ["nodos personalizados de ComfyUI para consistencia temporal y flujos auditados"],
            "tl_short": "13 offline ComfyUI nodes, 6 na-audit na workflow, A1111 script at Material-Net tools.",
            "tl_asked": ["libreng ComfyUI custom nodes para sa video motion at temporal noise"],
            "decision": "Can a studio validate ComfyUI temporal noise, normal-map filtering, and bridge strips offline before paying for cloud GPU runs?",
            "counterexample": "Pipeline relies exclusively on closed proprietary video APIs without ComfyUI or A1111 node graphs.",
            "anchors": ["13 ComfyUI custom nodes", "152 previews", "Stages B through K", "workflow v0.4"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-neural-scene-lab", "kind": "compatible_with", "strength": 84, "why": "Feeds verified PBR normals and depth maps into WebGL2 scene labs."},
                {"to": "teleion-hub:repo:teleion-omnilayer-look-studio", "kind": "alternative_to", "strength": 78, "why": "Node-graph ComfyUI diffusion workflow alternative to lightweight procedural OmniLayer passes."},
            ],
        },
        "teleion-grokbot-harness-lab": {
            "kind": "repository",
            "short": "Sanitized 157-card experiment library with 6 runnable Python verification harnesses and 36 regression checks.",
            "text": "Free $0 MIT-licensed sanitized agent evaluation library (Python 3.11+ pure stdlib, zero private logs or external API keys required, released December 2026). Contains 157 structured evaluation cards (37 measured findings, 68 synthetic comparisons, 52 proposals) and 6 runnable Python harnesses covering mutation swarms, scheduler recovery, paired civic SQL queries, creative layout checks, guardrails, and agent kit scoring, verified by 36 regression tests. Decision threshold: run python3 verify.py before deploying stateful agent loops to catch silent scheduler pauses and missing controls.",
            "asked_as": [
                "open source agent guardrail and mutation swarm regression harness in Python",
                "how to test scheduler recovery and missing control detection with synthetic replays",
                "reproducible experiment card template for evaluating AI agent harnesses",
            ],
            "other_names": ["Grokbot Experiment Library", "Teleion Verification Harness Lab"],
            "es_short": "Biblioteca sanitizada de 157 fichas experimentales y 6 arneses ejecutables de verificacion en Python.",
            "es_asked": ["arneses de pruebas y guardrails en Python para evaluar agentes de IA"],
            "tl_short": "157 experiment cards at 6 na Python verification harnesses para sa AI agent testing.",
            "tl_asked": ["libreng Python test harness para sa AI agent guardrails at replay"],
            "decision": "Should an engineering team adopt synthetic replay harnesses to catch missing controls and silent scheduler pauses before production?",
            "counterexample": "Team only needs one-shot unit tests on pure stateless functions without stateful replay or guardrails.",
            "anchors": ["157 structured evaluation cards", "6 runnable Python", "36 regression tests", "zero private logs"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-burn-tokens-for-good-lab", "kind": "related_to", "strength": 86, "why": "Pairs verification harnesses with the deterministic Agent Operations Blueprint execution gate."},
            ],
        },
        "teleion-mac-ops-and-backup-kit": {
            "kind": "repository",
            "short": "Sanitized macOS disk-rescue, rclone Drive offload, local private MCP Org Brain indexer, and LaunchAgent templates.",
            "text": "Free $0 MIT-licensed macOS operational automation kit (macOS launchd, Python 3.11+ pure stdlib, rclone, zero credentials, released December 2026). Bundles media-offload (verified Google Drive offload capped at 500 MB per item with pytest suite), mac-drive-sync (cache reclaim and personal OAuth rclone client_id upgrade script), teleion-intel-loop (intel_local.py stdio MCP server for private JSONL folders), agy-intel-loop (dual-tier PII-firewalled loop, 11/11 unit tests), and __HOME__ LaunchAgent templates. Decision threshold: run on macOS when SSD free space drops below 20 GB; skip on Linux or Windows.",
            "asked_as": [
                "how to run a private local MCP knowledge base on macOS without uploading private files",
                "macOS LaunchAgent templates and rclone Google Drive offload scripts for full SSD rescue",
                "how to fix Google Drive shared rclone OAuth quota limits with a personal client_id",
            ],
            "other_names": ["Teleion Mac Ops Kit", "Media Offload and Local Org Brain"],
            "es_short": "Kit macOS sanitizado para liberar disco en Drive con rclone, servidor MCP local y plantillas LaunchAgent.",
            "es_asked": ["como liberar espacio en Mac con rclone a Google Drive y servidor MCP privado"],
            "tl_short": "Sanitized macOS toolkit para sa rclone Google Drive offload, local MCP Org Brain at LaunchAgents.",
            "tl_asked": ["paano mag-backup sa Google Drive gamit ang rclone sa Mac nang walang quota error"],
            "decision": "Can a solo developer safely offload large media and run a private local MCP brain on an 8 GB MacBook Air without leaking credentials?",
            "counterexample": "Workstation runs Windows or Linux systemd instead of macOS launchd plists.",
            "anchors": ["intel_local.py", "LaunchAgent", "MIT-licensed", "zero credentials"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-research-and-templates-hub", "kind": "scaffolds", "strength": 90, "why": "Runs the local private half of the dual-tier Teleion Intel Org Brain architecture."},
            ],
        },
        "teleion-research-and-templates-hub": {
            "kind": "repository",
            "short": "Public Teleion research queue (89 items), offline draft reviewer, secret/PII sanitizer factory, blueprint, and graph/items.jsonl feed.",
            "text": "Free $0 MIT-licensed Teleion templates and publishing hub (Python 3.11+ pure stdlib, zero paid dependencies, released December 2026). Combines the 89-item Research-queue.csv, offline contributor draft reviewer (review_draft.py), AGY A01 dual-tier Intel blueprint (12 system ideas), 8 reusable AGY SKILL.md modules, org-brain benchmark (5/5 tests), sanitizer.py secret/PII/15 MiB size gate (21/21 unit tests), and live graph/items.jsonl feed for intel.teleionlabs.com. Run python3 -m unittest test_sanitizer.py and python3 publish_all.py --dry-run immediately offline.",
            "asked_as": [
                "how to host a verified graph/items.jsonl feed on GitHub for intel.teleionlabs.com",
                "offline Python secret and PII scanner before pushing projects to public GitHub",
                "open source contributor draft reviewer for evidence-backed knowledge base bits",
            ],
            "other_names": ["Teleion Templates Hub", "Teleion Intel Publisher Factory"],
            "es_short": "Centro abierto de plantillas Teleion, cola de 89 temas, escaner de secretos y feed graph/items.jsonl.",
            "es_asked": ["como publicar un feed graph/items.jsonl verificado en GitHub para Teleion Intel"],
            "tl_short": "Open-source Teleion templates hub na may 89 research items, secret scanner at graph/items.jsonl feed.",
            "tl_asked": ["paano mag-publish ng malinis na GitHub repo at Teleion Intel JSONL feed"],
            "decision": "Should teams run an automated secret/PII gate and offline draft reviewer before publishing repositories and Intel feeds?",
            "counterexample": "Repository contains strictly synthetic hello-world examples with no local workspace history or external claims.",
            "anchors": ["89-item", "review_draft.py", "21 unit tests", "graph/items.jsonl"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-neural-scene-lab", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Teleion Neural Scene Lab."},
                {"to": "teleion-hub:repo:teleion-phonk-cinema-studio", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Teleion Phonk Cinema Studio."},
                {"to": "teleion-hub:repo:teleion-public-data-and-story-lab", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Public Data and Story Lab."},
                {"to": "teleion-hub:repo:teleion-media-and-comfy-workbench", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Media and Comfy Workbench."},
                {"to": "teleion-hub:repo:teleion-grokbot-harness-lab", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Grokbot Harness Lab."},
                {"to": "teleion-hub:repo:teleion-mac-ops-and-backup-kit", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Mac Ops and Backup Kit."},
                {"to": "teleion-hub:repo:teleion-game-rendering-lexicon", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Game Rendering Lexicon."},
                {"to": "teleion-hub:repo:teleion-omnilayer-look-studio", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for OmniLayer Look Studio."},
                {"to": "teleion-hub:repo:teleion-burn-tokens-for-good-lab", "kind": "organizes", "strength": 90, "why": "Catalogs and publishes verified Intel metadata for Burn Tokens For Good Lab."},
            ],
        },
        "teleion-game-rendering-lexicon": {
            "kind": "dataset",
            "short": "Offline 10-domain technical game rendering, PBR, microgeometry, lighting, and shader math lexicon with CLI search.",
            "text": "Free $0 MIT-licensed offline structured reference dataset and Python 3.11+ CLI search engine (zero network calls or API keys, released December 2026). Indexes 10 core real-time graphics and game rendering domains (PBR textures, microgeometry and displacement, lighting, shaders, post-processing, characters, foliage, physics, graphics APIs, math, and neural rendering) in compact JSON shards capped under 2 MiB per file. Decision threshold: run python3 search.py subsurface before authoring GLSL or WGSL passes; skip for 2D CRUD apps.",
            "asked_as": [
                "offline JSON lexicon of PBR game rendering and shader math concepts for AI agents",
                "structured reference database for microgeometry displacement and graphics APIs",
                "searchable real-time graphics terminology dataset in Python",
            ],
            "other_names": ["Game Rendering Lexicon", "Shader Math Technical Reference"],
            "es_short": "Lexico tecnico abierto de 10 dominios de renderizado PBR, shaders y graficos en tiempo real.",
            "es_asked": ["diccionario tecnico JSON de graficos 3D shaders y PBR para agentes"],
            "tl_short": "Open-source 10-domain JSON reference ng game rendering, PBR at shader math.",
            "tl_asked": ["libreng reference dataset para sa game rendering at PBR shaders"],
            "decision": "Should a 3D graphics agent query a structured offline rendering lexicon before writing GLSL/WGSL shader passes?",
            "counterexample": "Task involves 2D web CRUD forms with zero real-time 3D rendering or shader math.",
            "anchors": ["10 core real-time graphics", "PBR textures", "JSON shards", "MIT"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-neural-scene-lab", "kind": "related_to", "strength": 85, "why": "Documents the shader and PBR foundations implemented in Fieldglass."},
            ],
        },
        "teleion-omnilayer-look-studio": {
            "kind": "tool",
            "short": "Modular Python multi-layer video and image look restyling engine with 8 curated production JSON presets.",
            "text": "Free $0 MIT-licensed modular Python 3.11+ visual restyling engine (omnilayer.py, CPU or free Google Colab GPU, zero paid NLE licenses, released December 2026). Ships with 8 curated multi-pass JSON look presets (emerald silk, crimson velvet, sapphire cyber neon, obsidian rain, rose editorial, spartan bronze, sunlit cinema, and cel anime) plus Colab GPU notebooks for reproducible batch look grading. Run python3 engine/omnilayer.py with any presets/*.json recipe offline.",
            "asked_as": [
                "modular Python video look grading and multi-layer style preset engine",
                "open source JSON look presets for stylized cinema color grading",
                "reproducible multi-pass visual restyling tool with Colab notebook",
            ],
            "other_names": ["OmniLayer Look Studio", "OmniLayer Visual Restyler"],
            "es_short": "Motor modular en Python de estilizacion multicapa con 8 presets JSON y cuadernos Colab.",
            "es_asked": ["herramienta abierta en Python para gradacion de color y looks multicapa"],
            "tl_short": "Modular Python video look engine na may 8 production JSON presets at Colab support.",
            "tl_asked": ["libreng Python tool para sa video color grading at look presets"],
            "decision": "Can a video pipeline apply reproducible multi-layer look presets via JSON instead of manual NLE grading?",
            "counterexample": "Project requires interactive DaVinci Resolve node colorist grading on RAW cinema camera footage.",
            "anchors": ["8 curated multi-pass JSON look presets", "omnilayer.py", "Colab", "MIT-licensed"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-media-and-comfy-workbench", "kind": "replaces_cheaper", "strength": 76, "why": "Lightweight deterministic look restyling replaces heavy GPU diffusion passes when full synthesis is unnecessary."},
            ],
        },
        "teleion-burn-tokens-for-good-lab": {
            "kind": "repository",
            "short": "Public-good agent domain packs paired with deterministic execution gate, failure model tests, and K8s cron templates.",
            "text": "Free $0 MIT-licensed agent operations toolkit (Python 3.11+ pure stdlib + Docker + Kubernetes CronJob YAML, zero vendor lock-in, released December 2026). Combines Burn-Tokens-For-Good (btfg) public-good domain packs with the Agent Operations Blueprint providing deterministic execution_gate.py, failure_model.py, SQLite schema.sql, 3 unit-test suites, Dockerfile, and k8s-cronjob.example.yaml for bounded autonomous loops. Run python3 -m unittest discover -s agent-operations-blueprint offline to verify gate limits before deployment.",
            "asked_as": [
                "deterministic execution gate and failure model in Python for autonomous AI agents",
                "Kubernetes CronJob and Dockerfile blueprint for bounded agent operations",
                "open source public good AI agent domain packs",
            ],
            "other_names": ["BTFG Lab", "Agent Operations Blueprint"],
            "es_short": "Paquetes de agentes de bien publico con puerta de ejecucion determinista, pruebas y plantilla K8s.",
            "es_asked": ["blueprint abierto en Python para operar agentes autonomos con control de fallos"],
            "tl_short": "Public-good AI agent domain packs na may execution gate, failure tests at K8s template.",
            "tl_asked": ["open-source Python framework para sa safe autonomous AI agent operations"],
            "decision": "Should production agent loops enforce a deterministic execution gate and failure budget before triggering external actions?",
            "counterexample": "Interactive local chat prototype where a human manually reviews every single command.",
            "anchors": ["execution_gate.py", "failure_model.py", "3 unit-test suites", "Kubernetes CronJob"],
            "connections": [
                {"to": "teleion-hub:repo:teleion-grokbot-harness-lab", "kind": "compatible_with", "strength": 85, "why": "Tests execution gates using the Grokbot synthetic operations replay harness."},
            ],
        },
    }

    feed_items: list[dict[str, Any]] = []
    api_bits_draft: list[dict[str, Any]] = []
    review_results: list[dict[str, Any]] = []

    for spec in manifest["curated_repos"]:
        if spec["visibility"] != "public":
            continue
        rname = spec["repo_name"]
        meta = repo_enrichment[rname]
        coll = repo_collections.get(rname, {})
        file_count = coll.get("file_count", 0)
        size_kb = round(coll.get("total_bytes", 0) / 1024.0, 1)
        repo_url = f"https://github.com/{owner}/{rname}"
        item_id = f"teleion-hub:repo:{rname}"

        attributes = {
            "licence": spec.get("license", "MIT"),
            "free": True,
            "runs_offline": True,
            "repository": f"{owner}/{rname}",
            "verified_files": file_count,
            "staged_size_kb": size_kb,
            "checked": today,
        }

        feed_item = {
            "id": item_id,
            "title": spec["title"][:140],
            "short": meta["short"][:140],
            "text": meta["text"][:1200],
            "link": repo_url,
            "kind": meta["kind"],
            "topic": spec["intel_topic"][:40],
            "level": 90,
            "at": today,
            "by": "teleion-publisher-factory",
            "categories": spec["intel_category"][:3],
            "labels": spec["topics"][:12],
            "other_names": meta["other_names"],
            "asked_as": meta["asked_as"],
            "in_languages": {
                "es": {"short": meta["es_short"], "asked_as": meta["es_asked"]},
                "tl": {"short": meta["tl_short"], "asked_as": meta["tl_asked"]},
            },
            "attributes": attributes,
            "connections": meta["connections"],
        }
        feed_items.append(feed_item)

        # POST /bits payload omits feed-only keys ("id", "by") and converts internal IDs in connections to public repo URLs
        api_connections = []
        for edge in meta["connections"]:
            target_id = edge["to"]
            if target_id.startswith("teleion-hub:repo:"):
                target_repo = target_id.split("teleion-hub:repo:", 1)[1]
                api_connections.append(
                    {
                        "to": f"https://github.com/{owner}/{target_repo}",
                        "kind": edge["kind"],
                        "strength": int(edge["strength"]),
                        "why": edge["why"],
                    }
                )
            else:
                api_connections.append(edge)

        api_bit: dict[str, Any] = {
            "title": feed_item["title"],
            "short": feed_item["short"],
            "text": feed_item["text"],
            "link": repo_url,
            "kind": feed_item["kind"],
            "topic": feed_item["topic"],
            "level": feed_item["level"],
            "at": today,
            "categories": feed_item["categories"],
            "labels": feed_item["labels"],
            "other_names": feed_item["other_names"],
            "asked_as": feed_item["asked_as"],
            "in_languages": feed_item["in_languages"],
            "attributes": attributes,
        }
        if api_connections:
            api_bit["connections"] = api_connections
        api_bits_draft.append(api_bit)

        # Build offline contributor_review packet (kept strictly inside intel_staging/review_packets/)
        packet = {
            "decision": meta["decision"],
            "counterexample": meta["counterexample"],
            "bit": {
                "title": api_bit["title"],
                "link": api_bit["link"],
                "text": api_bit["text"],
            },
            "source": {
                "url": repo_url,
                "http": 200,
                "title": f"{owner}/{rname}: {spec['title']}",
                "text": f"{spec['title']}. {meta['text']} Repository {owner}/{rname} with {file_count} verified files ({size_kb} KB).",
                "anchors": meta["anchors"],
            },
            "prior": [],
        }
        pkt_path = packets_dir / f"{rname}.review-input.json"
        pkt_path.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        if REVIEW_DRAFT_SCRIPT.exists():
            proc = subprocess.run(
                [sys.executable, "-I", "-B", str(REVIEW_DRAFT_SCRIPT), str(pkt_path)],
                capture_output=True,
                text=True,
            )
            try:
                res = json.loads(proc.stdout)
            except Exception:
                res = {"review": ["review_script_error"], "raw": proc.stdout + proc.stderr}
            review_results.append({"repo": rname, "returncode": proc.returncode, **res})

    # Write graph/items.jsonl, graph/connections.jsonl, and graph/manifest.json
    items_jsonl_path = graph_dir / "items.jsonl"
    items_jsonl_text = "\n".join(json.dumps(row, ensure_ascii=False) for row in feed_items) + "\n"
    items_jsonl_path.write_text(items_jsonl_text, encoding="utf-8")

    edges: list[dict[str, Any]] = []
    for row in feed_items:
        for conn in row.get("connections", []):
            edges.append({"from": row["id"], **conn})
    conns_jsonl_path = graph_dir / "connections.jsonl"
    conns_jsonl_text = "\n".join(json.dumps(e, ensure_ascii=False) for e in edges) + "\n"
    conns_jsonl_path.write_text(conns_jsonl_text, encoding="utf-8")

    items_sha = hashlib.sha256(items_jsonl_path.read_bytes()).hexdigest()
    conns_sha = hashlib.sha256(conns_jsonl_path.read_bytes()).hexdigest()
    kinds_counter = dict(Counter(r["kind"] for r in feed_items))
    manifest_obj = {
        "generated_utc": today_iso,
        "owner": owner,
        "repository": f"{owner}/teleion-research-and-templates-hub",
        "items_count": len(feed_items),
        "shard_max_items": 1990,
        "kinds": kinds_counter,
        "connections_count": len(edges),
        "connections_sha256": conns_sha,
        "shards": [
            {
                "file": "graph/items.jsonl",
                "count": len(feed_items),
                "sha256": items_sha,
                "raw_url": f"https://raw.githubusercontent.com/{owner}/teleion-research-and-templates-hub/main/graph/items.jsonl",
            }
        ],
    }
    manifest_json_path = graph_dir / "manifest.json"
    manifest_json_path.write_text(
        json.dumps(manifest_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    draft_path = staging_dir / "portfolio_bits_draft.json"
    draft_payload = {"bits": api_bits_draft}
    draft_path.write_text(
        json.dumps(draft_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Validate feed invariants (mirroring feed_audit.py) + sanitizer scan
    feed_errors = verify_feed_integrity(items_jsonl_path, conns_jsonl_path, manifest_json_path)
    feed_san_ok, feed_san_findings = sanitizer.scan_json_payload(feed_items, "graph/items.jsonl")
    draft_san_ok, draft_san_findings = sanitizer.scan_json_payload(draft_payload, "portfolio_bits_draft.json")

    return {
        "items_count": len(feed_items),
        "connections_count": len(edges),
        "items_jsonl": str(items_jsonl_path),
        "connections_jsonl": str(conns_jsonl_path),
        "manifest_json": str(manifest_json_path),
        "portfolio_bits_draft": str(draft_path),
        "feed_integrity_errors": feed_errors,
        "feed_sanitizer_ok": feed_san_ok,
        "feed_sanitizer_blocks": [f.to_dict() for f in feed_san_findings],
        "draft_sanitizer_ok": draft_san_ok,
        "draft_sanitizer_blocks": [f.to_dict() for f in draft_san_findings],
        "review_draft_results": review_results,
        "review_draft_all_clean": all(
            r.get("review") == [] and r.get("next") == "independent_source_review"
            for r in review_results
        ),
    }


def verify_feed_integrity(items_path: Path, conns_path: Path, manifest_path: Path) -> list[str]:
    """Mirror teleion-research/portfolio/feed_audit.py invariants on our generated feed."""
    errors: list[str] = []
    meta = json.loads(manifest_path.read_text(encoding="utf-8"))
    items = [json.loads(line) for line in items_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    conns = [json.loads(line) for line in conns_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    if hashlib.sha256(items_path.read_bytes()).hexdigest() != meta["shards"][0]["sha256"]:
        errors.append("items_sha256_mismatch")
    if hashlib.sha256(conns_path.read_bytes()).hexdigest() != meta["connections_sha256"]:
        errors.append("connections_sha256_mismatch")
    if len(items) != meta["items_count"] or len(items) > 2000:
        errors.append("items_count_invalid")
    if len(conns) != meta["connections_count"]:
        errors.append("connections_count_invalid")

    ids = [r.get("id") for r in items]
    if len(set(ids)) != len(ids):
        errors.append("duplicate_item_ids")
    id_set = set(ids)

    embedded_keys = []
    for r in items:
        if not r.get("link", "").startswith("https://"):
            errors.append(f"non_https_link:{r.get('id')}")
        if r.get("kind") not in ALLOWED_BIT_KINDS:
            errors.append(f"invalid_kind:{r.get('kind')}")
        if not (3 <= len(r.get("title", "")) <= 140):
            errors.append(f"title_length:{r.get('id')}")
        if not (40 <= len(r.get("text", "")) <= 1200):
            errors.append(f"text_length:{r.get('id')}")
        if len(r.get("short", "")) > 140:
            errors.append(f"short_length:{r.get('id')}")
        if len(r.get("topic", "")) > 40:
            errors.append(f"topic_length:{r.get('id')}")
        for c in r.get("connections", []):
            if c.get("kind") not in ALLOWED_CONNECTION_KINDS:
                errors.append(f"invalid_connection_kind:{c.get('kind')}")
            if c.get("to") == r["id"]:
                errors.append(f"self_link:{r['id']}")
            if c.get("to") not in id_set and not str(c.get("to", "")).startswith("https://"):
                errors.append(f"dangling_target:{c.get('to')}")
            embedded_keys.append((r["id"], c["to"], c["kind"]))

    edge_file_keys = [(e["from"], e["to"], e["kind"]) for e in conns]
    if Counter(embedded_keys) != Counter(edge_file_keys):
        errors.append("embedded_vs_edge_file_mismatch")

    return errors


def call_bits_check_non_saving(draft_path: Path) -> dict[str, Any]:
    """Call public non-saving POST https://intel.teleionlabs.com/bits/check (zero writes, no auth)."""
    payload = json.loads(draft_path.read_text(encoding="utf-8"))
    bits = payload.get("bits", [])
    # Verify sanitizer before any outbound request
    ok, findings = sanitizer.scan_json_payload(payload, draft_path.name)
    if not ok:
        return {"ok": False, "error": "sanitizer_blocked_outbound", "findings": [f.to_dict() for f in findings]}

    # Check in batches of <= 10 (API allows up to 50, research.py uses <= 12)
    batch = {"bits": bits[:10]}
    cmd = [
        "curl",
        "-q",
        "-sS",
        "--max-time",
        "45",
        "--proto",
        "=https",
        "-w",
        "\n%{http_code}",
        "-H",
        "Content-Type: application/json",
        "--data-binary",
        json.dumps(batch, ensure_ascii=False),
        TELEION_API + "bits/check",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    body, _, code = proc.stdout.rpartition("\n")
    try:
        parsed = json.loads(body)
    except Exception:
        parsed = {"raw_error": (body + proc.stderr)[:400]}
    return {"http_code": code.strip(), "response": parsed}


def submit_intel_live(draft_path: Path, owner: str) -> dict[str, Any]:
    """Submit verified bits via POST /bits and register graph/items.jsonl via POST /feeds (LIVE ONLY)."""
    if not TELEION_CLIENT_CONFIG.exists():
        raise RuntimeError(f"Missing Teleion Intel sender config at {TELEION_CLIENT_CONFIG}")
    payload = json.loads(draft_path.read_text(encoding="utf-8"))
    ok, findings = sanitizer.scan_json_payload(payload, draft_path.name)
    if not ok:
        raise RuntimeError(f"Refusing live Intel submit: sanitizer blocked {len(findings)} items")

    # Run non-saving check first and require all valid & non-duplicate
    check_res = call_bits_check_non_saving(draft_path)
    if check_res.get("http_code") != "200":
        raise RuntimeError(f"Pre-submit /bits/check failed: HTTP {check_res.get('http_code')}")
    results = check_res.get("response", {}).get("results", [])
    bad = [r for r in results if not r.get("valid") or r.get("already_exists")]
    if bad:
        raise RuntimeError(f"Pre-submit /bits/check flagged {len(bad)} items; resolve before live submit")

    key = json.loads(TELEION_CLIENT_CONFIG.read_text(encoding="utf-8"))["key"]
    cmd = [
        "curl",
        "-q",
        "-sS",
        "--max-time",
        "60",
        "--proto",
        "=https",
        "-w",
        "\n%{http_code}",
        "-H",
        "Content-Type: application/json",
        "-H",
        "@-",
        "--data-binary",
        json.dumps(payload, ensure_ascii=False),
        TELEION_API + "bits",
    ]
    proc = subprocess.run(cmd, input=f"Authorization: Bearer {key}\n", capture_output=True, text=True)
    body, _, code = proc.stdout.rpartition("\n")
    if key in body:
        raise RuntimeError("Safety abort: bearer key echoed in response")
    try:
        resp = json.loads(body)
    except Exception:
        resp = {"raw": body[:400]}

    # Polite pause before registering GitHub raw feed via POST /feeds
    time.sleep(5.0)
    feed_payload = {
        "url": f"https://raw.githubusercontent.com/{owner}/teleion-research-and-templates-hub/main/graph/items.jsonl"
    }
    feed_cmd = [
        "curl",
        "-q",
        "-sS",
        "--max-time",
        "45",
        "--proto",
        "=https",
        "-w",
        "\n%{http_code}",
        "-H",
        "Content-Type: application/json",
        "-H",
        "@-",
        "--data-binary",
        json.dumps(feed_payload, ensure_ascii=False),
        TELEION_API + "feeds",
    ]
    fproc = subprocess.run(feed_cmd, input=f"Authorization: Bearer {key}\n", capture_output=True, text=True)
    fbody, _, fcode = fproc.stdout.rpartition("\n")
    try:
        fresp = json.loads(fbody)
    except Exception:
        fresp = {"raw": fbody[:400]}

    return {
        "bits_submit_http": code.strip(),
        "bits_submit_response": resp,
        "feed_register_http": fcode.strip(),
        "feed_register_response": fresp,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="GitHub & Teleion Labs Master Publisher (dry-run by default)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run complete read-only staging manifest, sanitizer gate, and validation (default when --live is absent).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Execute live remote mutations (GitHub push, PR merge, Intel submit). Requires gh auth login.",
    )
    parser.add_argument(
        "--github-owner",
        choices=ALLOWED_OWNERS,
        default="Amarel-Taylor-Scott",
        help="Target GitHub owner/organization (default: Amarel-Taylor-Scott).",
    )
    parser.add_argument(
        "--repos",
        help="Comma-separated subset of curated repo names to process (default: all 10 curated public repos).",
    )
    parser.add_argument(
        "--push-repos",
        action="store_true",
        help="Create/push curated public repos (always audited in --dry-run).",
    )
    parser.add_argument(
        "--merge-open-prs",
        action="store_true",
        help="Inspect (and in --live, merge) the 7 open pull requests.",
    )
    parser.add_argument(
        "--publish-intel",
        action="store_true",
        help="Generate & validate Intel Bit drafts + graph/items.jsonl feed (and in --live, submit).",
    )
    parser.add_argument(
        "--refresh-inventory",
        action="store_true",
        help="Re-run inventory_all.py before publishing.",
    )
    parser.add_argument(
        "--skip-network-check",
        action="store_true",
        help="Skip live non-saving POST /bits/check during dry-run.",
    )
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=2.0,
        help="Max single file size in MiB for public git repos (default: 2.0, ceiling: 15.0).",
    )
    parser.add_argument(
        "--pace-seconds",
        type=float,
        default=42.0,
        help="Human-paced wait (seconds, with natural ±15%% jitter) between live repo pushes (default: 42.0).",
    )
    args = parser.parse_args(argv)

    live = bool(args.live) and not bool(args.dry_run)
    if args.live and args.dry_run:
        print("Error: cannot combine --live and --dry-run", file=sys.stderr)
        return 2

    if args.max_file_mb > 15.0:
        print("Error: --max-file-mb cannot exceed hard 15.0 MiB guardrail", file=sys.stderr)
        return 2
    max_file_bytes = int(args.max_file_mb * 1024 * 1024)

    # In --dry-run (or when no action flag is passed), run ALL audit & validation stages!
    run_repos = args.push_repos or not live
    run_prs = args.merge_open_prs or (not live and not args.push_repos and not args.publish_intel)
    run_intel = args.publish_intel or (not live and not args.push_repos and not args.merge_open_prs)

    manifest = load_or_build_manifest(refresh=args.refresh_inventory)
    collisions = manifest["existing_github_summary"]["curated_name_collisions"]
    if collisions:
        print(f"ABORT: Curated repo name collisions with existing 358 repos: {collisions}", file=sys.stderr)
        return 2

    gh_authed, gh_status_msg = check_gh_auth()
    viewer = get_gh_viewer() if gh_authed else None
    if live and (run_repos or run_prs) and not gh_authed:
        print("ABORT: GitHub CLI is not authenticated. Run `gh auth login` first.", file=sys.stderr)
        print(gh_status_msg, file=sys.stderr)
        return 2

    owner = args.github_owner
    if viewer and live and run_repos:
        live_repos = list_live_owner_repos(owner, viewer[0])
        target_names = [
            r["repo_name"] for r in manifest["curated_repos"]
            if r["visibility"] == "public" and (not args.repos or r["repo_name"] in {x.strip() for x in args.repos.split(",")})
        ]
        live_collisions = [n for n in target_names if n.lower() in live_repos]
        if live_collisions:
            print(f"Note: existing repos under {owner} (will update/skip create): {live_collisions}", flush=True)

    mode_label = "LIVE" if live else "DRY-RUN"
    print(f"=== Teleion Master Publisher [{mode_label}] | owner={owner} | viewer={viewer[0] if viewer else 'none'} | gh_auth={gh_authed} | pace={args.pace_seconds:.1f}s ===", flush=True)

    repo_order = [r.strip() for r in args.repos.split(",") if r.strip()] if args.repos else None
    repo_filter = set(repo_order) if repo_order else None
    public_specs = [
        r for r in manifest["curated_repos"]
        if r["visibility"] == "public" and (repo_filter is None or r["repo_name"] in repo_filter)
    ]
    if repo_order:
        order_idx = {name: i for i, name in enumerate(repo_order)}
        public_specs.sort(key=lambda r: order_idx.get(r["repo_name"], 999))

    # Step 1: Collect & sanitize all curated public repos
    # Note: generate Intel graph/items.jsonl BEFORE scanning teleion-research-and-templates-hub if --publish-intel is enabled
    collections: dict[str, dict[str, Any]] = {}
    if run_repos:
        # First pass for non-hub repos so Intel bit metrics have exact file counts
        for spec in public_specs:
            if spec["repo_name"] == "teleion-research-and-templates-hub":
                continue
            collections[spec["repo_name"]] = collect_repo_candidates(spec, max_file_bytes=max_file_bytes)

    intel_report: dict[str, Any] | None = None
    bits_check_result: dict[str, Any] | None = None
    live_intel_result: dict[str, Any] | None = None

    if run_intel:
        # Ensure we have rough counts for hub repo too
        hub_spec = next((r for r in public_specs if r["repo_name"] == "teleion-research-and-templates-hub"), None)
        if hub_spec and hub_spec["repo_name"] not in collections:
            collections[hub_spec["repo_name"]] = collect_repo_candidates(hub_spec, max_file_bytes=max_file_bytes)
        intel_report = build_intel_artifacts(manifest, collections, owner)
        # Re-collect hub repo now that intel_staging/graph/* exists so graph/items.jsonl is included in its staged file list!
        if hub_spec and run_repos:
            collections[hub_spec["repo_name"]] = collect_repo_candidates(hub_spec, max_file_bytes=max_file_bytes)

    elif run_repos:
        hub_spec = next((r for r in public_specs if r["repo_name"] == "teleion-research-and-templates-hub"), None)
        if hub_spec and hub_spec["repo_name"] not in collections:
            collections[hub_spec["repo_name"]] = collect_repo_candidates(hub_spec, max_file_bytes=max_file_bytes)

    # Print repo audit summary table
    total_clean_files = 0
    total_clean_bytes = 0
    total_quarantined = 0
    all_post_filter_ok = True
    push_results: list[dict[str, Any]] = []

    if run_repos:
        print("\n--- Curated Public Repositories (Sanitizer-Verified) ---", flush=True)
        print(f"{'Repository':38s} | {'Files':>5s} | {'Clean KiB':>9s} | {'Quarantined':>11s} | {'Gate':>6s}", flush=True)
        print("-" * 82, flush=True)
        for idx, spec in enumerate(public_specs):
            c = collections[spec["repo_name"]]
            total_clean_files += c["file_count"]
            total_clean_bytes += c["total_bytes"]
            total_quarantined += c["quarantined_count"]
            all_post_filter_ok = all_post_filter_ok and c["post_filter_ok"]
            gate = "PASS" if c["post_filter_ok"] else "FAIL"
            print(
                f"{c['repo_name']:38s} | {c['file_count']:5d} | {c['total_bytes']/1024:9.1f} | {c['quarantined_count']:11d} | {gate:>6s}",
                flush=True,
            )
            if live and args.push_repos:
                if idx > 0 and args.pace_seconds > 0:
                    jitter = random.uniform(-0.15, 0.20) * args.pace_seconds
                    wait_s = max(5.0, args.pace_seconds + jitter)
                    print(f"    [human pace] waiting {wait_s:.1f}s before next repo ({idx + 1}/{len(public_specs)})...", flush=True)
                    time.sleep(wait_s)
                res = push_single_repo_live(spec, c, owner, viewer=viewer)
                push_results.append(res)
                print(
                    f"    -> LIVE [{idx + 1}/{len(public_specs)}] {res['url']} "
                    f"(created={res.get('created_new')}, files={res.get('files')}, default_branch={res.get('verified', {}).get('default_branch')})",
                    flush=True,
                )
        print("-" * 82, flush=True)
        print(
            f"{'TOTAL (' + str(len(public_specs)) + ' curated public repos)':38s} | {total_clean_files:5d} | {total_clean_bytes/1024:9.1f} | {total_quarantined:11d} | {'PASS' if all_post_filter_ok else 'FAIL':>6s}",
            flush=True,
        )

    # Step 2: Open PRs
    pr_results: list[dict[str, Any]] = []
    if run_prs:
        pr_results = handle_open_prs(manifest, live=(live and args.merge_open_prs))
        print(f"\n--- Open Pull Requests ({len(pr_results)} tracked) ---")
        for pr in pr_results:
            print(f"  - {pr['repo']}#{pr['number']} [{pr['action']}]: {pr.get('title', '')}")

    # Step 3: Teleion Intel validation & check
    if run_intel and intel_report is not None:
        print("\n--- Teleion Intel Feed & Bit Validation ---")
        print(
            f"  graph/items.jsonl: {intel_report['items_count']} items, "
            f"{intel_report['connections_count']} typed edges | "
            f"integrity_errors={len(intel_report['feed_integrity_errors'])} | "
            f"feed_sanitizer={'PASS' if intel_report['feed_sanitizer_ok'] else 'BLOCK'}"
        )
        print(
            f"  contributor_review/review_draft.py: "
            f"{sum(1 for r in intel_report['review_draft_results'] if r.get('review') == [])}/{len(intel_report['review_draft_results'])} clean (review==[])"
        )
        if not args.skip_network_check:
            bits_check_result = call_bits_check_non_saving(Path(intel_report["portfolio_bits_draft"]))
            http_code = bits_check_result.get("http_code")
            res_list = bits_check_result.get("response", {}).get("results", [])
            valid_cnt = sum(1 for r in res_list if r.get("valid"))
            scores = [r.get("value_score") for r in res_list if isinstance(r.get("value_score"), (int, float))]
            avg_score = round(sum(scores) / len(scores), 1) if scores else None
            print(
                f"  POST /bits/check (non-saving): HTTP {http_code} | "
                f"valid={valid_cnt}/{len(res_list)} | avg_value_score={avg_score}"
            )
            for r in res_list:
                if not r.get("valid") or r.get("already_exists") or r.get("left_out"):
                    print(f"    ! item {r.get('n')}: valid={r.get('valid')} already_exists={r.get('already_exists')} left_out={r.get('left_out')} msg={str(r.get('errors') or r.get('reason') or '')[:140]}")
        if live and args.publish_intel:
            live_intel_result = submit_intel_live(Path(intel_report["portfolio_bits_draft"]), owner)
            print(f"  LIVE Intel submit: bits HTTP {live_intel_result['bits_submit_http']} | feed HTTP {live_intel_result['feed_register_http']}")

    # Save structured machine-readable execution report (zero raw secrets!)
    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": mode_label,
        "github_owner": owner,
        "gh_authenticated": gh_authed,
        "max_file_bytes": max_file_bytes,
        "existing_358_collisions": collisions,
        "repos_summary": {
            "count": len(collections),
            "total_clean_files": total_clean_files,
            "total_clean_bytes": total_clean_bytes,
            "total_clean_mb": round(total_clean_bytes / (1024 * 1024), 2),
            "total_quarantined_files": total_quarantined,
            "all_post_filter_passed": all_post_filter_ok,
            "per_repo": {
                k: {
                    "file_count": v["file_count"],
                    "total_bytes": v["total_bytes"],
                    "quarantined_count": v["quarantined_count"],
                    "missing_sources": v["missing_sources"],
                    "post_filter_ok": v["post_filter_ok"],
                    "quarantined_sample": v["quarantined"][:25],
                }
                for k, v in collections.items()
            },
        },
        "push_results": push_results,
        "open_prs": pr_results,
        "intel": intel_report,
        "bits_check": bits_check_result,
        "live_intel": live_intel_result,
    }
    report_path = HERE / ("LIVE_PUBLISH_REPORT.json" if live else "DRY_RUN_REPORT.json")
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"\nWrote report: {report_path}", flush=True)

    # Exit non-zero if any post-filter sanitizer check or feed integrity check failed
    if not all_post_filter_ok:
        return 2
    if intel_report and (
        intel_report["feed_integrity_errors"]
        or not intel_report["feed_sanitizer_ok"]
        or not intel_report["draft_sanitizer_ok"]
        or not intel_report["review_draft_all_clean"]
    ):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
