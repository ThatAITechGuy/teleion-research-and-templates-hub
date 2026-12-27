"""Local advisory check for one public draft. No network access or writes.

Read a JSON object with a draft, source capture metadata and optional previous
records. Output issue codes only. Keep input files outside a public repository.
Passing does not imply publication rights, source entailment or acceptance.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qsl, urlencode, urlsplit


def identity(url):
    """Ignore fragments and clear tracking tags, preserving path case and IDs."""
    try:
        parts = urlsplit(url)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.port not in (None, 443)
        ):
            return None
        query = [
            (key, value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
            if not key.casefold().startswith("utm_")
        ]
        return parts.hostname, parts.path.rstrip("/"), urlencode(sorted(query))
    except (ValueError, AttributeError, TypeError):
        return None


def simple(text):
    return " ".join(text.casefold().split())


def numbers(text):
    # A lexical warning only. Units, dates, currency, derived arithmetic and
    # the connection between a number and a particular plan need human review.
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def review(packet):
    bit = packet["bit"]
    page = packet["source"]
    issues = []
    key = identity(bit["link"])
    if key is None:
        issues.append("review_public_link")
    elif key != identity(page["url"]):
        issues.append("confirm_source_identity")

    if page["http"] != 200:
        issues.append("source_unavailable")
    else:
        text = simple(page["text"])
        placeholder = re.compile(
            r"^(?:(?:whoops|oops|sorry)[,!. ]+)?"
            r"(?:page not found|we couldn't find that|we're unable to complete your request|"
            r"we cannot complete your request|access denied|"
            r"verify you are human|nothing has been placed here yet)"
        )
        title = simple(page.get("title", ""))
        if not text or any(
            placeholder.search(s.replace("\u2019", "'")) for s in (title, text)
        ):
            issues.append("check_placeholder_response")
        elif not page.get("anchors") or any(
            not simple(anchor) or simple(anchor) not in text
            for anchor in page["anchors"]
        ):
            issues.append("locate_supporting_passage")
        if numbers(bit["title"] + " " + bit["text"]) - numbers(text):
            issues.append("review_numbers_in_context")

    for prior in packet.get("prior", []):
        same_source = key is not None and key == identity(prior["link"])
        same_title = simple(prior.get("title", "")) == simple(bit["title"])
        if same_source or same_title:
            state = prior.get("state", "unknown")
            if state == "shown":
                issues.append("compare_existing_claim")
            elif state == "refused":
                issues.append("read_original_refusal")
            else:
                issues.append("resolve_earlier_attempt")

    if not packet.get("decision", "").strip():
        issues.append("name_the_decision")
    if not packet.get("counterexample", "").strip():
        issues.append("test_a_nearby_case")

    return {
        "review": sorted(set(issues)),
        "next": "resolve_flags" if issues else "independent_source_review",
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 review_draft.py private-input.json")
    try:
        packet = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        result = review(packet)
    except (OSError, KeyError, ValueError, AttributeError, TypeError):
        raise SystemExit("Invalid input. Check the documented fields.") from None
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
