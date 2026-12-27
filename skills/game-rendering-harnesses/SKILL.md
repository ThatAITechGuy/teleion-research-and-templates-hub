---
name: game-rendering-harnesses
description: >-
  Operate and extend the 11-Domain Video Game Rendering Lexicon (2,918 terms),
  239-cluster Semantic Synonym Engine, 7-Axis Composable Variation Matrix
  (UE5.5 Hyper-Real, Real-Video 35mm Cinema, 10 Lighting Rigs, 8 Noisy-BG &
  7 Noisy-FG Controls), Profile-Weighted Allowance Fidelity Critic, Trainable
  SIREN Neural Appearance MLP, and Live WebGL2 Workbench inside
  `<WORKSPACE>/teleion-game-rendering-lexicon/`. Use when generating
  hyper-real Unreal Engine, live-action real-video, or anti-robotic VTuber
  multi-layer rendering harnesses, prompts, shaders, or variations.
---

# High-Craft Multi-Layer Rendering Harnesses, Variation Matrix & Weighted Scoring Skill

- **Workspace:** `<WORKSPACE>/teleion-game-rendering-lexicon/`
- **Repository:** `https://github.com/ThatAITechGuy/teleion-game-rendering-lexicon`

## Core Modules

- `build_lexicon.py` / `search.py` / `Open.html` — 2,918 verified rendering terms across 11 domains (including Domain 11 VTuber/Anime digital humans).
- `engine/build_synonyms.py` & `engine/synonym_engine.py` — 239-cluster semantic synonym & multi-hop concept graph across 7 style tiers led by `unreal_engine_hyperreal` and `real_video_cinema`.
- `neural_engine/fidelity_critic.py` — 6-profile sample-weighted, allowance-aware 7-dimension critic (`PLATINUM_CRAFT` / `GOLD_PASS` / `SILVER_ALLOWED_WITHIN_TOLERANCE` / hard anti-slop rejection).
- `neural_engine/adaptive_controller.py` & `neural_engine/neural_field_mlp.py` — Online SIREN surrogate MLP with stochastic sample-weight lenses, hot-insertable residual sublayers, GLSL export, and PyTorch Colab export.
- `harnesses/scope_harnesses.py`, `harnesses/scene_composition_lighting.py`, `harnesses/variation_matrix.py` — 11 insertable-layer harnesses, cross-scope composition, 10 lighting rigs x 8 BG noise controls x 7 FG noise controls, and 7-axis composable variation matrix + JSON recipe runner.
- `prompts/prompt_studio.py` & `Workbench.html` — 7-engine prompt studio, 11 executable procedure books (`procedures/procedure_01..11.md`), 52-variation showcase catalog (`variations/`), and live WebGL2 shader/lighting/scoring workbench.

## Verification Command

```bash
cd "$HOME/projects/game-rendering-lexicon" && PYTHONPATH=. python3 tests/test_suite.py
```
