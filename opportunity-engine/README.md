# Teleion Opportunity × Situation × Use-Case Engine

Pure Python 3 standard-library strategic ideation engine, BM25 situation matcher, interactive offline strategy studio (`Open.html`), and executive playbook grounded in verified `ThatAITechGuy` repositories, `3,341 CU` Colab GPU reserves, pre-Feb-1-2027 YouTube YPP windows, live `intel.teleionlabs.com` gaps, and Q1 2027 deadlines.

## Deliverables

| File | Description |
|---|---|
| [`data/opportunities_54.json`](data/opportunities_54.json) | 54 scored Opportunity × Situation × Use-Case cards spanning 8 strategic arenas (`6–8` cards each), complete with reusable repos, Teleion Intel synergies, antipatterns to dodge, and runnable first-hour actions |
| [`engine/opportunity_engine.py`](engine/opportunity_engine.py) | Pure-stdlib CLI & Python engine: transparent scoring audit (`--validate`), ranked execution queue (`--top 15`), BM25 + domain-synonym Situation Matcher (`--situation "..."`), Arena/Hours/Deadline filters, and automatic Markdown playbook exporter (`--export-markdown`) |
| [`Open.html`](Open.html) | Zero-dependency offline interactive Strategy Studio with live Situation Matcher, Arena/Urgency/Leverage/Hours filters, interactive Impact-vs-Speed 2×2 SVG Quadrant Scatter chart, and 1-click JSON/Markdown copy |
| [`docs/OPPORTUNITY_PLAYBOOK.md`](docs/OPPORTUNITY_PLAYBOOK.md) | Auto-generated executive Markdown playbook covering urgent Dec 31 -> Feb 1 deadlines, Top-15 execution queue, 8-arena portfolio summary, and all 54 cards |
| [`docs/TELEION_LABS_PRODUCT_AND_GROWTH_IDEAS.md`](docs/TELEION_LABS_PRODUCT_AND_GROWTH_IDEAS.md) | Executive ideation memo for `intel.teleionlabs.com` + `$49/company/mo` Org Brain + `ThatAITechGuy` open-source distribution flywheel (12 product/growth mechanisms, feedback synthesis, 30-day roadmap) |
| [`tests/test_opportunity_engine.py`](tests/test_opportunity_engine.py) | Unit test suite covering schema/formula integrity, 6 real situation-matching scenarios, Markdown export parity, `Open.html` structure/JS verification, and strict zero-PII/zero-local-path sanitization |

## Quick Start

```bash
# 1. Validate all 54 cards and scoring formulas
python3 engine/opportunity_engine.py --validate

# 2. Print Top-15 prioritized execution queue
python3 engine/opportunity_engine.py --top 15

# 3. Match ANY live situation to top opportunities, reusable assets & first-hour commands
python3 engine/opportunity_engine.py --situation "beat Feb 1 2027 YouTube YPP doubling with 1-hour ambient cinema"
python3 engine/opportunity_engine.py --situation "Qdrant 4-week inactivity delete and Zilliz vector DB limits"
python3 engine/opportunity_engine.py --situation "Dec 31 CA Auto Bank Drivalia mobility computer vision PoC"

# 4. Filter urgent deadlines or fast <= 4h quick wins
python3 engine/opportunity_engine.py --deadline-urgent
python3 engine/opportunity_engine.py --max-hours 4 --top 10

# 5. Regenerate the executive Markdown playbook from JSON
python3 engine/opportunity_engine.py --export-markdown docs/OPPORTUNITY_PLAYBOOK.md

# 6. Open the zero-dependency interactive Strategy Studio
open Open.html

# 7. Run all unit tests + strict sanitizer gate
python3 -m unittest discover -s tests -v
```

## Security & Sanitization Guarantee

Verified with strict local-path, secret, and PII scanning (`0` findings):
- Zero API keys, OAuth tokens, PEM blocks, or signed URLs
- Zero personal emails or private Google Drive links
- Zero hardcoded user home paths
