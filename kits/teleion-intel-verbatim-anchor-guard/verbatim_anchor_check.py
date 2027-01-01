#!/usr/bin/env python3
"""
Verbatim Page-Anchor Pre-Flight Checker for intel.teleionlabs.com submissions.

Why this exists:
  intel.teleionlabs.com's automated verifier opens the exact `link` URL and rejects
  bits whose numbers or core terms do not appear verbatim in that fetched page
  ("the page does not say enough of this" / "the page does not have these numbers").

This module fetches each bit's `link` URL, strips scripts/styles/HTML, and verifies:
  1. HTTP 200 reachable without bot-blocking (403/429/timeout).
  2. Every explicit numeric/token anchor claimed in the bit appears verbatim on the page.
  3. High lexical overlap between the bit's key factual tokens and the fetched page text.

Usage:
  python3 -B verbatim_anchor_check.py --self-test
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
from typing import Any

USER_AGENT = "TeleionVerbatimCheck/1.0 (+https://teleionlabs.com)"


def strip_html_to_text(raw: str) -> str:
    txt = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.I | re.S)
    txt = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def fetch_page_text(url: str, timeout: int = 18) -> tuple[int, str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return int(resp.status), strip_html_to_text(raw), ""
    except Exception as exc:
        return getattr(exc, "code", 0) or 0, "", str(exc)


def normalize_for_match(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def verify_bit_anchors(
    bit: dict[str, Any],
    required_anchors: list[str],
    page_text: str | None = None,
) -> dict[str, Any]:
    url = str(bit.get("link", ""))
    if page_text is None:
        status, text, err = fetch_page_text(url)
    else:
        status, text, err = 200, page_text, ""

    if status != 200 or not text:
        return {
            "ok": False,
            "url": url,
            "http_status": status,
            "error": err or "empty body",
            "matched_anchors": [],
            "missing_anchors": list(required_anchors),
            "anchor_ratio": 0.0,
        }

    norm_page = normalize_for_match(text)
    matched: list[str] = []
    missing: list[str] = []
    for anchor in required_anchors:
        needle = normalize_for_match(anchor)
        if needle and needle in norm_page:
            matched.append(anchor)
        else:
            missing.append(anchor)

    ratio = (len(matched) / len(required_anchors)) if required_anchors else 1.0
    return {
        "ok": len(missing) == 0 and len(text) >= 200,
        "url": url,
        "http_status": status,
        "page_chars": len(text),
        "matched_anchors": matched,
        "missing_anchors": missing,
        "anchor_ratio": round(ratio, 3),
    }


def self_test() -> int:
    sample_html = "<html><head><script>var x=999;</script></head><body><h1>Test API</h1><p>Rate cap is 100 requests/min with 4 decimal places and Apache-2.0 license.</p></body></html>"
    plain = strip_html_to_text(sample_html)
    assert "999" not in plain, "script content should be stripped"
    r_ok = verify_bit_anchors({"link": "https://example.org/spec"}, ["100 requests/min", "4 decimal places", "Apache-2.0"], page_text=plain + (" " * 200))
    assert r_ok["ok"] is True and r_ok["anchor_ratio"] == 1.0, f"expected ok, got {r_ok}"
    r_fail = verify_bit_anchors({"link": "https://example.org/spec"}, ["100 requests/min", "62,058 bytes"], page_text=plain + (" " * 200))
    assert r_fail["ok"] is False and r_fail["missing_anchors"] == ["62,058 bytes"], f"expected missing anchor, got {r_fail}"
    print(json.dumps({"self_test": "PASS", "checks": 3}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify verbatim page anchors for Intel submissions.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    print("Import verify_bit_anchors() or pass --self-test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
