#!/usr/bin/env python3
"""Repeatable Incremental GitHub Backup Sync Agent for ThatAITechGuy.

Pure Python standard library. Safe by default (--dry-run).

Features:
- Syncs curated public repositories from PORTFOLIO_MANIFEST.json and optional
  private backup repositories from PRIVATE_BACKUP_MANIFEST.json (if present).
- Enforces full sanitizer.py per-file gating AND a final sanitizer.scan_tree()
  verification gate on every staged repository before any commit or push.
- Incremental diff-aware mode: computes a deterministic SHA-256 tree manifest
  hash per repository and checkpoints state in
  ~/.local/state/teleion-backup-sync/state.json (never committed to repos),
  skipping unchanged repositories cleanly.
- Human-paced execution: --pace-seconds 45 (default) with +/-15% natural jitter
  between pushes, --max-repos-per-run 4 safety cap, and immediate abort on HTTP
  403 / 429 / GitHub rate-limit errors.
- Uses GitHub noreply commit identity (<id>+<login>@users.noreply.github.com).
- Configures repo-local http.postBuffer=104857600 and http.version=HTTP/1.1 and
  overrides osxkeychain with gh auth git-credential on HTTPS git operations to
  prevent curl HTTP 401 rewind errors on packs larger than 1 MiB.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import fnmatch
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Sequence

import sanitizer

HERE = Path(__file__).resolve().parent
DEFAULT_OWNER = "ThatAITechGuy"
DEFAULT_PUBLIC_MANIFEST = HERE / "PORTFOLIO_MANIFEST.json"
DEFAULT_PRIVATE_MANIFEST = HERE / "PRIVATE_BACKUP_MANIFEST.json"
DEFAULT_GITIGNORE_TEMPLATE = HERE / "templates" / "gitignore.teleion"
DEFAULT_STATE_PATH = Path.home() / ".local" / "state" / "teleion-backup-sync" / "state.json"

DEFAULT_PACE_SECONDS = 45.0
DEFAULT_JITTER_FRACTION = 0.15
DEFAULT_MAX_REPOS_PER_RUN = 4
DEFAULT_MAX_FILE_MB = 2.0
HARD_MAX_FILE_MB = 15.0

GIT_HTTP_POST_BUFFER = "104857600"  # 100 MiB
GIT_HTTP_VERSION = "HTTP/1.1"
HOMEBREW_GH_PATH = "/opt/homebrew/bin/gh"

RATE_LIMIT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("http_429", re.compile(r"(?i)\b(?:http(?:/[\d.]+)?\s+429|status(?:\s+code)?[:=\s]+429|error[:\s]+429|returned error:\s*429)\b")),
    ("too_many_requests", re.compile(r"(?i)too many requests")),
    ("secondary_rate_limit", re.compile(r"(?i)secondary rate limit|abuse detection mechanism")),
    ("api_rate_limit", re.compile(r"(?i)api rate limit exceeded|rate limit exceeded|x-ratelimit-remaining:\s*0")),
    ("http_403", re.compile(r"(?i)\b(?:http(?:/[\d.]+)?\s+403|status(?:\s+code)?[:=\s]+403|returned error:\s*403|403 forbidden)\b")),
    ("retry_after", re.compile(r"(?i)\bretry-after:\s*\d+")),
)


class SanitizerGateError(RuntimeError):
    """Raised when a staged repository fails final sanitizer verification."""


class RateLimitAbortError(RuntimeError):
    """Raised immediately when GitHub returns HTTP 403/429 or rate-limit signals."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"Rate limit / forbidden response detected ({reason}): {detail}".strip())
        self.reason = reason
        self.detail = detail


@dataclasses.dataclass
class RepoSyncOutcome:
    repo_name: str
    owner: str
    visibility: str
    source_manifest: str
    status: str
    tree_sha256: str | None = None
    previous_tree_sha256: str | None = None
    file_count: int = 0
    total_bytes: int = 0
    quarantined_count: int = 0
    missing_sources: list[str] = dataclasses.field(default_factory=list)
    created_new: bool = False
    commit_sha: str | None = None
    waited_seconds: float = 0.0
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def resolve_gh_binary() -> str:
    """Prefer Homebrew's /opt/homebrew/bin/gh when present, else PATH lookup."""
    if Path(HOMEBREW_GH_PATH).exists():
        return HOMEBREW_GH_PATH
    found = shutil.which("gh")
    return found if found else HOMEBREW_GH_PATH


def build_git_https_config_args(gh_bin: str | None = None) -> list[str]:
    """Return git -c flags that prevent osxkeychain 401 rewinds on packs > 1 MiB."""
    gh_path = gh_bin or resolve_gh_binary()
    return [
        "-c",
        f"http.postBuffer={GIT_HTTP_POST_BUFFER}",
        "-c",
        f"http.version={GIT_HTTP_VERSION}",
        "-c",
        "credential.helper=",
        "-c",
        f"credential.https://github.com.helper=!{gh_path} auth git-credential",
    ]


def detect_rate_limit_error(
    stderr: str,
    stdout: str = "",
    returncode: int = 1,
) -> str | None:
    """Inspect command output for HTTP 403 / 429 or GitHub rate-limit errors."""
    if returncode == 0:
        return None
    combined = f"{stderr}\n{stdout}"
    for code, pat in RATE_LIMIT_PATTERNS:
        if pat.search(combined):
            return code
    return None


def compute_jittered_pace(
    base_seconds: float,
    *,
    jitter_fraction: float = DEFAULT_JITTER_FRACTION,
    rng: random.Random | None = None,
) -> float:
    """Return base_seconds with natural +/-jitter_fraction uniform jitter."""
    if base_seconds <= 0:
        return 0.0
    frac = max(0.0, min(0.5, float(jitter_fraction)))
    low = base_seconds * (1.0 - frac)
    high = base_seconds * (1.0 + frac)
    generator = rng if rng is not None else random
    return float(generator.uniform(low, high))


def _match_any(rel_path: str, patterns: Sequence[str]) -> bool:
    norm = rel_path.replace("\\", "/")
    fname = Path(norm).name
    for pat in patterns:
        if fnmatch.fnmatch(norm, pat):
            return True
        if "**/" in pat:
            trimmed = pat.replace("**/", "")
            if fnmatch.fnmatch(norm, trimmed) or fnmatch.fnmatch(fname, trimmed):
                return True
    return False


def _normalize_mapping(raw_mapping: dict[str, Any]) -> dict[str, Any] | None:
    src = raw_mapping.get("src") or raw_mapping.get("source") or raw_mapping.get("path")
    if not src:
        return None
    src_expanded = str(Path(str(src)).expanduser())
    dest = str(raw_mapping.get("dest") or raw_mapping.get("target") or ".")
    includes = raw_mapping.get("include_globs") or raw_mapping.get("include") or ["**/*"]
    excludes = raw_mapping.get("exclude_globs") or raw_mapping.get("exclude") or []
    return {
        "src": src_expanded,
        "dest": dest,
        "include_globs": list(includes) if isinstance(includes, (list, tuple)) else [str(includes)],
        "exclude_globs": list(excludes) if isinstance(excludes, (list, tuple)) else [str(excludes)],
        "curated_export_from_private": bool(raw_mapping.get("curated_export_from_private", False)),
    }


def normalize_repo_spec(
    raw: dict[str, Any],
    *,
    default_visibility: str,
    source_manifest: str,
) -> dict[str, Any]:
    """Normalize a repository entry from public or private backup manifests."""
    repo_name = str(raw.get("repo_name") or raw.get("name") or "").strip()
    if not repo_name:
        raise ValueError(f"Manifest entry missing repo_name in {source_manifest}")

    vis = str(raw.get("visibility") or default_visibility).strip().lower()
    if vis not in ("public", "private"):
        vis = default_visibility

    raw_mappings = raw.get("source_mappings")
    if raw_mappings is None and raw.get("source_dir"):
        raw_mappings = [{"src": raw["source_dir"], "dest": "."}]
    elif raw_mappings is None and raw.get("sources"):
        raw_mappings = raw["sources"]

    mappings: list[dict[str, Any]] = []
    for item in raw_mappings or []:
        if isinstance(item, str):
            norm = _normalize_mapping({"src": item, "dest": "."})
        elif isinstance(item, dict):
            norm = _normalize_mapping(item)
        else:
            norm = None
        if norm is not None:
            mappings.append(norm)

    max_file_mb = raw.get("max_file_mb")
    if max_file_mb is not None:
        max_file_mb = min(float(max_file_mb), HARD_MAX_FILE_MB)

    return {
        "repo_name": repo_name,
        "visibility": vis,
        "title": str(raw.get("title") or repo_name),
        "description": str(raw.get("description") or f"Sanitized backup repository for {repo_name}."),
        "topics": [str(t) for t in (raw.get("topics") or [])],
        "license": str(raw.get("license") or ("MIT" if vis == "public" else "PROPRIETARY")),
        "source_mappings": mappings,
        "source_manifest": source_manifest,
        "max_file_mb": max_file_mb,
    }


def _extract_repo_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict)]
    if isinstance(payload, dict):
        for key in ("curated_repos", "private_repos", "backup_repos", "repos"):
            val = payload.get(key)
            if isinstance(val, list):
                return [r for r in val if isinstance(r, dict)]
    return []


def load_repo_specs(
    public_manifest_path: Path | None = DEFAULT_PUBLIC_MANIFEST,
    private_manifest_path: Path | None = DEFAULT_PRIVATE_MANIFEST,
    *,
    include_public: bool = True,
    include_private: bool = True,
) -> list[dict[str, Any]]:
    """Load curated public and optional private backup repo specs without collisions."""
    specs_by_name: dict[str, dict[str, Any]] = {}
    ordered_names: list[str] = []

    if include_public and public_manifest_path and public_manifest_path.exists():
        pub_data = json.loads(public_manifest_path.read_text(encoding="utf-8"))
        for raw in _extract_repo_list(pub_data):
            spec = normalize_repo_spec(
                raw,
                default_visibility="public",
                source_manifest=public_manifest_path.name,
            )
            if spec["visibility"] != "public" or not spec["source_mappings"]:
                continue
            specs_by_name[spec["repo_name"]] = spec
            ordered_names.append(spec["repo_name"])

    if include_private and private_manifest_path and private_manifest_path.exists():
        priv_data = json.loads(private_manifest_path.read_text(encoding="utf-8"))
        for raw in _extract_repo_list(priv_data):
            spec = normalize_repo_spec(
                raw,
                default_visibility="private",
                source_manifest=private_manifest_path.name,
            )
            if not spec["source_mappings"]:
                continue
            if spec["repo_name"] not in specs_by_name:
                ordered_names.append(spec["repo_name"])
            specs_by_name[spec["repo_name"]] = spec

    return [specs_by_name[name] for name in ordered_names]


def collect_sanitized_candidates(
    repo_spec: dict[str, Any],
    *,
    max_file_bytes: int = int(DEFAULT_MAX_FILE_MB * 1024 * 1024),
) -> dict[str, Any]:
    """Collect, filter, and sanitize candidate files for one repository (read-only)."""
    effective_cap = max_file_bytes
    if repo_spec.get("max_file_mb") is not None:
        spec_cap = int(min(float(repo_spec["max_file_mb"]), HARD_MAX_FILE_MB) * 1024 * 1024)
        effective_cap = min(max_file_bytes, spec_cap) if repo_spec["visibility"] == "public" else spec_cap

    passed_records: list[tuple[Path, str, int, bool]] = []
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

        if src_root.is_file():
            rel_in_src = src_root.name
            archive_rel = rel_in_src if dest_prefix in ("", ".") else f"{dest_prefix}/{rel_in_src}"
            if archive_rel not in seen_dests:
                strict_paths = archive_rel.endswith(".plist.template") or curated_export
                ok, findings, size = sanitizer.scan_file(
                    src_root,
                    archive_rel,
                    max_file_bytes=effective_cap,
                    strict_local_paths=strict_paths,
                    check_source_parent_path=not curated_export,
                )
                if ok:
                    seen_dests.add(archive_rel)
                    passed_records.append((src_root, archive_rel, size, curated_export))
                else:
                    quarantined.append({
                        "archive_rel": archive_rel,
                        "size_bytes": size,
                        "reasons": [f.to_dict() for f in findings if f.severity == "BLOCK"],
                    })
            continue

        for dirpath, dirnames, filenames in os.walk(src_root, topdown=True, followlinks=False):
            cur = Path(dirpath)
            rel_dir = "" if cur == src_root else str(cur.relative_to(src_root)).replace("\\", "/")

            kept_dirs = []
            for d in sorted(dirnames):
                child_rel = f"{rel_dir}/{d}" if rel_dir else d
                forbidden, _ = sanitizer.is_forbidden_dir(d, child_rel)
                if forbidden or (cur / d).is_symlink():
                    continue
                if excludes and (_match_any(child_rel + "/", excludes) or _match_any(child_rel + "/x", excludes)):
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

                strict_paths = (
                    dest_prefix == "launchagents"
                    or archive_rel.endswith(".plist.template")
                    or curated_export
                )
                ok, findings, size = sanitizer.scan_file(
                    fpath,
                    archive_rel,
                    max_file_bytes=effective_cap,
                    strict_local_paths=strict_paths,
                    check_source_parent_path=not curated_export,
                )
                if ok:
                    seen_dests.add(archive_rel)
                    passed_records.append((fpath, archive_rel, size, curated_export))
                else:
                    quarantined.append({
                        "archive_rel": archive_rel,
                        "size_bytes": size,
                        "reasons": [f.to_dict() for f in findings if f.severity == "BLOCK"],
                    })

    # Post-filter verification pass
    verify_blocks = 0
    for fpath, rel, _, curated_export in passed_records:
        strict_paths = rel.endswith(".plist.template") or rel.startswith("launchagents/") or curated_export
        ok, _, _ = sanitizer.scan_file(
            fpath,
            rel,
            max_file_bytes=effective_cap,
            strict_local_paths=strict_paths,
            check_source_parent_path=not curated_export,
        )
        if not ok:
            verify_blocks += 1

    passed_files = sorted(
        [(p, rel, sz) for p, rel, sz, _ in passed_records],
        key=lambda item: item[1],
    )
    return {
        "repo_name": repo_spec["repo_name"],
        "visibility": repo_spec["visibility"],
        "effective_cap_bytes": effective_cap,
        "passed_files": passed_files,
        "file_count": len(passed_files),
        "total_bytes": sum(sz for _, _, sz in passed_files),
        "quarantined_count": len(quarantined),
        "quarantined": quarantined,
        "missing_sources": missing_sources,
        "post_filter_ok": verify_blocks == 0,
        "post_filter_blocks": verify_blocks,
    }


def render_generated_readme(
    repo_spec: dict[str, Any],
    owner: str,
    file_count: int,
    total_bytes: int,
) -> str:
    """Render a deterministic fallback README when the source repo omits root README.md."""
    url = f"https://github.com/{owner}/{repo_spec['repo_name']}"
    topics = ", ".join(f"`{t}`" for t in repo_spec.get("topics", [])) or "`backup`"
    vis_label = "open-source release" if repo_spec["visibility"] == "public" else "private sanitized backup"
    lines = [
        f"# {repo_spec['title']}",
        "",
        f"> Curated {vis_label} for `{owner}/{repo_spec['repo_name']}`.",
        "",
        repo_spec["description"],
        "",
        "## Snapshot Summary",
        "",
        f"- **Repository:** `{url}`",
        f"- **Visibility:** `{repo_spec['visibility']}`",
        f"- **License:** `{repo_spec.get('license', 'MIT')}`",
        f"- **Topics:** {topics}",
        f"- **Verified Files:** `{file_count}` files (`{total_bytes / 1024:.1f} KiB`)",
        "",
        "## Sanitization Guarantee",
        "",
        "Every file in this repository passed automated `sanitizer.py` scanning and final staged-tree verification prior to commit.",
        "",
    ]
    return "\n".join(lines)


def build_virtual_root_files(
    repo_spec: dict[str, Any],
    collection: dict[str, Any],
    owner: str,
    *,
    gitignore_template: Path | None = DEFAULT_GITIGNORE_TEMPLATE,
) -> dict[str, bytes]:
    """Build deterministic generated root files (.gitignore / README.md) if absent."""
    present = {rel for _, rel, _ in collection["passed_files"]}
    virtual: dict[str, bytes] = {}
    if ".gitignore" not in present and gitignore_template and gitignore_template.exists():
        virtual[".gitignore"] = gitignore_template.read_bytes()
    if "README.md" not in present:
        readme_text = render_generated_readme(
            repo_spec, owner, collection["file_count"], collection["total_bytes"]
        )
        virtual["README.md"] = readme_text.encode("utf-8")
    return virtual


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def compute_tree_manifest_hash(
    passed_files: Sequence[tuple[Path, str, int]],
    *,
    extra_virtual_files: dict[str, bytes] | None = None,
) -> tuple[str, dict[str, str]]:
    """Compute a deterministic SHA-256 tree manifest hash over sorted (rel, size, sha256).

    Order-independent and immune to filesystem mtimes or staging paths.
    """
    entries: dict[str, tuple[int, str]] = {}
    for src_path, archive_rel, _ in passed_files:
        norm_rel = archive_rel.replace("\\", "/")
        size = src_path.stat().st_size
        entries[norm_rel] = (size, _sha256_file(src_path))

    for rel, raw_bytes in (extra_virtual_files or {}).items():
        norm_rel = rel.replace("\\", "/")
        if norm_rel not in entries:
            entries[norm_rel] = (len(raw_bytes), hashlib.sha256(raw_bytes).hexdigest())

    manifest_hasher = hashlib.sha256()
    file_hashes: dict[str, str] = {}
    for norm_rel in sorted(entries.keys()):
        size, digest = entries[norm_rel]
        file_hashes[norm_rel] = digest
        manifest_hasher.update(f"{norm_rel}\0{size}\0{digest}\n".encode("utf-8"))

    return manifest_hasher.hexdigest(), file_hashes


def ensure_state_outside_repos(state_path: Path, repo_specs: Sequence[dict[str, Any]]) -> None:
    """Guardrail ensuring state.json is never stored inside any synced workspace."""
    resolved_state = state_path.expanduser().resolve()
    for spec in repo_specs:
        for mapping in spec.get("source_mappings", []):
            src_resolved = Path(mapping["src"]).expanduser().resolve()
            if src_resolved.is_dir():
                try:
                    resolved_state.relative_to(src_resolved)
                except ValueError:
                    continue
                raise ValueError(
                    f"Refusing to place sync state inside repository source tree: {resolved_state}"
                )


def load_state(state_path: Path) -> dict[str, Any]:
    """Load incremental backup state JSON, initializing empty schema if absent."""
    p = state_path.expanduser()
    if not p.exists():
        return {"schema_version": 1, "updated_utc": None, "repos": {}}
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {"schema_version": 1, "updated_utc": None, "repos": {}}
    data.setdefault("schema_version", 1)
    data.setdefault("repos", {})
    return data


def save_state(state_path: Path, state: dict[str, Any]) -> None:
    """Atomically persist incremental sync state outside repositories (mode 0600)."""
    p = state_path.expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(p.parent, 0o700)
    except OSError:
        pass
    state["updated_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    payload = json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    fd, tmp_name = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=str(p.parent))
    try:
        os.chmod(tmp_name, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        os.replace(tmp_name, p)
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _run_cmd(
    cmd: Sequence[str],
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    check: bool = True,
    timeout: int = 180,
) -> subprocess.CompletedProcess[str]:
    proc = runner(list(cmd), capture_output=True, text=True, timeout=timeout)
    rate_reason = detect_rate_limit_error(proc.stderr or "", proc.stdout or "", proc.returncode)
    if rate_reason is not None:
        snippet = ((proc.stderr or "") + " " + (proc.stdout or "")).strip()[:300]
        raise RateLimitAbortError(rate_reason, snippet)
    if check and proc.returncode != 0:
        detail = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()[:400]
        raise RuntimeError(f"Command failed (rc={proc.returncode}): {' '.join(cmd[:4])} :: {detail}")
    return proc


def check_gh_auth(
    *,
    gh_bin: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[bool, str]:
    gh = gh_bin or resolve_gh_binary()
    try:
        proc = runner([gh, "auth", "status"], capture_output=True, text=True, timeout=15)
        msg = ((proc.stdout or "") + (proc.stderr or "")).strip()
        return proc.returncode == 0, msg
    except FileNotFoundError:
        return False, "gh CLI not installed"
    except Exception as exc:
        return False, str(exc)


def get_gh_viewer(
    *,
    gh_bin: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[str, int] | None:
    gh = gh_bin or resolve_gh_binary()
    try:
        proc = runner(
            [gh, "api", "user", "--jq", r'(.login) + "|" + (.id|tostring)'],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0 and "|" in (proc.stdout or ""):
            login, uid = proc.stdout.strip().split("|", 1)
            return login.strip(), int(uid.strip())
    except Exception:
        pass
    return None


def resolve_noreply_identity(
    owner: str,
    viewer: tuple[str, int] | None,
    *,
    gh_bin: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[str, str]:
    """Return GitHub noreply commit author (name, email) avoiding personal emails."""
    if viewer and owner.lower() == viewer[0].lower():
        return viewer[0], f"{viewer[1]}+{viewer[0]}@users.noreply.github.com"

    gh = gh_bin or resolve_gh_binary()
    try:
        proc = runner(
            [gh, "api", f"users/{owner}", "--jq", r'(.login) + "|" + (.id|tostring)'],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0 and "|" in (proc.stdout or ""):
            login, uid = proc.stdout.strip().split("|", 1)
            return login.strip(), f"{int(uid.strip())}+{login.strip()}@users.noreply.github.com"
    except Exception:
        pass

    if viewer:
        return viewer[0], f"{viewer[1]}+{viewer[0]}@users.noreply.github.com"
    return owner, f"{owner}@users.noreply.github.com"


def stage_and_verify_tree(
    stage_root: Path,
    repo_spec: dict[str, Any],
    collection: dict[str, Any],
    owner: str,
    *,
    max_file_bytes: int,
    gitignore_template: Path | None = DEFAULT_GITIGNORE_TEMPLATE,
    final_tree_hook: Callable[[Path], None] | None = None,
) -> sanitizer.ScanReport:
    """Stage accepted files into stage_root and enforce final sanitizer.scan_tree() gate."""
    for src_path, archive_rel, _ in collection["passed_files"]:
        dst = stage_root / archive_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_path, dst)

    virtual_files = build_virtual_root_files(
        repo_spec, collection, owner, gitignore_template=gitignore_template
    )
    for rel, raw_bytes in virtual_files.items():
        dst = stage_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw_bytes)

    if final_tree_hook is not None:
        final_tree_hook(stage_root)

    # Mandatory final staged tree scan (no pruning: any forbidden dir/file in stage_root aborts!)
    final_scan = sanitizer.scan_tree(
        stage_root,
        max_file_bytes=max_file_bytes,
        strict_local_paths=False,
        prune_forbidden_dirs=False,
    )
    if not final_scan.ok:
        codes = sorted({f.code for f in final_scan.findings if f.severity == "BLOCK"})
        raise SanitizerGateError(
            f"Final staged tree scan blocked {final_scan.files_blocked} file(s) "
            f"for {owner}/{repo_spec['repo_name']}: {codes}"
        )

    # Strict local path enforcement for LaunchAgent templates inside staged tree
    for p in sorted(stage_root.rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(stage_root)).replace("\\", "/")
        if rel.endswith(".plist.template") or rel.startswith("launchagents/"):
            ok, findings, _ = sanitizer.scan_file(
                p,
                rel,
                max_file_bytes=max_file_bytes,
                strict_local_paths=True,
                check_source_parent_path=False,
            )
            if not ok:
                codes = sorted({f.code for f in findings if f.severity == "BLOCK"})
                raise SanitizerGateError(
                    f"Strict template path gate blocked {rel} for {owner}/{repo_spec['repo_name']}: {codes}"
                )

    return final_scan


def _configure_repo_local_git(
    repo_dir: Path,
    author_name: str,
    author_email: str,
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> None:
    """Configure noreply identity and Homebrew-safe HTTPS upload settings inside temp repo."""
    for key, value in (
        ("user.name", author_name),
        ("user.email", author_email),
        ("http.postBuffer", GIT_HTTP_POST_BUFFER),
        ("http.version", GIT_HTTP_VERSION),
    ):
        _run_cmd(["git", "-C", str(repo_dir), "config", key, value], runner=runner)


def _sync_working_tree(stage_root: Path, work_root: Path) -> None:
    """Mirror verified stage_root into a cloned git working tree while keeping .git."""
    for entry in list(work_root.iterdir()):
        if entry.name == ".git":
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()

    for src in stage_root.rglob("*"):
        rel = src.relative_to(stage_root)
        dst = work_root / rel
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def sync_single_repo_live(
    repo_spec: dict[str, Any],
    collection: dict[str, Any],
    owner: str,
    tree_sha256: str,
    *,
    author_name: str,
    author_email: str,
    viewer: tuple[str, int] | None = None,
    gh_bin: str | None = None,
    gitignore_template: Path | None = DEFAULT_GITIGNORE_TEMPLATE,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    sleep_fn: Callable[[float], None] = time.sleep,
    step_pause_seconds: float = 2.0,
    final_tree_hook: Callable[[Path], None] | None = None,
) -> dict[str, Any]:
    """Stage, final-scan, commit (incremental), and push one repository live."""
    repo_name = repo_spec["repo_name"]
    repo_full = f"{owner}/{repo_name}"
    gh = gh_bin or resolve_gh_binary()
    git_https_args = build_git_https_config_args(gh)
    effective_cap = collection["effective_cap_bytes"]

    if not collection["post_filter_ok"]:
        raise SanitizerGateError(f"Post-filter sanitizer failed for {repo_full}")
    if collection["file_count"] == 0:
        return {"status": "skipped_empty", "created_new": False, "commit_sha": None}

    with tempfile.TemporaryDirectory(prefix=f"backup-sync-{repo_name}-") as tmpdir:
        tmp_path = Path(tmpdir)
        stage_root = tmp_path / "stage"
        stage_root.mkdir(parents=True, exist_ok=True)

        # Final gate BEFORE touching remote GitHub or git!
        stage_and_verify_tree(
            stage_root,
            repo_spec,
            collection,
            owner,
            max_file_bytes=effective_cap,
            gitignore_template=gitignore_template,
            final_tree_hook=final_tree_hook,
        )

        # Check whether remote repo exists
        view_proc = _run_cmd([gh, "repo", "view", repo_full], runner=runner, check=False)
        created_new = False
        remote_url = f"https://github.com/{repo_full}.git"

        if view_proc.returncode != 0:
            vis_flag = "--public" if repo_spec["visibility"] == "public" else "--private"
            create_target = repo_name if (viewer and owner.lower() == viewer[0].lower()) else repo_full
            _run_cmd(
                [
                    gh,
                    "repo",
                    "create",
                    create_target,
                    vis_flag,
                    "--description",
                    repo_spec["description"][:350],
                ],
                runner=runner,
                check=True,
            )
            created_new = True
            if step_pause_seconds > 0:
                sleep_fn(step_pause_seconds)

        commit_msg = (
            f"Incremental sanitized backup sync: {repo_name} "
            f"({collection['file_count']} files, tree:{tree_sha256[:12]})"
        )
        push_dir = stage_root

        if created_new:
            _run_cmd(["git", "-C", str(stage_root), "init", "-b", "main"], runner=runner)
            _configure_repo_local_git(stage_root, author_name, author_email, runner=runner)
            _run_cmd(["git", "-C", str(stage_root), "add", "-A"], runner=runner)
            _run_cmd(["git", "-C", str(stage_root), "commit", "-m", commit_msg], runner=runner)
            _run_cmd(["git", "-C", str(stage_root), "remote", "add", "origin", remote_url], runner=runner)
            _run_cmd(
                ["git", "-C", str(stage_root), *git_https_args, "push", "-u", "origin", "main"],
                runner=runner,
            )
        else:
            work_root = tmp_path / "work"
            clone_proc = _run_cmd(
                ["git", *git_https_args, "clone", "--depth", "1", "--branch", "main", remote_url, str(work_root)],
                runner=runner,
                check=False,
            )
            if clone_proc.returncode == 0 and (work_root / ".git").exists():
                push_dir = work_root
                _sync_working_tree(stage_root, work_root)
                # Re-verify working tree after mirroring (pruning .git only)
                rescan = sanitizer.scan_tree(
                    work_root,
                    max_file_bytes=effective_cap,
                    prune_forbidden_dirs=True,
                )
                if not rescan.ok:
                    raise SanitizerGateError(
                        f"Post-mirror working tree scan blocked {rescan.files_blocked} file(s) for {repo_full}"
                    )
                _configure_repo_local_git(work_root, author_name, author_email, runner=runner)
                status_proc = _run_cmd(
                    ["git", "-C", str(work_root), "status", "--porcelain"],
                    runner=runner,
                )
                if not (status_proc.stdout or "").strip():
                    head_proc = _run_cmd(
                        ["git", "-C", str(work_root), "rev-parse", "HEAD"],
                        runner=runner,
                        check=False,
                    )
                    return {
                        "status": "synced_no_remote_diff",
                        "created_new": False,
                        "commit_sha": (head_proc.stdout or "").strip() or None,
                    }
                _run_cmd(["git", "-C", str(work_root), "add", "-A"], runner=runner)
                _run_cmd(["git", "-C", str(work_root), "commit", "-m", commit_msg], runner=runner)
                _run_cmd(
                    ["git", "-C", str(work_root), *git_https_args, "push", "origin", "main"],
                    runner=runner,
                )
            else:
                # Existing repo is empty / has no main branch yet
                _run_cmd(["git", "-C", str(stage_root), "init", "-b", "main"], runner=runner)
                _configure_repo_local_git(stage_root, author_name, author_email, runner=runner)
                _run_cmd(["git", "-C", str(stage_root), "add", "-A"], runner=runner)
                _run_cmd(["git", "-C", str(stage_root), "commit", "-m", commit_msg], runner=runner)
                _run_cmd(["git", "-C", str(stage_root), "remote", "add", "origin", remote_url], runner=runner)
                _run_cmd(
                    ["git", "-C", str(stage_root), *git_https_args, "push", "-u", "origin", "main"],
                    runner=runner,
                )

        head_proc = _run_cmd(
            ["git", "-C", str(push_dir), "rev-parse", "HEAD"],
            runner=runner,
            check=False,
        )
        commit_sha = (head_proc.stdout or "").strip() or None

        topics = [t.lower().replace("_", "-") for t in repo_spec.get("topics", [])[:10]]
        if created_new and topics:
            if step_pause_seconds > 0:
                sleep_fn(min(step_pause_seconds, 2.0))
            _run_cmd(
                [gh, "repo", "edit", repo_full, "--add-topic", ",".join(topics)],
                runner=runner,
                check=False,
            )

    return {
        "status": "pushed",
        "created_new": created_new,
        "commit_sha": commit_sha,
    }


def run_backup_sync(
    repo_specs: Sequence[dict[str, Any]],
    *,
    owner: str = DEFAULT_OWNER,
    live: bool = False,
    state_path: Path = DEFAULT_STATE_PATH,
    pace_seconds: float = DEFAULT_PACE_SECONDS,
    jitter_fraction: float = DEFAULT_JITTER_FRACTION,
    max_repos_per_run: int = DEFAULT_MAX_REPOS_PER_RUN,
    max_file_bytes: int = int(DEFAULT_MAX_FILE_MB * 1024 * 1024),
    force: bool = False,
    fail_on_quarantine: bool = False,
    gitignore_template: Path | None = DEFAULT_GITIGNORE_TEMPLATE,
    gh_bin: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    sleep_fn: Callable[[float], None] = time.sleep,
    rng: random.Random | None = None,
    viewer: tuple[str, int] | None = None,
    gh_authed: bool | None = None,
    final_tree_hook: Callable[[Path], None] | None = None,
    step_pause_seconds: float = 2.0,
) -> dict[str, Any]:
    """Execute one incremental backup sync run (dry-run by default)."""
    ensure_state_outside_repos(state_path, repo_specs)
    state = load_state(state_path)
    repos_state: dict[str, Any] = state.setdefault("repos", {})

    resolved_gh = gh_bin or resolve_gh_binary()
    if gh_authed is None:
        gh_authed_val, gh_auth_msg = check_gh_auth(gh_bin=resolved_gh, runner=runner)
    else:
        gh_authed_val, gh_auth_msg = gh_authed, ("authenticated" if gh_authed else "not authenticated")

    if live and not gh_authed_val:
        return {
            "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "mode": "LIVE",
            "owner": owner,
            "gh_authenticated": False,
            "stopped_reason": f"gh_not_authenticated: {gh_auth_msg}",
            "exit_code": 2,
            "counts": {
                "total_specs": len(repo_specs),
                "pushed": 0,
                "would_sync": 0,
                "skipped_unchanged": 0,
                "deferred_cap": 0,
                "blocked_sanitizer": 0,
                "errors": 0,
            },
            "outcomes": [],
        }

    if viewer is None and gh_authed_val:
        viewer = get_gh_viewer(gh_bin=resolved_gh, runner=runner)
    author_name, author_email = resolve_noreply_identity(
        owner, viewer, gh_bin=resolved_gh, runner=runner
    )

    outcomes: list[RepoSyncOutcome] = []
    changed_handled = 0
    live_push_attempts = 0
    stopped_reason: str | None = None
    exit_code = 0

    for spec in repo_specs:
        rname = spec["repo_name"]
        state_key = f"{owner}/{rname}"
        prev_entry = repos_state.get(state_key) or {}
        prev_hash = prev_entry.get("tree_sha256")

        if stopped_reason is not None:
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="aborted_rate_limit",
                    previous_tree_sha256=prev_hash,
                    detail=stopped_reason,
                )
            )
            continue

        collection = collect_sanitized_candidates(spec, max_file_bytes=max_file_bytes)
        if not collection["post_filter_ok"] or (fail_on_quarantine and collection["quarantined_count"] > 0):
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="blocked_sanitizer",
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                    detail="Blocked by sanitizer gate prior to staging",
                )
            )
            exit_code = max(exit_code, 2)
            continue

        if collection["file_count"] == 0:
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="skipped_empty",
                    previous_tree_sha256=prev_hash,
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                )
            )
            continue

        virtual_files = build_virtual_root_files(
            spec, collection, owner, gitignore_template=gitignore_template
        )
        tree_sha, _ = compute_tree_manifest_hash(
            collection["passed_files"], extra_virtual_files=virtual_files
        )

        # Incremental diff-aware skip when unchanged!
        if not force and prev_hash == tree_sha:
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="skipped_unchanged",
                    tree_sha256=tree_sha,
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                )
            )
            continue

        # Respect --max-repos-per-run safety cap on changed repos
        if max_repos_per_run > 0 and changed_handled >= max_repos_per_run:
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="deferred_max_repos_cap",
                    tree_sha256=tree_sha,
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                    detail=f"Deferred after reaching --max-repos-per-run {max_repos_per_run}",
                )
            )
            continue

        changed_handled += 1

        if not live:
            # Verify final staged tree scan even in dry-run without touching GitHub or state!
            try:
                with tempfile.TemporaryDirectory(prefix=f"dryrun-{rname}-") as dry_tmp:
                    stage_and_verify_tree(
                        Path(dry_tmp),
                        spec,
                        collection,
                        owner,
                        max_file_bytes=collection["effective_cap_bytes"],
                        gitignore_template=gitignore_template,
                        final_tree_hook=final_tree_hook,
                    )
            except SanitizerGateError as exc:
                outcomes.append(
                    RepoSyncOutcome(
                        repo_name=rname,
                        owner=owner,
                        visibility=spec["visibility"],
                        source_manifest=spec.get("source_manifest", ""),
                        status="blocked_sanitizer",
                        tree_sha256=tree_sha,
                        previous_tree_sha256=prev_hash,
                        file_count=collection["file_count"],
                        total_bytes=collection["total_bytes"],
                        quarantined_count=collection["quarantined_count"],
                        missing_sources=collection["missing_sources"],
                        detail=str(exc),
                    )
                )
                exit_code = max(exit_code, 2)
                continue

            planned_wait = (
                compute_jittered_pace(pace_seconds, jitter_fraction=jitter_fraction, rng=rng)
                if changed_handled > 1
                else 0.0
            )
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="dry_run_would_sync",
                    tree_sha256=tree_sha,
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                    waited_seconds=round(planned_wait, 2),
                )
            )
            continue

        # LIVE EXECUTION PATH (with human-paced jitter between pushes)
        waited = 0.0
        if live_push_attempts > 0 and pace_seconds > 0:
            waited = compute_jittered_pace(
                pace_seconds, jitter_fraction=jitter_fraction, rng=rng
            )
            sleep_fn(waited)
        live_push_attempts += 1

        try:
            res = sync_single_repo_live(
                spec,
                collection,
                owner,
                tree_sha,
                author_name=author_name,
                author_email=author_email,
                viewer=viewer,
                gh_bin=resolved_gh,
                gitignore_template=gitignore_template,
                runner=runner,
                sleep_fn=sleep_fn,
                step_pause_seconds=step_pause_seconds,
                final_tree_hook=final_tree_hook,
            )
        except SanitizerGateError as exc:
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="blocked_sanitizer",
                    tree_sha256=tree_sha,
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                    waited_seconds=round(waited, 2),
                    detail=str(exc),
                )
            )
            exit_code = max(exit_code, 2)
            continue
        except RateLimitAbortError as exc:
            stopped_reason = str(exc)
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="aborted_rate_limit",
                    tree_sha256=tree_sha,
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                    waited_seconds=round(waited, 2),
                    detail=stopped_reason,
                )
            )
            exit_code = 3
            continue
        except Exception as exc:
            outcomes.append(
                RepoSyncOutcome(
                    repo_name=rname,
                    owner=owner,
                    visibility=spec["visibility"],
                    source_manifest=spec.get("source_manifest", ""),
                    status="error",
                    tree_sha256=tree_sha,
                    previous_tree_sha256=prev_hash,
                    file_count=collection["file_count"],
                    total_bytes=collection["total_bytes"],
                    quarantined_count=collection["quarantined_count"],
                    missing_sources=collection["missing_sources"],
                    waited_seconds=round(waited, 2),
                    detail=str(exc),
                )
            )
            exit_code = max(exit_code, 1)
            continue

        now_utc = dt.datetime.now(dt.timezone.utc).isoformat()
        repos_state[state_key] = {
            "repo_name": rname,
            "owner": owner,
            "visibility": spec["visibility"],
            "tree_sha256": tree_sha,
            "file_count": collection["file_count"],
            "total_bytes": collection["total_bytes"],
            "last_pushed_utc": now_utc,
            "last_commit_sha": res.get("commit_sha"),
            "push_count": int(prev_entry.get("push_count", 0)) + (1 if res["status"] == "pushed" else 0),
        }
        save_state(state_path, state)

        outcomes.append(
            RepoSyncOutcome(
                repo_name=rname,
                owner=owner,
                visibility=spec["visibility"],
                source_manifest=spec.get("source_manifest", ""),
                status=res["status"],
                tree_sha256=tree_sha,
                previous_tree_sha256=prev_hash,
                file_count=collection["file_count"],
                total_bytes=collection["total_bytes"],
                quarantined_count=collection["quarantined_count"],
                missing_sources=collection["missing_sources"],
                created_new=bool(res.get("created_new")),
                commit_sha=res.get("commit_sha"),
                waited_seconds=round(waited, 2),
            )
        )

    counts = {
        "total_specs": len(repo_specs),
        "pushed": sum(1 for o in outcomes if o.status in ("pushed", "synced_no_remote_diff")),
        "would_sync": sum(1 for o in outcomes if o.status == "dry_run_would_sync"),
        "skipped_unchanged": sum(1 for o in outcomes if o.status == "skipped_unchanged"),
        "skipped_empty": sum(1 for o in outcomes if o.status == "skipped_empty"),
        "deferred_cap": sum(1 for o in outcomes if o.status == "deferred_max_repos_cap"),
        "blocked_sanitizer": sum(1 for o in outcomes if o.status == "blocked_sanitizer"),
        "aborted_rate_limit": sum(1 for o in outcomes if o.status == "aborted_rate_limit"),
        "errors": sum(1 for o in outcomes if o.status == "error"),
    }

    return {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": "LIVE" if live else "DRY-RUN",
        "owner": owner,
        "author_identity": f"{author_name} <{author_email}>",
        "gh_authenticated": gh_authed_val,
        "pace_seconds": pace_seconds,
        "jitter_fraction": jitter_fraction,
        "max_repos_per_run": max_repos_per_run,
        "state_file_name": state_path.name,
        "stopped_reason": stopped_reason,
        "exit_code": exit_code,
        "counts": counts,
        "outcomes": [o.to_dict() for o in outcomes],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Incremental sanitized GitHub backup sync engine (dry-run by default)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan, hash, diff against state, and verify staged trees without pushing (default).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Push changed sanitized repositories to GitHub and update local state.json.",
    )
    parser.add_argument(
        "--github-owner",
        default=DEFAULT_OWNER,
        help=f"Target GitHub owner/account (default: {DEFAULT_OWNER}).",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_PUBLIC_MANIFEST,
        help="Path to public PORTFOLIO_MANIFEST.json.",
    )
    parser.add_argument(
        "--private-manifest",
        type=Path,
        default=DEFAULT_PRIVATE_MANIFEST,
        help="Optional path to PRIVATE_BACKUP_MANIFEST.json.",
    )
    parser.add_argument(
        "--public-only",
        action="store_true",
        help="Only process public curated repositories.",
    )
    parser.add_argument(
        "--private-only",
        action="store_true",
        help="Only process private backup repositories.",
    )
    parser.add_argument(
        "--repos",
        help="Comma-separated subset of repository names to sync.",
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=DEFAULT_STATE_PATH,
        help="Local state JSON file path (default: ~/.local/state/teleion-backup-sync/state.json).",
    )
    parser.add_argument(
        "--pace-seconds",
        type=float,
        default=DEFAULT_PACE_SECONDS,
        help=f"Base human-paced delay in seconds between pushes with +/-15%% jitter (default: {DEFAULT_PACE_SECONDS}).",
    )
    parser.add_argument(
        "--max-repos-per-run",
        type=int,
        default=DEFAULT_MAX_REPOS_PER_RUN,
        help=f"Maximum changed repositories to push in one scheduled run (default: {DEFAULT_MAX_REPOS_PER_RUN}).",
    )
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=DEFAULT_MAX_FILE_MB,
        help=f"Maximum single file size in MiB (default: {DEFAULT_MAX_FILE_MB}, ceiling: {HARD_MAX_FILE_MB}).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force sync even when deterministic tree SHA-256 matches state.json.",
    )
    parser.add_argument(
        "--fail-on-quarantine",
        action="store_true",
        help="Block a repository if any candidate file is quarantined by sanitizer.py.",
    )
    parser.add_argument(
        "--report-json",
        type=Path,
        help="Optional path to write structured JSON run summary.",
    )
    args = parser.parse_args(argv)

    if args.live and args.dry_run:
        print("Error: cannot combine --live and --dry-run", file=sys.stderr)
        return 2
    if args.public_only and args.private_only:
        print("Error: cannot combine --public-only and --private-only", file=sys.stderr)
        return 2
    if args.max_file_mb <= 0 or args.max_file_mb > HARD_MAX_FILE_MB:
        print(f"Error: --max-file-mb must be in (0, {HARD_MAX_FILE_MB}]", file=sys.stderr)
        return 2
    if args.pace_seconds < 0:
        print("Error: --pace-seconds must be >= 0", file=sys.stderr)
        return 2
    if args.max_repos_per_run < 0:
        print("Error: --max-repos-per-run must be >= 0", file=sys.stderr)
        return 2

    live = bool(args.live) and not bool(args.dry_run)
    specs = load_repo_specs(
        args.manifest,
        args.private_manifest,
        include_public=not args.private_only,
        include_private=not args.public_only,
    )
    if args.repos:
        wanted = {r.strip() for r in args.repos.split(",") if r.strip()}
        specs = [s for s in specs if s["repo_name"] in wanted]

    report = run_backup_sync(
        specs,
        owner=args.github_owner,
        live=live,
        state_path=args.state_file,
        pace_seconds=args.pace_seconds,
        max_repos_per_run=args.max_repos_per_run,
        max_file_bytes=int(args.max_file_mb * 1024 * 1024),
        force=args.force,
        fail_on_quarantine=args.fail_on_quarantine,
    )

    print(
        f"=== Teleion Incremental Backup Sync [{report['mode']}] | owner={report['owner']} "
        f"| pace={report['pace_seconds']:.1f}s (+/-15%) | cap={report['max_repos_per_run']} ==="
    )
    for row in report["outcomes"]:
        sha_short = (row.get("tree_sha256") or "-")[:12]
        print(
            f"  - {row['repo_name']:38s} [{row['visibility']:7s}] {row['status']:22s} "
            f"files={row['file_count']:4d} sha={sha_short}"
        )
    c = report["counts"]
    print(
        f"Summary: total={c['total_specs']} pushed={c['pushed']} would_sync={c['would_sync']} "
        f"unchanged={c['skipped_unchanged']} deferred_cap={c['deferred_cap']} "
        f"blocked={c['blocked_sanitizer']} errors={c['errors']}"
    )
    if report.get("stopped_reason"):
        print(f"Stopped early: {report['stopped_reason']}", file=sys.stderr)

    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
