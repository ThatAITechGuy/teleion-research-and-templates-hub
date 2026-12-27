# Hosted Teleion Org Brain Head-to-Head Benchmark Harness

Runnable, zero-dependency Python 3 harness evaluating **Teleion Org Brain** head-to-head against local `files+scripts` baselines across all three Codex S04 blind evaluation suites:

1. **Suite 1 — 24-Decision 2-Shift Handoff** (`48` total decisions: `Property`, `Service`, `Software` × 8 cases × 2 shifts)
   - Packets: `/Users/taylor/Downloads/Teleion-Intel-Pilot-2026-12-25/Intel/Marketplaces/Expansion/Fit/Handoff/Packets/`
   - Verified local baseline: `24/24` strict on Shift 1 and `24/24` strict on Shift 2 across all 3 arms (`files`, `index`, `links`), `0` wrong releases.
2. **Suite 2 — 10-Case Acceptance Scorecard (`T01–T10`)**
   - Source: `/Users/taylor/Downloads/Teleion-Market-Strategy-2026-12-27/outputs/teleion-strategy-20261227/Teleion market decisions.xlsx` (`Trial key` + `Decision`)
   - Acceptance bar: **`>= 9/10` supported**, **`0` critical errors**, **`0` lost passes** (regressions), AND (**`>= +1` extra correct decision** OR **`>= 20%` time savings**).
3. **Suite 3 — 1,584-Prompt Blind Variation Challenge (`Challenge.zip`)**
   - Source: `/Users/taylor/Downloads/Teleion-Variation-Lab-2026-12-27/Challenge.zip` (`1,584` structured + `28` reading cases)
   - Verified local baselines:
     - 10-layer deterministic policy reference: **`1,584 / 1,584` (`100.0%`)**, `0` unsupported uses.
     - Naive "newest record" baseline: fails heavily (demonstrating why role/approval/freshness/conflict checks are mandatory).

## Commands

```bash
# 1. Verify harness + all scorers end-to-end (runs all 1,584 cases + 48 handoff decisions + 10-case bar tests)
python3 /Users/taylor/Crash-Session-Recovery-2026-12-27/06_EXECUTION_OUTPUTS/org_brain_benchmark/test_harness.py

# 2. Run full local baseline scorecard & save JSON
python3 /Users/taylor/Crash-Session-Recovery-2026-12-27/06_EXECUTION_OUTPUTS/org_brain_benchmark/run_benchmark.py \
  --out /Users/taylor/Crash-Session-Recovery-2026-12-27/06_EXECUTION_OUTPUTS/org_brain_benchmark/baseline_results.json

# 3. Run LIVE Hosted Teleion Org Brain head-to-head (REST or MCP JSON-RPC)
python3 /Users/taylor/Crash-Session-Recovery-2026-12-27/06_EXECUTION_OUTPUTS/org_brain_benchmark/run_benchmark.py \
  --org-brain-url "https://app.teleionlabs.com/mcp/v1" \
  --api-key "$TELEION_API_KEY" \
  --protocol mcp \
  --limit 100 \
  --out /Users/taylor/Crash-Session-Recovery-2026-12-27/06_EXECUTION_OUTPUTS/org_brain_benchmark/hosted_results.json
```
