# Harnesses, CLI Tools & Portable Agent Skills Catalog

This catalog documents every runnable CLI harness across the 12 public **Teleion / ThatAITechGuy** repositories and all **10 portable Agent Skills** bundled inside [`skills/`](../skills/).

---

## 1. Installing the Bundled Agent Skills

All skills under [`skills/`](../skills/) follow the standard `SKILL.md` YAML frontmatter specification (`name`, `description`) with zero hardcoded home paths, zero secrets, and zero external dependencies.

### One-Command Installer

```bash
# Default: Antigravity global skills directory ($HOME/.gemini/config/skills)
./skills/install_skills.sh

# Codex skills directory ($HOME/.codex/skills)
./skills/install_skills.sh --codex

# Claude skills directory ($HOME/.claude/skills)
./skills/install_skills.sh --claude

# Any custom directory
./skills/install_skills.sh --target "$HOME/my-agent-skills"
```

### Environment Variables (Portable Path Overrides)

| Variable | Purpose | Default Fallback |
|---|---|---|
| `TELEION_STORY_CLI` | Path to `story_cli.py` for the 4 Content-to-Story wrapper scripts | `$HOME/projects/teleion-public-data-and-story-lab/story-harnesses/story_cli.py` (or `$HOME/projects/story-harnesses/story_cli.py`) |
| `NEURAL_SCENE_LAB` | Path to local `teleion-neural-scene-lab` checkout | `$HOME/Neural-Scene-Lab` |
| `TELEION_SANITIZER_PATH` | Optional explicit path to `sanitizer.py` for `verify_showcase.py` | Sibling `../github-teleion-publisher/sanitizer.py` or `$HOME/projects/github-teleion-publisher/sanitizer.py` |

---

## 2. Complete Agent Skills Matrix (`skills/`)

| # | Skill Name | Trigger / Use Case | Bundled Files | Backing Repository |
|---:|---|---|---|---|
| 1 | **`article-to-story`** | Convert web articles, NASA/science essays, or Markdown into source-verified documentary StoryPackages | [`SKILL.md`](../skills/article-to-story/SKILL.md), [`scripts/run.sh`](../skills/article-to-story/scripts/run.sh) | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 2 | **`book-chapter-to-story`** | Adapt plain-text or Project Gutenberg book chapters into scene/cast/tension episode storyboards | [`SKILL.md`](../skills/book-chapter-to-story/SKILL.md), [`scripts/run.sh`](../skills/book-chapter-to-story/scripts/run.sh) | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 3 | **`newspaper-to-story`** | Convert historical OCR or Library of Congress Chronicling America broadsheets into Ken Burns archival storyboards | [`SKILL.md`](../skills/newspaper-to-story/SKILL.md), [`scripts/run.sh`](../skills/newspaper-to-story/scripts/run.sh) | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 4 | **`github-project-to-story`** | Turn local repo checkouts or GitHub JSON into Problem -> Architecture -> Benchmark -> Demo explainers | [`SKILL.md`](../skills/github-project-to-story/SKILL.md), [`scripts/run.sh`](../skills/github-project-to-story/scripts/run.sh) | [`teleion-public-data-and-story-lab`](https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab) |
| 5 | **`github-teleion-publisher`** | Audit, sanitize, stage, and publish curated public repos, open PRs, and `graph/items.jsonl` feeds | [`SKILL.md`](../skills/github-teleion-publisher/SKILL.md) | [`teleion-research-and-templates-hub`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub) |
| 6 | **`neural-scene-look-vr`** | Operate Prism calibrated reconstruction, 10-Look / 12-Variation Factory (5,047 cached masks), DIBR VR Stereo & Colab T4 GPU | [`SKILL.md`](../skills/neural-scene-look-vr/SKILL.md) | [`teleion-neural-scene-lab`](https://github.com/ThatAITechGuy/teleion-neural-scene-lab) |
| 7 | **`phonk-multilayer-studio`** | Produce 5-stem phonk audio, 60-min films, Fernwater 2.0, Full Race broadcast HUDs, JP/EU/US plates & 112-entry Shader Bible | [`SKILL.md`](../skills/phonk-multilayer-studio/SKILL.md) | [`teleion-phonk-cinema-studio`](https://github.com/ThatAITechGuy/teleion-phonk-cinema-studio) |
| 8 | **`teleion-intel-contributor`** | Run the dual-tier privacy-firewalled Intel loop, 3-source dedup, `POST /bits/check`, and Graph Weaver typed edges | [`SKILL.md`](../skills/teleion-intel-contributor/SKILL.md) | [`teleion-mac-ops-and-backup-kit`](https://github.com/ThatAITechGuy/teleion-mac-ops-and-backup-kit) |
| 9 | **`game-rendering-harnesses`** | Operate the 2,918-term rendering lexicon, 239 synonym clusters, 7-axis variation matrix, fidelity critic & SIREN MLP workbench | [`SKILL.md`](../skills/game-rendering-harnesses/SKILL.md) | [`teleion-game-rendering-lexicon`](https://github.com/ThatAITechGuy/teleion-game-rendering-lexicon) |
| 10 | **`universal-variation-factory`** | Generate combinatorial visual looks, 12-biome alternate-physics worlds, 12-genre audio variations, 6-profile story transforms & scaffold custom harnesses | [`SKILL.md`](../skills/universal-variation-factory/SKILL.md) | [`teleion-variation-factory`](https://github.com/ThatAITechGuy/teleion-research-and-templates-hub/tree/main/variation-factory) |

---

## 3. Runnable CLI Harnesses Across the 12 Public Repositories

### 3.1 Content-to-Story & Variation Harnesses

| Harness / CLI | Command Pattern | Verified Outputs |
|---|---|---|
| **Content-to-Story CLI** | `python3 story_cli.py <article\|book-chapter\|newspaper\|github-project>-to-story --input <src> --out <dir>` | `story.json`, `provenance.json` (`all_passed: true`), `hooks.md`, `beat-sheet.md`, `narration.md`, `shot-list.{json,csv}`, `captions.en.{srt,vtt}`, `frames/shot-*.svg`, `storyboard.html` |
| **Variation Factory & Custom Harness Scaffolder** | `python3 scaffold_harness.py --name <domain> --dry-run` | Deterministic JSON preset packs across 24 visual looks, 12 biomes, 12 audio genres, 6 story profiles, plus scaffolded Python harness + `SKILL.md` |
| **OmniLayer Multi-Pass Look Restyler** | `python3 omnilayer.py --preset <preset.json> --input <media>` | Deterministic multi-pass color/material grading across 8+ curated production presets |

### 3.2 3D, Neural Rendering & Cinema Harnesses

| Harness / CLI | Command Pattern | Verified Outputs |
|---|---|---|
| **Prism Look & 12-Variation Builders** | `python3 observatory/look/src/build_look.py && python3 observatory/look/build_variations_studio.py` | Interactive `Open.html`, `Comparison-Grid.html`, `Variations_Studio.html` reusing `5,047` cached segmentation masks |
| **DIBR VR Stereo Builder** | `python3 observatory/vr/build_stereo.py && python3 observatory/vr/src/build_vr.py` | `Prism-Stereo-SBS.mp4` (`1280x1080` Full-SBS), `proof/stereo_proof.json`, WebXR `Open.html` |
| **Colab T4 Weight Verifier** | `python3 observatory/gpu/src/verify_colab_artifact.py` | SHA-256 verification and blind-frame evaluation of harvested `.npz` blend weights |
| **Phonk 5-Stem Mutator & Shader Bible** | `python3 phonk_layers/mutate.py && python3 graphics-bible/verify_bible.py` | 5 separated WAV stems + `mutation_report.json` + verified 112-entry Shader Math Bible |
| **Fernwater 2.0, License Plates & Full Race Proofs** | `python3 cinema/continuous/verify_plates.py && python3 cinema/continuous/proof_fernwater_v2.py && python3 racing/render_race_proof.py` | Fast 30-180s proof clips & plate close-ups before committing to 1-hour cinema exports |
| **Game Rendering Lexicon & Variation Matrix Suite** | `PYTHONPATH=. python3 tests/test_suite.py` | Validates 2,918 lexicon entries, 239 synonym clusters, 7-axis matrix, 6-profile critic & SIREN MLP |

### 3.3 Verification, Publishing & Ops Harnesses

| Harness / CLI | Command Pattern | Verified Outputs |
|---|---|---|
| **Grokbot 6-Family Verification Harnesses** | `python3 -m unittest discover -s tests -v` | 36 regression checks across mutation swarm missing-control detection (`102/102`), scheduler recovery, civic SQL, creative layout, guardrails & kit scoring |
| **Burn Tokens For Good Execution Gate** | `python3 -m unittest discover -s tests -v` | Validates deterministic `execution_gate.py`, `failure_model.py`, and bounded Kubernetes CronJob templates |
| **Offline Contributor Draft Reviewer** | `python3 review_draft.py <packet.json>` | Pure offline JSON issue-code check (`review: []`, `next: "independent_source_review"`) |
| **Secret/PII Sanitizer & Publisher** | `python3 sanitizer.py <dir> --strict-paths --max-mb 1.8` / `python3 publish_all.py --dry-run` | Zero-mutation security audit (`0 BLOCK violations`), dry-run staging report, `graph/items.jsonl` integrity validation |
| **Dual-Tier Local MCP Org Brain & Intel Loop** | `python3 intel_local.py` (Tier 1 stdio MCP) / `python3 intel_loop.py --cycle 2 --dry-run` (Tier 2) | Private local JSONL retrieval isolated from public `POST /bits/check` & Graph Weaver staging |
| **Showcase Integrity Gate (This Repo)** | `python3 verify_showcase.py` | Runs `sanitizer.py` + `graph/items.jsonl` schema/checksum audit + HTML/Markdown link verification + skill validation |

---

## 4. Verification Checklist Before Publishing Any Harness or Skill

1. **Sanitize Paths:** Confirm zero hardcoded user home directories (use `$HOME`, `<WORKSPACE>`, or env vars).
2. **Prove Determinism:** Run unit/fixture tests offline and verify SHA-256 digests or exact provenance anchors.
3. **Cap File Sizes:** Keep all committed repo assets strictly below `1.8 MiB` (archive multi-GB renders via copy-only `rclone copyto --checksum`).
4. **Run the Gate:** Confirm `python3 verify_showcase.py` exits `0` with `0` sanitizer violations.
