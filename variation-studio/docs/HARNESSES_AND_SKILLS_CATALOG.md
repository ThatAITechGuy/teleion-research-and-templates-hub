# Teleion Harnesses & Reusable Agent Skills Catalog

Complete operational reference for every **deterministic verification / generation harness** and every **reusable AGY Agent Skill** across the [`@ThatAITechGuy`](https://github.com/ThatAITechGuy) ecosystem.

---

## Part 1 — Deterministic Harnesses (14 Production Harnesses)

### A. Content-to-Story Harnesses (`4` Pipelines)
**Repository:** [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab)

All four pipelines share a zero-dependency Python 3 core (`schema.py`, `provenance.py`, `hooks.py`, `storyboard.py`, `narration.py`, `exporter.py`) with SHA-256 input digesting, character-span source anchoring, zero-hallucination quote/metric checks, monotonic `.en.srt`/`.en.vtt` captions, 16:9 SVG storyboard plates, and a standalone interactive `storyboard.html` viewer.

| # | Harness ID | Accepted Inputs | Primary Structured Outputs | Verified Validation Fixture |
|---:|---|---|---|---|
| 1 | **`article-to-story`** | Web HTML, Markdown, plain text, or live URL | 3 hook variants (`contrarian_metric`, `curiosity_gap`, `visual_immersion`), narrative beat sheet, shot list JSON/CSV, timed narration + SFX cues, SRT/VTT, SVG plates, `storyboard.html` | NASA Earth Observatory *"Lake Mead Keeps Dropping"* |
| 2 | **`book-chapter-to-story`** | Plain text or Project Gutenberg `.txt` eBook (`--chapter N`) | Scene/character/dialogue extraction, computed tension curve, visual metaphors, voice & ambient audio map, 3 hooks, timed captions, `storyboard.html` | H.G. Wells *The Time Machine* (Chapter 1) |
| 3 | **`github-project-to-story`** | Local repo checkout, README, or GitHub API metadata JSON | `Problem -> Architecture -> Measured Benchmark -> Live Demo` StoryPackage, file-tree & code callouts, benchmark bar visuals, 3 hooks, `storyboard.html` | `teleion-generation` & `FastNoiseLite` |
| 4 | **`newspaper-to-story`** | Digitized newspaper OCR `.txt` or Chronicling America JSON | Separated masthead, headline, dateline, verified facts, direct archival quotes, dated broadcast lower-thirds, Ken Burns zoom-box plates, `storyboard.html` | Library of Congress *New-York Tribune* (Oct 23, 1909) |

**CLI Pattern:**
```bash
python3 story_cli.py article-to-story --input article.html --out ./bundle --source-url "https://example.org/article"
python3 story_cli.py book-chapter-to-story --input book.txt --chapter 1 --out ./bundle
python3 story_cli.py github-project-to-story --input ./my-repo --out ./bundle --source-url "https://github.com/ThatAITechGuy/teleion-variation-studio"
python3 story_cli.py newspaper-to-story --input broadsheet.json --out ./bundle
```

---

### B. Grokbot Verification Harnesses (`6` Harnesses · `36` Regression Tests)
**Repository:** [`teleion-grokbot-harness-lab`](https://github.com/ThatAITechGuy/teleion-grokbot-harness-lab)

All six harnesses run deterministically offline via `python3 -B verify.py` and can be safely forked for single-variable experimentation via `python3 -B fork.py <group> <trial_name>`.

| # | Harness Group | Purpose & What It Verifies | Key Measured Result |
|---:|---|---|---|
| 1 | **`swarm`** | Tests hazard-sampling breadth/depth (15 width×depth settings) against 17 single-control omission cases across 6 starting orders | Width `6` catches **`102/102`** omissions (vs `68/102` at width `4`) |
| 2 | **`operations`** | Simulates paused-account / silent-recovery scheduler probing, per-payer isolation, and deadline recovery | Per-payer hold saves all `4` ready jobs; 3-min probe recovers **`12/12`** jobs in `30` checks (vs `78`) |
| 3 | **`components`** | Recomputes agent-kit score thresholds, fixture coverage, and package retention across `2,039` archived packages | Identifies exact retention curves across `8` distinct input fixtures |
| 4 | **`civic`** | Replays `25` paired SQL aggregate queries on historical municipal snapshots to expose coverage & schema-change traps | Detects silent status-coverage collapse (`12,365 -> 0` records) |
| 5 | **`creative`** | Automated checks for compositing boundaries, caption monotonicity, camera motion continuity, layout, and parameter sweeps | `15` verified synthetic creative checks + `13` extensible proposals |
| 6 | **`guardrails`** | Side-by-side expected vs observed safety and fingerprint-matching regression harness (`40` synthetic pairs) | New fingerprint rule achieves **`14/14`** pair agreement (vs `6/14` baseline) |

---

### C. Org Brain Benchmark & Local Retrieval Harness
**Repository:** [`teleion-mac-ops-and-backup-kit`](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit)

- **Components:** `index_local_brain.py`, `intel_local.py`, `pii_firewall.py`, `dedup.py`, `test_loop.py`.
- **What It Benchmarks & Verifies:**
  - Incremental `(mtime_ns, size)` watermark indexing speed and zero-network Tier 1 local search latency.
  - Strict vault exclusion boundaries (never indexing encrypted profiles, credential stores, or private logs).
  - Hard PII firewall enforcement between Tier 1 (private local shelf) and Tier 2 (public `intel.teleionlabs.com` drafts).
  - Cross-workstream deduplication accuracy across `441` historical submissions.

```bash
python3 index_local_brain.py
python3 intel_local.py check ~/.teleion-local-brain
python3 test_loop.py
```

---

### D. ComfyUI & AUTOMATIC1111 Offline Deterministic Test Harness
**Repository:** [`teleion-media-and-comfy-workbench`](https://github.com/ThatAITechGuy/teleion-media-and-comfy-workbench)

- **Components:** `13` custom `Teleion` ComfyUI nodes, `6` editor workflows (`01-timing` through `06-img2img-sampler`), `6` API node maps, `1` A1111 contact-sheet script, and synthetic test-sheet harness.
- **What It Verifies:**
  - Exact frame retime boundary assignment (`30 fps -> 24 fps`, cut preservation at index `8 -> 7`).
  - Optical-flow noise transport single-admission invariants (preventing one-to-many noise smear).
  - Linear-light tangent-space normal downsampling + roughness spread compensation (`r^4` heuristic).
  - Linear-light exponential atmospheric fog (`exp(-extinction * distance)`) and `4n+1` bridge-strip framing (`56 + 1 = 57` frames).
  - Reproducible **`152` RGB-identical** offline preview captures with zero model downloads or external API calls.

---

### E. Sanitizer Gate & Offline Contributor Draft Review Harnesses (`2` Security/Quality Harnesses)
**Repository:** [`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub)

| Harness | Primary Script | What It Guarantees |
|---|---|---|
| **Strict Secret, PII & Size Sanitizer** | `sanitizer.py` (`test_sanitizer.py`, `21/21` tests) | Pure-stdlib read-only gate blocking API keys, PEM blocks, OAuth secrets, signed URLs, personal emails, private cloud drive URLs, outreach sheets, symlinks, forbidden DB/media files, oversized files, and hardcoded local home paths (`--strict-paths`). Never prints raw secret values (always masks previews). |
| **Offline Contributor Draft Reviewer** | `tools/contributor_review/review_draft.py` | Pre-flight schema, citation URL normalization (`utm_*` & fragment stripping), claim-to-passage grounding, and duplicate detection for `intel.teleionlabs.com` drafts before live `/bits/check` or submission. |

```bash
# Scan any repository tree before staging or publication
python3 sanitizer.py --strict-paths --max-mb 2 ./teleion-variation-studio

# Validate an Intel draft offline before live /bits/check
python3 tools/contributor_review/review_draft.py --draft ./staged/draft.json
```

---

## Part 2 — Reusable AGY Agent Skills (`8` Production Skills)

Every skill follows the standard `SKILL.md` + executable script contract so any compatible agent can discover, load, and invoke domain workflows reliably without ad-hoc prompting.

| # | Skill Name | Linked Repository | Trigger & Capabilities | Typical Command / Workflow |
|---:|---|---|---|---|
| 1 | **`article-to-story`** | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) | Converts web journalism, NASA/science essays, or Markdown articles into source-verified documentary StoryPackages (3 hooks, beats, shot list, SFX narration, SRT/VTT, SVG plates, HTML viewer). | `./scripts/run.sh --input article.html --out ./out --source-url "https://..."` |
| 2 | **`book-chapter-to-story`** | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) | Adapts fiction or nonfiction book chapters (including raw Project Gutenberg eBooks) into dramatic episode storyboards with tension curves, character/dialogue extraction, and ambient audio maps. | `./scripts/run.sh --input book.txt --chapter 1 --out ./out` |
| 3 | **`github-project-to-story`** | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) | Turns any open-source repository checkout or GitHub API JSON into a `Problem -> Architecture -> Measured Benchmark -> Live Demo` technical explainer storyboard with code callouts and benchmark visuals. | `./scripts/run.sh --input ./repo --out ./out --source-url "https://github.com/..."` |
| 4 | **`newspaper-to-story`** | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) | Converts historical broadsheets, OCR scans, or Chronicling America JSON into archival broadcast storyboards separating masthead, headline, dateline, verified facts, and Ken Burns zoom-boxes. | `./scripts/run.sh --input broadsheet.json --out ./out` |
| 5 | **`teleion-intel-contributor`** | [`teleion-mac-ops-and-backup-kit`](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit) | Researches, verifies, deduplicates, PII-firewalls, and stages/publishes public intelligence bits (`POST /bits`) and typed Graph Weaver edges (`POST /bits/add`: `newer_than`, `disagrees_with`, `alternative_to`, `built_on`, `same_as`, `looks_like`, `sounds_like`) while isolating the Tier 1 local Org Brain. | `python3 intel_loop.py --dry-run` *(explicit `--live` opt-in)* |
| 6 | **`github-teleion-publisher`** | [`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub) | Audits local workspaces, enforces strict secret/PII/size sanitization via `sanitizer.py`, stages curated public repositories, verifies open PR CI checks, and publishes `graph/items.jsonl` Intel feeds. | `python3 publish_all.py --dry-run --merge-open-prs --publish-intel` |
| 7 | **`neural-scene-look-vr`** | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) | Operates and extends Prism calibrated human-dance reconstruction, the 6-class Look Factory with UV-stable polygon brushing, DIBR VR180 Stereo 3D rendering, and Colab T4 GPU motion-weight training. | `python3 observatory/look/src/build_look.py` · `python3 observatory/vr/build_stereo.py` |
| 8 | **`phonk-multilayer-studio`** | [`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio) | Produces, mutates, and QAs 5-stem procedural phonk tracks (`-14 LUFS`), 60-minute continuous films, Fernwater v2 nature scenes, Full Race broadcast HUD/minimap videos, crisp JP/US license plates, and GLSL shader math presets. | `python3 phonk_layers/engine.py` · `python3 phonk_layers/mutate.py` |

---

## Part 3 — Composing Harnesses & Skills with `teleion-variation-studio`

Every recipe produced by [`engine/variation_engine.py`](../engine/variation_engine.py) or [`Open.html`](../Open.html) bridges all three creative lanes in one portable JSON contract:

1. **`visual_look` + `layer_stack`** → Drives `neural-scene-look-vr` (`look_prism.js` uniforms, 6 semantic masks, 3 elasticity modes, UV polygon overrides, VR180 depth accent, and arbitrary interposed sublayers).
2. **`audio_variation` + `audio_bindings`** → Drives `phonk-multilayer-studio` (`phonk_layers/engine.py` 5-stem DSP synthesis + stem-to-shader modulation curves).
3. **`story_harness`** → Selects which of the 4 Content-to-Story harnesses (`article-to-story`, `book-chapter-to-story`, `github-project-to-story`, `newspaper-to-story`) structures the narrative beat sheet, timed narration, and storyboard plates for that visual-audio aesthetic.
