"""Teleion Universal Layer-Between-Layer & Composable Variation Engine."""

from __future__ import annotations

import importlib
from typing import Any

__all__ = [
    "SEMANTIC_CLASSES",
    "ELASTICITY_MODELS",
    "PHONK_STEMS",
    "STORY_HARNESSES",
    "LAYER_KINDS",
    "AudioReactiveBinding",
    "UVPolygonOverride",
    "LayerNode",
    "LayerStack",
    "VariationRecipe",
    "load_visual_looks",
    "load_audio_variations",
    "build_default_layer_stack",
    "compose_recipe",
    "mutate_recipe",
    "bind_audio_reactive",
    "bind_uv_polygon_override",
    "export_recipe_json",
    "import_recipe_json",
    "recipe_combinatorics_summary",
]


def __getattr__(name: str) -> Any:
    if name in __all__:
        mod = importlib.import_module(".variation_engine", __name__)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
