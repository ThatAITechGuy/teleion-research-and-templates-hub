#!/usr/bin/env python3
"""Post-Push GitHub Backup Integrity Auditor for ThatAITechGuy.

Strictly read-only verification script (zero mutations). Audits every expected
repository from PORTFOLIO_MANIFEST.json (and optional PRIVATE_BACKUP_MANIFEST.json)
via `gh api repos/<owner>/<repo>` plus `gh api repos/<owner>/<repo>/commits?per_page=5`
and checks HTTP 200 + JSONL integrity on:
  https://raw.githubusercontent.com/<owner>/teleion-research-and-templates-hub/main/graph/items.jsonl

Outputs a clean Markdown receipt (BACKUP_VERIFICATION_RECEIPT.md) and optional
JSON receipt.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Sequence

import backup_sync_agent
import sanitizer

HERE = Path(__file__).resolve().parent
DEFAULT_OWNER = "ThatAITechGuy"
DEFAULT_OUTPUT_MD = HERE / "BACKUP_VERIFICATION_RECEIPT.md"
HUB_REPO_NAME = "teleion-research-and-templates-hub"
RAW_FEED_REL_PATH = "main/graph/items.jsonl"


@dataclasses.dataclass
class RepoCheckResult:
    repo_name: str
    owner: str
    expected_visibility: str
    actual_visibility: str | None = None
    default_branch: str | None = None
    commit_count_sample: int = 0
    latest_commit_sha: str | None = None
    latest_author_email_clean: bool = True
    size_kb: int | None = None
    html_url: str | None = None
    passed: bool = False
    issues: list[str] = dataclasses.field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def default_http_get(url: str, timeout: int = 25) -> tuple[int, str]:
    """Perform a strictly read-only HTTPS GET request using urllib."""
    if not url.startswith("https://"):
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "teleion-backup-verifier/1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", resp.getcode())
            body = resp.read().decode("utf-8", errors="replace")
            return int(status), body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return int(exc.code), body


def verify_single_repo(
    owner: str,
    repo_name: str,
    expected_visibility: str,
    *,
    gh_bin: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> RepoCheckResult:
    """Audit one repository via read-only `gh api` calls."""
    gh = gh_bin or backup_sync_agent.resolve_gh_binary()
    res = RepoCheckResult(
        repo_name=repo_name,
        owner=owner,
        expected_visibility=expected_visibility,
    )

    repo_proc = runner(
        [gh, "api", f"repos/{owner}/{repo_name}"],
        capture_output=True,
        text=True,
        timeout=25,
    )
    if repo_proc.returncode != 0:
        err = ((repo_proc.stderr or "") + " " + (repo_proc.stdout or "")).strip()[:200]
        res.issues.append(f"repo_api_failed: {err or 'not found'}")
        return res

    try:
        meta = json.loads(repo_proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        res.issues.append(f"repo_json_invalid: {exc}")
        return res

    res.default_branch = meta.get("default_branch")
    actual_vis = meta.get("visibility")
    if not actual_vis and "private" in meta:
        actual_vis = "private" if meta["private"] else "public"
    res.actual_visibility = str(actual_vis).lower() if actual_vis else None
    res.size_kb = meta.get("size")
    res.html_url = meta.get("html_url") or f"https://github.com/{owner}/{repo_name}"

    if res.default_branch != "main":
        res.issues.append(f"default_branch_mismatch: expected 'main', got '{res.default_branch}'")
    if res.actual_visibility != expected_visibility.lower():
        res.issues.append(
            f"visibility_mismatch: expected '{expected_visibility.lower()}', got '{res.actual_visibility}'"
        )

    commits_proc = runner(
        [gh, "api", f"repos/{owner}/{repo_name}/commits?per_page=5"],
        capture_output=True,
        text=True,
        timeout=25,
    )
    if commits_proc.returncode != 0:
        err = ((commits_proc.stderr or "") + " " + (commits_proc.stdout or "")).strip()[:200]
        res.issues.append(f"commits_api_failed: {err or 'unable to list commits'}")
        return res

    try:
        commits = json.loads(commits_proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        res.issues.append(f"commits_json_invalid: {exc}")
        return res

    if not isinstance(commits, list) or len(commits) == 0:
        res.issues.append("empty_commit_history: expected >= 1 commit")
        return res

    res.commit_count_sample = len(commits)
    latest = commits[0] if isinstance(commits[0], dict) else {}
    res.latest_commit_sha = (latest.get("sha") or "")[:12] or None

    # Confirm commit metadata did not leak a personal email
    author_email = (
        (latest.get("commit") or {}).get("author", {}).get("email") or ""
    )
    if author_email:
        email_findings = sanitizer.scan_text_content(author_email, "commit_author_email")
        if email_findings:
            res.latest_author_email_clean = False
            res.issues.append("personal_email_in_latest_commit_author")

    res.passed = len(res.issues) == 0
    return res


def verify_raw_items_feed(
    owner: str,
    *,
    http_get: Callable[[str, int], tuple[int, str]] = default_http_get,
    timeout: int = 25,
) -> dict[str, Any]:
    """Verify HTTP 200 and clean JSONL content on the public raw graph/items.jsonl feed."""
    url = f"https://raw.githubusercontent.com/{owner}/{HUB_REPO_NAME}/{RAW_FEED_REL_PATH}"
    issues: list[str] = []
    http_status: int | None = None
    items_count = 0
    sanitizer_ok = False

    try:
        http_status, body = http_get(url, timeout)
    except Exception as exc:
        return {
            "url": url,
            "http_status": None,
            "items_count": 0,
            "sanitizer_ok": False,
            "passed": False,
            "issues": [f"http_fetch_error: {exc}"],
        }

    if http_status != 200:
        issues.append(f"expected_http_200_got_{http_status}")
    else:
        lines = [line for line in body.splitlines() if line.strip()]
        if not lines:
            issues.append("empty_items_jsonl")
        else:
            parsed_items: list[dict[str, Any]] = []
            for idx, line in enumerate(lines, start=1):
                try:
                    obj = json.loads(line)
                    if not isinstance(obj, dict):
                        issues.append(f"line_{idx}_not_json_object")
                    else:
                        parsed_items.append(obj)
                except json.JSONDecodeError as exc:
                    issues.append(f"line_{idx}_invalid_json: {exc}")
                    break
            items_count = len(parsed_items)
            if parsed_items:
                san_ok, findings = sanitizer.scan_json_payload(parsed_items, "graph/items.jsonl")
                sanitizer_ok = san_ok
                if not san_ok:
                    codes = sorted({f.code for f in findings})
                    issues.append(f"feed_sanitizer_failed: {codes}")

    return {
        "url": url,
        "http_status": http_status,
        "items_count": items_count,
        "sanitizer_ok": sanitizer_ok,
        "passed": len(issues) == 0,
        "issues": issues,
    }


def run_verification(
    repo_specs: Sequence[dict[str, Any]],
    *,
    owner: str = DEFAULT_OWNER,
    check_raw_feed: bool = True,
    gh_bin: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    http_get: Callable[[str, int], tuple[int, str]] = default_http_get,
) -> dict[str, Any]:
    """Run full read-only post-push verification across all expected repositories + raw feed."""
    results: list[RepoCheckResult] = []
    for spec in repo_specs:
        results.append(
            verify_single_repo(
                owner,
                spec["repo_name"],
                spec["visibility"],
                gh_bin=gh_bin,
                runner=runner,
            )
        )

    raw_feed = verify_raw_items_feed(owner, http_get=http_get) if check_raw_feed else None

    repos_passed = sum(1 for r in results if r.passed)
    repos_failed = len(results) - repos_passed
    all_passed = repos_failed == 0 and (raw_feed is None or bool(raw_feed["passed"]))

    return {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "owner": owner,
        "all_passed": all_passed,
        "summary": {
            "repos_checked": len(results),
            "repos_passed": repos_passed,
            "repos_failed": repos_failed,
            "raw_feed_passed": raw_feed["passed"] if raw_feed is not None else None,
        },
        "repos": [r.to_dict() for r in results],
        "raw_feed": raw_feed,
    }


def render_receipt_markdown(report: dict[str, Any]) -> str:
    """Render a clean human-readable Markdown verification receipt."""
    status_badge = "PASS" if report["all_passed"] else "FAIL"
    summary = report["summary"]
    lines = [
        f"# GitHub Backup Verification Receipt ({status_badge})",
        "",
        f"- **Generated (UTC):** `{report['generated_utc']}`",
        f"- **GitHub Owner:** `{report['owner']}`",
        f"- **Repositories Passed:** `{summary['repos_passed']} / {summary['repos_checked']}`",
    ]
    if report.get("raw_feed") is not None:
        rf = report["raw_feed"]
        lines.append(
            f"- **Raw Intel Feed (`graph/items.jsonl`):** `{'PASS' if rf['passed'] else 'FAIL'}` "
            f"(HTTP `{rf['http_status']}`, items=`{rf['items_count']}`, sanitizer=`{rf['sanitizer_ok']}`)"
        )
    lines.extend([
        "",
        "## Repository Audit Table",
        "",
        "| Repository | Expected Vis | Actual Vis | Branch | Commits (sample) | Latest SHA | Size (KiB) | Status |",
        "| --- | --- | --- | --- | ---: | --- | ---: | --- |",
    ])
    for r in report["repos"]:
        st = "PASS" if r["passed"] else "FAIL"
        size_val = str(r["size_kb"]) if r["size_kb"] is not None else "-"
        lines.append(
            f"| `{r['repo_name']}` | `{r['expected_visibility']}` | "
            f"`{r['actual_visibility'] or '-'}` | `{r['default_branch'] or '-'}` | "
            f"{r['commit_count_sample']} | `{r['latest_commit_sha'] or '-'}` | "
            f"{size_val} | **{st}** |"
        )

    failures = [r for r in report["repos"] if not r["passed"]]
    if failures:
        lines.extend(["", "## Repository Issues", ""])
        for r in failures:
            lines.append(f"- `{r['owner']}/{r['repo_name']}`: {'; '.join(r['issues'])}")

    if report.get("raw_feed") is not None:
        rf = report["raw_feed"]
        lines.extend([
            "",
            "## Raw Feed Check",
            "",
            f"- **URL:** `{rf['url']}`",
            f"- **HTTP Status:** `{rf['http_status']}`",
            f"- **Parsed JSONL Items:** `{rf['items_count']}`",
            f"- **Sanitizer Gate:** `{'PASS' if rf['sanitizer_ok'] else 'FAIL'}`",
        ])
        if rf["issues"]:
            lines.append(f"- **Issues:** {'; '.join(rf['issues'])}")

    lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only post-push GitHub backup verification auditor."
    )
    parser.add_argument(
        "--github-owner",
        default=DEFAULT_OWNER,
        help=f"GitHub owner to verify (default: {DEFAULT_OWNER}).",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=backup_sync_agent.DEFAULT_PUBLIC_MANIFEST,
        help="Path to public PORTFOLIO_MANIFEST.json.",
    )
    parser.add_argument(
        "--private-manifest",
        type=Path,
        default=backup_sync_agent.DEFAULT_PRIVATE_MANIFEST,
        help="Optional path to PRIVATE_BACKUP_MANIFEST.json.",
    )
    parser.add_argument(
        "--public-only",
        action="store_true",
        help="Only verify public repositories.",
    )
    parser.add_argument(
        "--private-only",
        action="store_true",
        help="Only verify private repositories (skips public raw feed check unless forced).",
    )
    parser.add_argument(
        "--repos",
        help="Comma-separated subset of repository names to verify.",
    )
    parser.add_argument(
        "--skip-raw-feed",
        action="store_true",
        help="Skip HTTP 200 verification of raw graph/items.jsonl.",
    )
    parser.add_argument(
        "--output-md",
        type=Path,
        default=DEFAULT_OUTPUT_MD,
        help=f"Output Markdown receipt path (default: {DEFAULT_OUTPUT_MD.name}).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Optional JSON receipt output path.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON report to stdout instead of Markdown summary.",
    )
    args = parser.parse_args(argv)

    if args.public_only and args.private_only:
        print("Error: cannot combine --public-only and --private-only", file=sys.stderr)
        return 2

    specs = backup_sync_agent.load_repo_specs(
        args.manifest,
        args.private_manifest,
        include_public=not args.private_only,
        include_private=not args.public_only,
    )
    if args.repos:
        wanted = {r.strip() for r in args.repos.split(",") if r.strip()}
        specs = [s for s in specs if s["repo_name"] in wanted]

    check_feed = (not args.skip_raw_feed) and (not args.private_only)
    report = run_verification(
        specs,
        owner=args.github_owner,
        check_raw_feed=check_feed,
    )

    md_text = render_receipt_markdown(report)
    if args.output_md:
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        args.output_md.write_text(md_text, encoding="utf-8")
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"[{'PASS' if report['all_passed'] else 'FAIL'}] owner={report['owner']} "
            f"repos={report['summary']['repos_passed']}/{report['summary']['repos_checked']} "
            f"raw_feed={report['summary']['raw_feed_passed']} -> {args.output_md}"
        )

    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
