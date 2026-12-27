# OmniLayer Look Studio (Multi-Layer Visual Restyling Engine)

> Sanitized public release inside `ThatAITechGuy/teleion-research-and-templates-hub/omnilayer-look-studio/`.

Modular multi-layer 2D/3D video & image look restyling engine with **25 curated JSON production look presets**, fidelity-guarded color/material swaps, temporal preset morphing, AI VTuber commentary tooling, and a Google Colab GPU SAM-2 pilot template.

## Included Modules

- `engine/omnilayer.py` — Multi-pass look engine (`lips`, `background`, `cel_style`, `aura`, `rain`, `sparks`, `grade`, `audio_sync`) with optical-flow fidelity preservation.
- `engine/variant_factory.py` — Batch variation generator & preset parameter sweep engine.
- `engine/vtuber_studio.py` — Anti-robotic VTuber & avatar commentary pipeline.
- `presets/` — **25 production JSON presets** (`01_emerald_silk_violet_hair_pro.json` through `25_wildlife_national_geo_hdr_universal.json`) plus `presets/components/library.json`.
- `colab/run_colab_gpu_sam2_pilot.py` — Credential-free Google Colab T4/L4 GPU SAM-2 segmentation pilot script.

## Quickstart

```bash
# Inspect all 25 curated JSON look presets
ls presets/

# Run with local Python environment
python3 engine/omnilayer.py --help
python3 engine/variant_factory.py --help
```

Pairs directly with the interactive offline WebGL2 **24-Preset × 11-Axis Look Variations Playground** in [`../variation-factory/Look-Variations-Playground.html`](../variation-factory/Look-Variations-Playground.html).
