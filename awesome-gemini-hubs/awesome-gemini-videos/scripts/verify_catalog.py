#!/usr/bin/env python3
"""
Automated Catalog Schema, Deduplication & Live URL Verifier
===========================================================
Zero third-party dependencies (pure Python stdlib).

Usage:
  python3 scripts/verify_catalog.py                 # Offline schema + dedup + README sync check
  python3 scripts/verify_catalog.py --live          # Also live HTTP-verify every repository URL
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "catalog.json"
README_PATH = ROOT / "README.md"
REPORT_PATH = ROOT / "VERIFICATION_REPORT.json"

REQUIRED_ENTRY_KEYS = {"repo", "url", "category", "summary", "tags", "stars"}


def validate_schema(catalog: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if not isinstance(catalog.get("name"), str) or not catalog["name"].strip():
        errors.append("Missing top-level 'name'")
    entries = catalog.get("entries")
    if not isinstance(entries, list) or len(entries) < 5:
        errors.append("Expected 'entries' list with at least 5 verified items")
        return errors

    seen_urls = set()
    seen_repos = set()
    for idx, item in enumerate(entries):
        missing = REQUIRED_ENTRY_KEYS - set(item.keys())
        if missing:
            errors.append(f"Entry #{idx} missing keys: {sorted(missing)}")
            continue
        url = str(item["url"]).strip()
        repo = str(item["repo"]).strip().lower()
        if not url.startswith("https://github.com/"):
            errors.append(f"Entry #{idx} non-GitHub HTTPS URL: {url}")
        if url in seen_urls:
            errors.append(f"Duplicate URL in catalog: {url}")
        if repo in seen_repos:
            errors.append(f"Duplicate repo in catalog: {item['repo']}")
        seen_urls.add(url)
        seen_repos.add(repo)
        if not isinstance(item.get("tags"), list) or len(item["tags"]) == 0:
            errors.append(f"Entry {item['repo']} must have at least one tag")
        if not isinstance(item.get("stars"), int) or item["stars"] < 0:
            errors.append(f"Entry {item['repo']} invalid stars value")
    return errors


def check_readme_sync(catalog: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if not README_PATH.exists():
        return ["README.md missing"]
    readme = README_PATH.read_text(encoding="utf-8")
    for item in catalog.get("entries", []):
        if item["url"] not in readme:
            errors.append(f"README.md missing catalog entry link: {item['url']}")
    return errors


def check_live_urls(catalog: Dict[str, Any], timeout: float = 12.0) -> List[Dict[str, Any]]:
    results = []
    headers = {"User-Agent": "Teleion-Awesome-Verifier/1.0"}
    for item in catalog.get("entries", []):
        url = item["url"]
        req = urllib.request.Request(url, method="HEAD", headers=headers)
        status = 0
        ok = False
        err = ""
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = int(resp.status)
                ok = 200 <= status < 400
        except urllib.error.HTTPError as e:
            status = int(e.code)
            if status == 405:
                # Fallback to GET if HEAD disallowed
                try:
                    req2 = urllib.request.Request(url, method="GET", headers=headers)
                    with urllib.request.urlopen(req2, timeout=timeout) as resp2:
                        status = int(resp2.status)
                        ok = 200 <= status < 400
                except Exception as e2:
                    err = str(e2)
            else:
                err = str(e)
        except Exception as e:
            err = str(e)
        results.append({"repo": item["repo"], "url": url, "status": status, "ok": ok, "error": err})
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify awesome catalog schema, README sync & live HTTP 200 URLs")
    ap.add_argument("--live", action="store_true", help="Perform live HTTP checks against all catalog URLs")
    ap.add_argument("--write-report", action="store_true", help="Write VERIFICATION_REPORT.json")
    args = ap.parse_args()

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    schema_errors = validate_schema(catalog)
    readme_errors = check_readme_sync(catalog)

    live_results: List[Dict[str, Any]] = []
    live_failures: List[Dict[str, Any]] = []
    if args.live:
        live_results = check_live_urls(catalog)
        live_failures = [r for r in live_results if not r["ok"]]

    ok = (not schema_errors) and (not readme_errors) and (not live_failures)
    report = {
        "catalog": catalog.get("name"),
        "checked_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "entry_count": len(catalog.get("entries", [])),
        "schema_errors": schema_errors,
        "readme_errors": readme_errors,
        "live_checked": len(live_results),
        "live_passed": len(live_results) - len(live_failures),
        "live_failures": live_failures,
        "ok": ok,
    }
    if args.write_report:
        REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        f"[{catalog.get('name')}] entries={report['entry_count']} schema_err={len(schema_errors)} "
        f"readme_err={len(readme_errors)} live={report['live_passed']}/{report['live_checked']} ok={ok}"
    )
    if not ok:
        for e in schema_errors + readme_errors:
            print("  ERROR:", e)
        for f in live_failures:
            print(f"  DEAD LINK: {f['url']} (status={f['status']}, err={f['error']})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
