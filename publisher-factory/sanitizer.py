#!/usr/bin/env python3
"""Strict Secret, PII, Path, and Binary-Size Gate for GitHub & Teleion Intel Publishing.

Pure Python standard library. Read-only scanner: never mutates scanned directories
and never prints raw matched secret values (always masks previews).
"""

from __future__ import annotations

import argparse
import dataclasses
import fnmatch
import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable, Sequence

# Hard file-size guardrail: reject files larger than 15 MiB by default
DEFAULT_MAX_FILE_BYTES = 15 * 1024 * 1024  # 15 MiB
# Max bytes to inspect for text regexes per file (avoid RAM spikes on 8 GB Mac)
MAX_TEXT_SCAN_BYTES = 2 * 1024 * 1024  # 2 MiB

# Directories always skipped / rejected from public publishing
FORBIDDEN_DIR_NAMES = frozenset({
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "venv",
    ".venv311",
    ".venv312",
    ".evolution-venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".ipynb_checkpoints",
    ".tox",
    ".eggs",
    ".cache",
    ".next",
    ".turbo",
    ".parcel-cache",
    "DerivedData",
    "Pods",
    "site-packages",
    ".ssh",
    ".aws",
    ".gcloud",
    ".secrets",
    ".config",
    "credentials",
    "private",
    "state",
    "drive_chunks",
    "renders",
    "rendered",
    "cache",
    "fetched_sources",
})

# Path fragments (normalized forward-slash, lowercase) strictly forbidden from public publishing
FORBIDDEN_PATH_FRAGMENTS = (
    "atlas/search/30.json",
    "grokbot-recovery-20261226/private",
    "portfolio/private/",
    "discovery/plan/",
    "discovery/local/",
    "discovery/cache/",
    ".config/teleion-intel",
    "teleion-research/state/",
    "mac-drive-sync/state/",
    "media-offload/state/",
    "teleon-work-intake/runtime",
)

# Exact or glob filenames strictly forbidden from public publishing
FORBIDDEN_FILE_GLOBS = (
    ".env",
    ".env.*",
    "auth.json",
    "*token*.json",
    "*token*.txt",
    "*token*.yml",
    "*token*.yaml",
    "*credentials*",
    "*client_secret*",
    "*service_account*",
    "rclone.conf",
    "id_rsa",
    "id_rsa.*",
    "id_ed25519",
    "id_ed25519.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.keystore",
    "*.jks",
    "*.sqlite",
    "*.sqlite3",
    "*.sqlite-shm",
    "*.sqlite-wal",
    "*.db",
    "*.db-shm",
    "*.db-wal",
    ".DS_Store",
    "*.mp4",
    "*.mov",
    "*.mkv",
    "*.avi",
    "*.webm",
    "*.m4v",
    "*.wav",
    "*.flac",
    "*.mp3",
    "*.m4a",
    "*.aiff",
    "*.ogg",
    "*.zip",
    "*.tar",
    "*.tar.gz",
    "*.tgz",
    "*.7z",
    "*.rar",
    "*.dmg",
    "*.iso",
    "*.safetensors",
    "*.ckpt",
    "*.pt",
    "*.pth",
    "*.onnx",
    "*.gguf",
    "*.npz",
    "*.pkl",
    "*.pickle",
    "*dnc*.csv",
    "*dnc*.xlsx",
    "*dnc*.json",
    "*do_not_call*",  # sanitizer:ignore-line
    "*do-not-call*",  # sanitizer:ignore-line
    "*prospect*.csv",
    "*prospect*.xlsx",
    "*client_list*",
    "*customer_list*",
    "channels.csv",
    "videos.csv",
    "other-media.csv",
    "working-dirs.json",
    "receipts.json",
    "submission-history.csv",
    "published.csv",
    "mine.json",
    "attempts.jsonl",
)

# Explicitly allowed template filenames that would otherwise match .env.* or *token*
ALLOWED_TEMPLATE_FILENAMES = frozenset({
    ".env.example",
    ".env.template",
    ".env.sample",
    "token_budget_example.json",
})

# Binary extensions where text-regex scanning is skipped (only path/ext/size checked)
BINARY_EXTENSIONS = frozenset({
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".bmp",
    ".tiff",
    ".pdf",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".eot",
    ".glb",
    ".gltf",
    ".wasm",
    ".pyc",
    ".pyo",
    ".so",
    ".dylib",
    ".dll",
    ".exe",
})

# High-precision secret & PII regular expressions
SECRET_PATTERNS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "secret_openai_anthropic_stripe_key",
        "API key starting with sk-",
        re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b"),
    ),
    (
        "secret_github_token",
        "GitHub personal/OAuth/fine-grained token",
        re.compile(
            r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{22,}\b"
        ),
    ),
    (
        "secret_google_api_key",
        "Google API key (AIza...)",
        re.compile(r"\bAIza[0-9A-Za-z_-]{30,45}\b"),
    ),
    (
        "secret_aws_access_key",
        "AWS access key ID (AKIA/ASIA...)",
        re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b"),
    ),
    (
        "secret_slack_token",
        "Slack API token (xox*)",
        re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b"),
    ),
    (
        "secret_huggingface_token",
        "Hugging Face token (hf_...)",
        re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
    ),
    (
        "secret_private_key_block",
        "PEM private key block",
        re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----"
        ),
    ),
    (
        "secret_bearer_token",
        "Hardcoded HTTP Bearer token",
        re.compile(
            r"""(?i)\bauthorization\s*[:=]\s*['"]?bearer\s+(?!<|YOUR_|PLACEHOLDER|REDACTED|\$\{|__|\+|\s)[A-Za-z0-9._\-]{16,}"""
        ),
    ),
    (
        "secret_oauth_or_api_assignment",
        "Hardcoded OAuth client_secret / refresh_token / sender_key / api_secret",
        re.compile(
            r"""(?i)['"]?(?:client_secret|refresh_token|access_token|sender_key|api_secret|private_key_id|aws_secret_access_key|rclone_token)['"]?\s*[:=]\s*['"](?!<|YOUR_|PLACEHOLDER|REDACTED|\$\{|__|example|dummy|test|changeme|none|null)[A-Za-z0-9/+=._\-]{12,}['"]"""
        ),
    ),
    (
        "secret_signed_url",
        "Signed URL with credential/signature query parameter",
        re.compile(
            r"""(?i)https?://[^\s"'<>]+(?:X-Amz-Signature=|GoogleAccessId=|AWSAccessKeyId=|Signature=[A-Za-z0-9%_~-]{16,}|access_token=[A-Za-z0-9._-]{16,}|sig=[A-Za-z0-9%_~-]{20,})"""
        ),
    ),
    (
        "pii_private_google_drive_link",
        "Private Google Drive or Google Docs item URL",
        re.compile(
            r"""(?i)https?://(?:drive|docs)\.google\.com/(?:file/d/|drive/folders/|spreadsheets/d/|document/d/|presentation/d/)[A-Za-z0-9_-]{15,}"""
        ),
    ),
    (
        "pii_personal_email",
        "Personal email address (gmail/yahoo/icloud/outlook/hotmail/proton)",
        re.compile(
            r"""(?i)\b[A-Za-z0-9._%+-]+@(?:gmail\.com|googlemail\.com|yahoo\.com|icloud\.com|me\.com|outlook\.com|hotmail\.com|live\.com|proton\.me|protonmail\.com)\b"""
        ),
    ),
    (
        "pii_dnc_or_prospect_header",
        "Prospecting / Do-Not-Call (DNC) personal contact dataset",  # sanitizer:ignore-line
        re.compile(
            r"""(?i)\b(?:do[_-]not[_-]call|do\s+not\s+call\s+(?:list|registry|status)|dnc[ _-]?(?:status|list|flag)|cold[ _-]?outreach[ _-]?list|prospect[ _-]?(?:email|list|phone))\b"""  # sanitizer:ignore-line
        ),
    ),
    (
        "pii_us_ssn",
        "Possible US Social Security Number",
        re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
    ),
)

# Secondary hygiene warning pattern (non-blocking by default unless strict_paths=True)
LOCAL_HOME_PATH_RE = re.compile(r"/Users/[A-Za-z0-9._-]+/")

# Safe placeholder tokens inside email/URL examples that should not trigger false positives
SAFE_EMAIL_ALLOWLIST = frozenset({
    "example@gmail.com",
    "user@gmail.com",
    "test@gmail.com",
    "you@gmail.com",
    "your-email@gmail.com",
    "noreply@gmail.com",
})


@dataclasses.dataclass(frozen=True)
class Finding:
    path: str
    code: str
    severity: str  # "BLOCK" or "WARN"
    message: str
    line: int | None = None
    preview: str | None = None

    def to_dict(self) -> dict:
        out = {
            "path": self.path,
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
        }
        if self.line is not None:
            out["line"] = self.line
        if self.preview is not None:
            out["preview"] = self.preview
        return out


@dataclasses.dataclass
class ScanReport:
    root: str
    files_scanned: int = 0
    files_passed: int = 0
    files_blocked: int = 0
    total_bytes_passed: int = 0
    findings: list[Finding] = dataclasses.field(default_factory=list)
    passed_files: list[str] = dataclasses.field(default_factory=list)
    blocked_files: list[str] = dataclasses.field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.files_blocked == 0 and not any(f.severity == "BLOCK" for f in self.findings)

    def to_dict(self, include_passed_list: bool = False) -> dict:
        d = {
            "root": self.root,
            "ok": self.ok,
            "files_scanned": self.files_scanned,
            "files_passed": self.files_passed,
            "files_blocked": self.files_blocked,
            "total_bytes_passed": self.total_bytes_passed,
            "block_count": sum(1 for f in self.findings if f.severity == "BLOCK"),
            "warn_count": sum(1 for f in self.findings if f.severity == "WARN"),
            "blocked_files": self.blocked_files,
            "findings": [f.to_dict() for f in self.findings],
        }
        if include_passed_list:
            d["passed_files"] = self.passed_files
        return d


def mask_match(value: str) -> str:
    """Redact matched secret so raw credentials never enter logs or reports."""
    cleaned = value.strip().replace("\n", " ")
    if len(cleaned) <= 8:
        return "***REDACTED***"
    return f"{cleaned[:4]}***REDACTED***{cleaned[-2:]}"


def is_forbidden_dir(dir_name: str, rel_dir: str = "") -> tuple[bool, str | None]:
    low = dir_name.lower()
    if low in FORBIDDEN_DIR_NAMES or low.startswith((".venv", "venv-", ".git-")):
        return True, f"Forbidden directory name: {dir_name}"
    norm = rel_dir.replace("\\", "/").lower().strip("/") + "/"
    for frag in FORBIDDEN_PATH_FRAGMENTS:
        if frag in norm:
            return True, f"Forbidden path fragment: {frag}"
    return False, None


def check_path_rules(
    file_path: Path,
    rel_path: str,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    allow_media: bool = False,
    check_source_parent_path: bool = True,
) -> list[Finding]:
    """Check filename, path fragments, symlinks, and byte size without reading file content."""
    findings: list[Finding] = []
    norm_rel = rel_path.replace("\\", "/")
    norm_low = norm_rel.lower()
    name = file_path.name
    name_low = name.lower()

    # 1. Symlink check
    if file_path.is_symlink():
        findings.append(
            Finding(
                path=norm_rel,
                code="forbidden_symlink",
                severity="BLOCK",
                message="Symlinks are blocked from public staging to prevent path escape",
            )
        )
        return findings

    # 2. Forbidden directory parts anywhere in path
    parts_low = [p.lower() for p in Path(norm_rel).parts[:-1]]
    for part in parts_low:
        if part in FORBIDDEN_DIR_NAMES or part.startswith((".venv", "venv-", ".git-")):
            findings.append(
                Finding(
                    path=norm_rel,
                    code="forbidden_directory",
                    severity="BLOCK",
                    message=f"File resides inside forbidden directory '{part}'",
                )
            )
            break

    # 3. Forbidden path fragments
    full_low = str(file_path).replace("\\", "/").lower()
    for frag in FORBIDDEN_PATH_FRAGMENTS:
        if frag in norm_low or (check_source_parent_path and frag in full_low):
            findings.append(
                Finding(
                    path=norm_rel,
                    code="forbidden_path",
                    severity="BLOCK",
                    message=f"Matches forbidden path rule '{frag}'",
                )
            )
            break

    # 4. Forbidden filename globs (unless explicitly allowed template)
    if name_low not in ALLOWED_TEMPLATE_FILENAMES:
        for pat in FORBIDDEN_FILE_GLOBS:
            if allow_media and pat in ("*.mp4", "*.mov", "*.wav", "*.mp3", "*.m4a", "*.webm"):
                continue
            if fnmatch.fnmatch(name_low, pat):
                findings.append(
                    Finding(
                        path=norm_rel,
                        code="forbidden_filename",
                        severity="BLOCK",
                        message=f"Filename '{name}' matches forbidden pattern '{pat}'",
                    )
                )
                break

    # 5. File size check
    try:
        size = file_path.stat().st_size
    except OSError as exc:
        findings.append(
            Finding(
                path=norm_rel,
                code="unreadable_file",
                severity="BLOCK",
                message=f"Cannot stat file: {exc}",
            )
        )
        return findings

    if size > max_file_bytes:
        findings.append(
            Finding(
                path=norm_rel,
                code="oversized_file",
                severity="BLOCK",
                message=f"File size {size:,} bytes exceeds limit {max_file_bytes:,} bytes",
            )
        )

    return findings


def scan_text_content(
    text: str,
    rel_path: str,
    *,
    strict_local_paths: bool = False,
) -> list[Finding]:
    """Scan UTF-8 text content for secrets, PII, signed URLs, and private Drive links."""
    findings: list[Finding] = []
    norm_rel = rel_path.replace("\\", "/")

    # Skip scanning sanitizer's own regex definitions/tests if explicitly marked
    lines = text.splitlines()
    for line_no, line in enumerate(lines, start=1):
        if "sanitizer:ignore-line" in line:
            continue
        for code, desc, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(line):
                raw = match.group(0)
                if code == "pii_personal_email" and raw.lower() in SAFE_EMAIL_ALLOWLIST:
                    continue
                if code == "pii_us_ssn":
                    # Avoid false positives on ISO-like or CSS/UUID/hash sequences
                    start, end = match.start(), match.end()
                    before = line[start - 1] if start > 0 else " "
                    after = line[end] if end < len(line) else " "
                    if before in ("-", "_", "/") or after in ("-", "_", "/"):
                        continue
                findings.append(
                    Finding(
                        path=norm_rel,
                        code=code,
                        severity="BLOCK",
                        message=desc,
                        line=line_no,
                        preview=mask_match(raw),
                    )
                )
                break  # One finding per rule per line is enough

        if strict_local_paths and LOCAL_HOME_PATH_RE.search(line):
            findings.append(
                Finding(
                    path=norm_rel,
                    code="local_home_path",
                    severity="BLOCK",
                    message="Hardcoded local macOS home path (/Users/<name>/)",
                    line=line_no,
                    preview="/Users/***REDACTED***/",
                )
            )

    return findings


def scan_file(
    file_path: Path,
    rel_path: str | None = None,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    strict_local_paths: bool = False,
    allow_media: bool = False,
    check_source_parent_path: bool = True,
) -> tuple[bool, list[Finding], int]:
    """Scan a single file. Returns (passed, findings, size_bytes)."""
    rel = rel_path if rel_path is not None else file_path.name
    findings = check_path_rules(
        file_path,
        rel,
        max_file_bytes=max_file_bytes,
        allow_media=allow_media,
        check_source_parent_path=check_source_parent_path,
    )
    size = 0
    if file_path.exists() and not file_path.is_symlink():
        try:
            size = file_path.stat().st_size
        except OSError:
            size = 0

    if any(f.severity == "BLOCK" for f in findings):
        return False, findings, size

    ext = file_path.suffix.lower()
    if ext not in BINARY_EXTENSIONS and size > 0:
        try:
            with file_path.open("rb") as fh:
                raw = fh.read(MAX_TEXT_SCAN_BYTES)
            # Detect binary blob via NUL byte heuristic
            if b"\x00" not in raw[:8192]:
                text = raw.decode("utf-8", errors="replace")
                findings.extend(
                    scan_text_content(
                        text, rel, strict_local_paths=strict_local_paths
                    )
                )
        except OSError as exc:
            findings.append(
                Finding(
                    path=rel,
                    code="unreadable_file",
                    severity="BLOCK",
                    message=f"Could not read file: {exc}",
                )
            )

    passed = not any(f.severity == "BLOCK" for f in findings)
    return passed, findings, size


def scan_tree(
    root: Path,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    strict_local_paths: bool = False,
    prune_forbidden_dirs: bool = True,
    exclude_globs: Sequence[str] = (),
) -> ScanReport:
    """Walk a directory tree and return a full ScanReport."""
    root = root.resolve()
    report = ScanReport(root=str(root))
    if not root.exists():
        report.findings.append(
            Finding(
                path=str(root),
                code="missing_root",
                severity="BLOCK",
                message="Target root directory does not exist",
            )
        )
        report.files_blocked = 1
        return report

    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        cur = Path(dirpath)
        rel_dir = "" if cur == root else str(cur.relative_to(root)).replace("\\", "/")

        if prune_forbidden_dirs:
            kept_dirs = []
            for d in sorted(dirnames):
                child_rel = f"{rel_dir}/{d}" if rel_dir else d
                forbidden, _ = is_forbidden_dir(d, child_rel)
                if not forbidden and not (cur / d).is_symlink():
                    kept_dirs.append(d)
            dirnames[:] = kept_dirs
        else:
            dirnames.sort()

        for fname in sorted(filenames):
            fpath = cur / fname
            rel_file = f"{rel_dir}/{fname}" if rel_dir else fname
            if any(fnmatch.fnmatch(rel_file, g) or fnmatch.fnmatch(fname, g) for g in exclude_globs):
                continue
            report.files_scanned += 1
            passed, findings, size = scan_file(
                fpath,
                rel_file,
                max_file_bytes=max_file_bytes,
                strict_local_paths=strict_local_paths,
            )
            report.findings.extend(findings)
            if passed:
                report.files_passed += 1
                report.total_bytes_passed += size
                report.passed_files.append(rel_file)
            else:
                report.files_blocked += 1
                report.blocked_files.append(rel_file)

    return report


def scan_json_payload(payload: object, label: str = "payload.json") -> tuple[bool, list[Finding]]:
    """Scan an in-memory JSON-serializable object (e.g., Intel bit batch or feed)."""
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    findings = scan_text_content(text, label, strict_local_paths=True)
    return not any(f.severity == "BLOCK" for f in findings), findings


def scan_file_list(
    files: Iterable[tuple[Path, str]],
    root_label: str = "manifest",
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    strict_local_paths: bool = False,
) -> ScanReport:
    """Scan an explicit list of (absolute_path, archive_rel_path) pairs."""
    report = ScanReport(root=root_label)
    for fpath, rel in files:
        report.files_scanned += 1
        passed, findings, size = scan_file(
            fpath,
            rel,
            max_file_bytes=max_file_bytes,
            strict_local_paths=strict_local_paths,
        )
        report.findings.extend(findings)
        if passed:
            report.files_passed += 1
            report.total_bytes_passed += size
            report.passed_files.append(rel)
        else:
            report.files_blocked += 1
            report.blocked_files.append(rel)
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Strict secret, PII, forbidden-path, and size gate for public publishing."
    )
    parser.add_argument("target", help="File or directory to scan")
    parser.add_argument(
        "--max-mb",
        type=float,
        default=15.0,
        help="Maximum allowed single file size in MiB (default: 15.0)",
    )
    parser.add_argument(
        "--strict-paths",
        action="store_true",
        help="Block hardcoded /Users/<name>/ paths inside text files",
    )
    parser.add_argument(
        "--no-prune",
        action="store_true",
        help="Scan inside forbidden directories instead of pruning them",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    target = Path(args.target)
    max_bytes = int(args.max_mb * 1024 * 1024)

    if target.is_file():
        passed, findings, size = scan_file(
            target,
            target.name,
            max_file_bytes=max_bytes,
            strict_local_paths=args.strict_paths,
        )
        report = ScanReport(
            root=str(target.resolve()),
            files_scanned=1,
            files_passed=1 if passed else 0,
            files_blocked=0 if passed else 1,
            total_bytes_passed=size if passed else 0,
            findings=findings,
            passed_files=[target.name] if passed else [],
            blocked_files=[] if passed else [target.name],
        )
    else:
        report = scan_tree(
            target,
            max_file_bytes=max_bytes,
            strict_local_paths=args.strict_paths,
            prune_forbidden_dirs=not args.no_prune,
        )

    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        status = "PASS" if report.ok else "BLOCKED"
        print(
            f"[{status}] {report.root} | scanned={report.files_scanned} "
            f"passed={report.files_passed} blocked={report.files_blocked} "
            f"clean_bytes={report.total_bytes_passed:,}"
        )
        for finding in report.findings[:50]:
            loc = f":{finding.line}" if finding.line else ""
            prev = f" ({finding.preview})" if finding.preview else ""
            print(f"  - [{finding.severity}] {finding.path}{loc} [{finding.code}] {finding.message}{prev}")
        if len(report.findings) > 50:
            print(f"  ... and {len(report.findings) - 50} more findings")

    return 0 if report.ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
