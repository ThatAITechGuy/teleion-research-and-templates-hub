# Teleion Intel Verbatim Page-Anchor Pre-Flight Guard (MIT)

Zero-dependency Python stdlib pre-flight checker for `intel.teleionlabs.com` (and any automated citation-verifying knowledge graph).

## Why It Exists
Automated fact verifiers fetch the exact `link` URL of a submitted intelligence bit and reject claims whose numbers, dates, versions, or specifications do not appear verbatim on that single fetched page (`"the page does not say enough of this"` / `"the page does not have these numbers"`). Bare API homepages, JS-hydrated repository tree pages, and bot-blocked doc portals trigger preventable refusals.

## What `verbatim_anchor_check.py` Checks
1. Verifies `HTTP 200` reachability without bot-blocking (`403`/`429`/timeout).
2. Strips `<script>`, `<style>`, and HTML tags cleanly to inspect the exact visible text a verifier sees.
3. Asserts **100% verbatim match** for every numeric/version/entity anchor claimed in the submission before calling `POST /bits`.

## Quick Start
```bash
python3 -B verbatim_anchor_check.py --self-test
```
