#!/usr/bin/env python3
"""Universal Layer-Between-Layer & 24-Look Composable Variation Engine.

Pure Python 3 standard library. Mirrors production parameter schemas from:
- Neural-Scene-Lab (RADICAL_LAYERED_ARCHITECTURE.md & observatory/look/src/look_prism.js)
- Phonk Studio (phonk_layers/engine.py)
- Content-to-Story Harnesses (article, book-chapter, github-project, newspaper)

Supports arbitrary Layer-Between-Layer (LBL) sublayer interposition without
breaking quadtree topology, semantic channel isolation, UV-stable polygon
overrides, 5-stem audio-reactive bindings, and deterministic seeded recipe
mutation.
"""

from __future__ import annotations

import argparse
import copy
import dataclasses
import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

STUDIO_ROOT = Path(__file__).resolve().parents[1]
PRESETS_DIR = STUDIO_ROOT / "presets"
VISUAL_PRESETS_PATH = PRESETS_DIR / "visual_looks_24.json"
AUDIO_PRESETS_PATH = PRESETS_DIR / "audio_variations_12.json"

# Exact production constants aligned with Neural-Scene-Lab & Phonk Studio
SEMANTIC_CLASSES: Tuple[str, ...] = (
    "hair",
    "face",
    "body",
    "clothing",
    "other",
    "background",
)

# 3x2 MediaPipe multiclass segmentation atlas coordinates in look_prism.js
SEMANTIC_ATLAS_TILES: Dict[str, Tuple[int, int]] = {
    "hair": (0, 0),
    "body": (1, 0),
    "face": (2, 0),
    "clothing": (0, 1),
    "other": (1, 1),
    "background": (2, 1),
}

ELASTICITY_MODELS: Tuple[str, ...] = (
    "kinematic",
    "spring",
    "learned_lag",
)

ELASTICITY_PHYS_MODE: Dict[str, int] = {
    "kinematic": 0,
    "spring": 1,
    "learned_lag": 2,
}

PHONK_STEMS: Tuple[str, ...] = (
    "808_sub",
    "cowbell_lead",
    "drums",
    "vocal_chop",
    "fx_glue",
)

STORY_HARNESSES: Tuple[str, ...] = (
    "article-to-story",
    "book-chapter-to-story",
    "github-project-to-story",
    "newspaper-to-story",
)

STORY_HARNESS_METADATA: Dict[str, Dict[str, Any]] = {
    "article-to-story": {
        "title": "Article-to-Story Documentary",
        "structure": "Hook -> Verified Facts -> Visual Evidence -> Takeaway",
        "outputs": [
            "story_package.json",
            "hooks.json",
            "beats.json",
            "shot_list.csv",
            "narration_sfx.md",
            "captions.en.srt",
            "captions.en.vtt",
            "storyboard.html",
        ],
    },
    "book-chapter-to-story": {
        "title": "Book-Chapter-to-Story Dramatic Episode",
        "structure": "Scene Extraction -> Character & Dialogue -> Tension Curve -> Visual Metaphors",
        "outputs": [
            "story_package.json",
            "tension_curve.json",
            "audio_map.json",
            "shot_list.csv",
            "narration_sfx.md",
            "captions.en.srt",
            "storyboard.html",
        ],
    },
    "github-project-to-story": {
        "title": "GitHub-Project-to-Story Technical Explainer",
        "structure": "Problem -> Architecture -> Measured Benchmark -> Live Demo",
        "outputs": [
            "story_package.json",
            "file_tree_callouts.json",
            "benchmark_bars.svg",
            "shot_list.csv",
            "narration_sfx.md",
            "captions.en.srt",
            "storyboard.html",
        ],
    },
    "newspaper-to-story": {
        "title": "Newspaper-to-Story Archival Broadcast",
        "structure": "Masthead & Dateline -> Verified Quotes -> Ken Burns Zoom Boxes -> Lower-Thirds",
        "outputs": [
            "story_package.json",
            "archival_quotes.json",
            "ken_burns_boxes.json",
            "shot_list.csv",
            "narration_sfx.md",
            "captions.en.srt",
            "storyboard.html",
        ],
    },
}

LAYER_KINDS: Tuple[str, ...] = (
    "plate",
    "physics",
    "semantic_grade",
    "neural_material",
    "uv_brush",
    "post_fx",
    "audio_reactive",
    "stereo_vr",
    "story_overlay",
    "custom",
)

BLEND_MODES: Tuple[str, ...] = (
    "normal",
    "add",
    "screen",
    "multiply",
    "overlay",
    "soft_light",
    "replace",
)

AUDIO_CURVES: Tuple[str, ...] = (
    "linear",
    "exp",
    "smooth",
    "punch",
)


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value)))


def _round_float(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _validate_semantic_masks(masks: Iterable[str]) -> Tuple[str, ...]:
    cleaned: List[str] = []
    for m in masks:
        if m not in SEMANTIC_CLASSES:
            raise ValueError(
                f"Invalid semantic class '{m}'. Expected subset of {SEMANTIC_CLASSES}."
            )
        if m not in cleaned:
            cleaned.append(m)
    return tuple(cleaned)


def _triangle_area_2d(tri: Sequence[Sequence[float]]) -> float:
    (u0, v0), (u1, v1), (u2, v2) = tri[0], tri[1], tri[2]
    return abs((u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)) * 0.5


@dataclasses.dataclass
class AudioReactiveBinding:
    """Routes one of the 5 Phonk stems to any visual/layer parameter."""

    stem: str
    target_param: str
    gain: float
    layer_id: Optional[str] = None
    curve: str = "linear"
    threshold: float = 0.0
    clamp_min: float = -2.0
    clamp_max: float = 2.0

    def __post_init__(self) -> None:
        if self.stem not in PHONK_STEMS:
            raise ValueError(f"Unknown Phonk stem '{self.stem}'. Must be one of {PHONK_STEMS}.")
        if not self.target_param or not isinstance(self.target_param, str):
            raise ValueError("target_param must be a non-empty string.")
        if self.curve not in AUDIO_CURVES:
            raise ValueError(f"Invalid audio curve '{self.curve}'. Must be one of {AUDIO_CURVES}.")
        if self.clamp_min > self.clamp_max:
            raise ValueError("clamp_min must be <= clamp_max.")
        self.gain = float(self.gain)
        self.threshold = _clamp(self.threshold, 0.0, 1.0)
        self.clamp_min = float(self.clamp_min)
        self.clamp_max = float(self.clamp_max)

    def evaluate(self, stem_level: float) -> float:
        """Compute modulation delta for a normalized stem energy in [0, 1]."""
        x = _clamp(stem_level, 0.0, 1.0)
        if x <= self.threshold:
            return 0.0
        norm = (x - self.threshold) / max(1e-6, 1.0 - self.threshold)
        if self.curve == "exp":
            shaped = norm ** 1.85
        elif self.curve == "smooth":
            shaped = norm * norm * (3.0 - 2.0 * norm)
        elif self.curve == "punch":
            shaped = math.sqrt(norm)
        else:
            shaped = norm
        return _clamp(shaped * self.gain, self.clamp_min, self.clamp_max)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stem": self.stem,
            "target_param": self.target_param,
            "gain": _round_float(self.gain),
            "layer_id": self.layer_id,
            "curve": self.curve,
            "threshold": _round_float(self.threshold),
            "clamp_min": _round_float(self.clamp_min),
            "clamp_max": _round_float(self.clamp_max),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioReactiveBinding":
        return cls(
            stem=data["stem"],
            target_param=data["target_param"],
            gain=float(data["gain"]),
            layer_id=data.get("layer_id"),
            curve=data.get("curve", "linear"),
            threshold=float(data.get("threshold", 0.0)),
            clamp_min=float(data.get("clamp_min", -2.0)),
            clamp_max=float(data.get("clamp_max", 2.0)),
        )


@dataclasses.dataclass
class UVPolygonOverride:
    """Quadtree-stable normalized UV polygon override matching look_prism.js brush strokes."""

    uv_tri: List[List[float]]
    overrides: Dict[str, Any]
    stroke_id: str = "uv_override_00"
    semantic_guard: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.uv_tri, (list, tuple)) or len(self.uv_tri) < 3:
            raise ValueError("uv_tri must contain at least 3 [u, v] coordinate pairs.")
        normalized: List[List[float]] = []
        for pt in self.uv_tri:
            if not isinstance(pt, (list, tuple)) or len(pt) != 2:
                raise ValueError(f"Invalid UV vertex '{pt}'; expected [u, v].")
            u, v = float(pt[0]), float(pt[1])
            if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
                raise ValueError(f"UV coordinates [{u}, {v}] must stay inside [0.0, 1.0]^2.")
            normalized.append([_round_float(u, 6), _round_float(v, 6)])
        if _triangle_area_2d(normalized[:3]) <= 1e-10:
            raise ValueError("uv_tri must be non-degenerate (area > 0).")
        self.uv_tri = normalized
        if not isinstance(self.overrides, dict) or not self.overrides:
            raise ValueError("overrides must be a non-empty dict.")
        if self.semantic_guard is not None and self.semantic_guard not in SEMANTIC_CLASSES:
            raise ValueError(
                f"Invalid semantic_guard '{self.semantic_guard}'. Expected one of {SEMANTIC_CLASSES}."
            )
        self.overrides = copy.deepcopy(self.overrides)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stroke_id": self.stroke_id,
            "uv_tri": copy.deepcopy(self.uv_tri),
            "overrides": copy.deepcopy(self.overrides),
            "semantic_guard": self.semantic_guard,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UVPolygonOverride":
        return cls(
            uv_tri=data["uv_tri"],
            overrides=data["overrides"],
            stroke_id=data.get("stroke_id", "uv_override_00"),
            semantic_guard=data.get("semantic_guard"),
        )


@dataclasses.dataclass
class LayerNode:
    """Single composable node in a Layer-Between-Layer (LBL) scene graph."""

    id: str
    name: str
    kind: str = "custom"
    semantic_masks: Tuple[str, ...] = SEMANTIC_CLASSES
    elasticity_model: str = "spring"
    enabled: bool = True
    opacity: float = 1.0
    blend_mode: str = "normal"
    params: Dict[str, Any] = dataclasses.field(default_factory=dict)
    audio_bindings: List[AudioReactiveBinding] = dataclasses.field(default_factory=list)
    uv_overrides: List[UVPolygonOverride] = dataclasses.field(default_factory=list)
    metadata: Dict[str, Any] = dataclasses.field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id or not isinstance(self.id, str):
            raise ValueError("LayerNode.id must be a non-empty string.")
        if not self.name or not isinstance(self.name, str):
            raise ValueError("LayerNode.name must be a non-empty string.")
        if self.kind not in LAYER_KINDS:
            raise ValueError(f"Unknown LayerNode.kind '{self.kind}'. Must be one of {LAYER_KINDS}.")
        if self.elasticity_model not in ELASTICITY_MODELS:
            raise ValueError(
                f"Unknown elasticity_model '{self.elasticity_model}'. Must be one of {ELASTICITY_MODELS}."
            )
        if self.blend_mode not in BLEND_MODES:
            raise ValueError(f"Unknown blend_mode '{self.blend_mode}'. Must be one of {BLEND_MODES}.")
        self.semantic_masks = _validate_semantic_masks(self.semantic_masks)
        self.opacity = _clamp(self.opacity, 0.0, 1.0)
        self.enabled = bool(self.enabled)
        self.params = copy.deepcopy(self.params)
        self.metadata = copy.deepcopy(self.metadata)
        self.audio_bindings = [
            b if isinstance(b, AudioReactiveBinding) else AudioReactiveBinding.from_dict(b)
            for b in self.audio_bindings
        ]
        self.uv_overrides = [
            u if isinstance(u, UVPolygonOverride) else UVPolygonOverride.from_dict(u)
            for u in self.uv_overrides
        ]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "semantic_masks": list(self.semantic_masks),
            "elasticity_model": self.elasticity_model,
            "enabled": self.enabled,
            "opacity": _round_float(self.opacity),
            "blend_mode": self.blend_mode,
            "params": copy.deepcopy(self.params),
            "audio_bindings": [b.to_dict() for b in self.audio_bindings],
            "uv_overrides": [u.to_dict() for u in self.uv_overrides],
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LayerNode":
        return cls(
            id=data["id"],
            name=data["name"],
            kind=data.get("kind", "custom"),
            semantic_masks=tuple(data.get("semantic_masks", SEMANTIC_CLASSES)),
            elasticity_model=data.get("elasticity_model", "spring"),
            enabled=bool(data.get("enabled", True)),
            opacity=float(data.get("opacity", 1.0)),
            blend_mode=data.get("blend_mode", "normal"),
            params=data.get("params", {}),
            audio_bindings=data.get("audio_bindings", []),
            uv_overrides=data.get("uv_overrides", []),
            metadata=data.get("metadata", {}),
        )


class LayerStack:
    """Ordered non-destructive Layer-Between-Layer (LBL) graph stack."""

    def __init__(
        self,
        layers: Optional[Sequence[LayerNode]] = None,
        global_audio_bindings: Optional[Sequence[AudioReactiveBinding]] = None,
        global_uv_overrides: Optional[Sequence[UVPolygonOverride]] = None,
    ) -> None:
        self.layers: List[LayerNode] = []
        seen: set[str] = set()
        for item in layers or ():
            node = item if isinstance(item, LayerNode) else LayerNode.from_dict(item)
            if node.id in seen:
                raise ValueError(f"Duplicate layer id '{node.id}' in LayerStack.")
            seen.add(node.id)
            self.layers.append(node)
        self.global_audio_bindings: List[AudioReactiveBinding] = [
            b if isinstance(b, AudioReactiveBinding) else AudioReactiveBinding.from_dict(b)
            for b in (global_audio_bindings or ())
        ]
        self.global_uv_overrides: List[UVPolygonOverride] = [
            u if isinstance(u, UVPolygonOverride) else UVPolygonOverride.from_dict(u)
            for u in (global_uv_overrides or ())
        ]

    def __len__(self) -> int:
        return len(self.layers)

    def ids(self) -> List[str]:
        return [layer.id for layer in self.layers]

    def get_layer(self, layer_id: str) -> LayerNode:
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        raise KeyError(f"Layer '{layer_id}' not found in stack ({self.ids()}).")

    def insert_between(self, after_id: Optional[str], node: Union[LayerNode, Dict[str, Any]]) -> "LayerStack":
        """Insert a LayerNode immediately after `after_id` (or at index 0 if `after_id is None`)."""
        layer_node = node if isinstance(node, LayerNode) else LayerNode.from_dict(node)
        if layer_node.id in self.ids():
            raise ValueError(f"Layer id '{layer_node.id}' already exists in LayerStack.")
        if after_id is None:
            self.layers.insert(0, layer_node)
            return self
        for idx, existing in enumerate(self.layers):
            if existing.id == after_id:
                self.layers.insert(idx + 1, layer_node)
                return self
        raise KeyError(f"Cannot insert_between: anchor layer '{after_id}' not found.")

    def insert_before(self, before_id: str, node: Union[LayerNode, Dict[str, Any]]) -> "LayerStack":
        """Insert a LayerNode immediately before `before_id`."""
        layer_node = node if isinstance(node, LayerNode) else LayerNode.from_dict(node)
        if layer_node.id in self.ids():
            raise ValueError(f"Layer id '{layer_node.id}' already exists in LayerStack.")
        for idx, existing in enumerate(self.layers):
            if existing.id == before_id:
                self.layers.insert(idx, layer_node)
                return self
        raise KeyError(f"Cannot insert_before: anchor layer '{before_id}' not found.")

    def remove_layer(self, layer_id: str) -> LayerNode:
        """Remove and return a layer by ID."""
        for idx, existing in enumerate(self.layers):
            if existing.id == layer_id:
                return self.layers.pop(idx)
        raise KeyError(f"Cannot remove_layer: '{layer_id}' not found.")

    def reorder(self, ordered_ids: Sequence[str]) -> "LayerStack":
        """Reorder layers according to an exact permutation of existing layer IDs."""
        current = self.ids()
        if len(ordered_ids) != len(current) or set(ordered_ids) != set(current):
            raise ValueError(
                f"reorder requires an exact permutation of {current}; received {list(ordered_ids)}."
            )
        by_id = {layer.id: layer for layer in self.layers}
        self.layers = [by_id[lid] for lid in ordered_ids]
        return self

    def bind_audio_reactive(
        self,
        stem: str,
        param: str,
        gain: float,
        *,
        layer_id: Optional[str] = None,
        curve: str = "linear",
        threshold: float = 0.0,
        clamp_min: float = -2.0,
        clamp_max: float = 2.0,
    ) -> AudioReactiveBinding:
        """Bind a Phonk stem energy channel to a layer or global visual parameter."""
        binding = AudioReactiveBinding(
            stem=stem,
            target_param=param,
            gain=gain,
            layer_id=layer_id,
            curve=curve,
            threshold=threshold,
            clamp_min=clamp_min,
            clamp_max=clamp_max,
        )
        if layer_id is not None:
            target = self.get_layer(layer_id)
            target.audio_bindings.append(binding)
        else:
            self.global_audio_bindings.append(binding)
        return binding

    def bind_uv_polygon_override(
        self,
        uv_tri: Sequence[Sequence[float]],
        overrides: Dict[str, Any],
        *,
        layer_id: Optional[str] = None,
        semantic_guard: Optional[str] = None,
        stroke_id: Optional[str] = None,
    ) -> UVPolygonOverride:
        """Attach a quadtree-stable UV polygon override to a layer (defaulting to L2_neural_uv_brush)."""
        existing_count = len(self.global_uv_overrides) + sum(
            len(layer.uv_overrides) for layer in self.layers
        )
        override = UVPolygonOverride(
            uv_tri=[list(pt) for pt in uv_tri],
            overrides=overrides,
            stroke_id=stroke_id or f"uv_override_{existing_count:02d}",
            semantic_guard=semantic_guard,
        )
        if layer_id is not None:
            self.get_layer(layer_id).uv_overrides.append(override)
        elif "L2_neural_uv_brush" in self.ids():
            self.get_layer("L2_neural_uv_brush").uv_overrides.append(override)
        else:
            self.global_uv_overrides.append(override)
        return override

    def all_audio_bindings(self) -> List[AudioReactiveBinding]:
        bindings = list(self.global_audio_bindings)
        for layer in self.layers:
            bindings.extend(layer.audio_bindings)
        return bindings

    def all_uv_overrides(self) -> List[UVPolygonOverride]:
        overrides = list(self.global_uv_overrides)
        for layer in self.layers:
            overrides.extend(layer.uv_overrides)
        return overrides

    def evaluate_audio_frame(self, stem_levels: Dict[str, float]) -> Dict[str, float]:
        """Evaluate aggregate parameter modulations for a 5-stem audio energy snapshot."""
        deltas: Dict[str, float] = {}
        for binding in self.all_audio_bindings():
            level = float(stem_levels.get(binding.stem, 0.0))
            delta = binding.evaluate(level)
            key = (
                f"{binding.layer_id}.{binding.target_param}"
                if binding.layer_id
                else binding.target_param
            )
            deltas[key] = _round_float(deltas.get(key, 0.0) + delta)
        return deltas

    def to_dict(self) -> Dict[str, Any]:
        return {
            "layers": [layer.to_dict() for layer in self.layers],
            "global_audio_bindings": [b.to_dict() for b in self.global_audio_bindings],
            "global_uv_overrides": [u.to_dict() for u in self.global_uv_overrides],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LayerStack":
        return cls(
            layers=[LayerNode.from_dict(item) for item in data.get("layers", [])],
            global_audio_bindings=[
                AudioReactiveBinding.from_dict(b) for b in data.get("global_audio_bindings", [])
            ],
            global_uv_overrides=[
                UVPolygonOverride.from_dict(u) for u in data.get("global_uv_overrides", [])
            ],
        )


@dataclasses.dataclass
class VariationRecipe:
    """Complete serializable multimodal recipe combining visual, audio, story, and LBL stack."""

    recipe_id: str
    visual_look: Dict[str, Any]
    audio_variation: Dict[str, Any]
    story_harness: str
    layer_stack: LayerStack
    seed: int = 42
    camera_setpoint: Dict[str, float] = dataclasses.field(
        default_factory=lambda: {"yaw": 0.0, "pitch": 0.0, "distance": 1.8}
    )
    mutation_lineage: Dict[str, Any] = dataclasses.field(
        default_factory=lambda: {"generation": 0, "seed": 42, "intensity": 0.0, "parent_fingerprint": None}
    )
    schema_version: str = "1.0.0"

    def __post_init__(self) -> None:
        if self.story_harness not in STORY_HARNESSES:
            raise ValueError(
                f"Unknown story_harness '{self.story_harness}'. Must be one of {STORY_HARNESSES}."
            )
        self.camera_setpoint = {
            "yaw": _round_float(_clamp(self.camera_setpoint.get("yaw", 0.0), -18.0, 18.0)),
            "pitch": _round_float(_clamp(self.camera_setpoint.get("pitch", 0.0), -12.0, 12.0)),
            "distance": _round_float(_clamp(self.camera_setpoint.get("distance", 1.8), 1.0, 3.5)),
        }

    def insert_between(self, after_id: Optional[str], node: Union[LayerNode, Dict[str, Any]]) -> "VariationRecipe":
        self.layer_stack.insert_between(after_id, node)
        return self

    def remove_layer(self, layer_id: str) -> LayerNode:
        return self.layer_stack.remove_layer(layer_id)

    def reorder(self, ordered_ids: Sequence[str]) -> "VariationRecipe":
        self.layer_stack.reorder(ordered_ids)
        return self

    def bind_audio_reactive(self, stem: str, param: str, gain: float, **kwargs: Any) -> AudioReactiveBinding:
        return self.layer_stack.bind_audio_reactive(stem, param, gain, **kwargs)

    def bind_uv_polygon_override(
        self, uv_tri: Sequence[Sequence[float]], overrides: Dict[str, Any], **kwargs: Any
    ) -> UVPolygonOverride:
        return self.layer_stack.bind_uv_polygon_override(uv_tri, overrides, **kwargs)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "recipe_id": self.recipe_id,
            "seed": self.seed,
            "story_harness": self.story_harness,
            "story_harness_meta": STORY_HARNESS_METADATA[self.story_harness],
            "camera_setpoint": copy.deepcopy(self.camera_setpoint),
            "visual_look": copy.deepcopy(self.visual_look),
            "audio_variation": copy.deepcopy(self.audio_variation),
            "layer_stack": self.layer_stack.to_dict(),
            "mutation_lineage": copy.deepcopy(self.mutation_lineage),
        }

    def fingerprint(self) -> str:
        """Deterministic SHA-256 content hash of the complete recipe."""
        canonical = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def to_json(self, indent: int = 2) -> str:
        payload = self.to_dict()
        payload["fingerprint_sha256"] = self.fingerprint()
        return json.dumps(payload, indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VariationRecipe":
        return cls(
            recipe_id=data["recipe_id"],
            visual_look=copy.deepcopy(data["visual_look"]),
            audio_variation=copy.deepcopy(data["audio_variation"]),
            story_harness=data["story_harness"],
            layer_stack=LayerStack.from_dict(data["layer_stack"]),
            seed=int(data.get("seed", 42)),
            camera_setpoint=copy.deepcopy(
                data.get("camera_setpoint", {"yaw": 0.0, "pitch": 0.0, "distance": 1.8})
            ),
            mutation_lineage=copy.deepcopy(
                data.get(
                    "mutation_lineage",
                    {"generation": 0, "seed": 42, "intensity": 0.0, "parent_fingerprint": None},
                )
            ),
            schema_version=data.get("schema_version", "1.0.0"),
        )

    @classmethod
    def from_json(cls, payload: str) -> "VariationRecipe":
        return cls.from_dict(json.loads(payload))


# ---------------------------------------------------------------------------
# Preset Loading & Lookup Helpers
# ---------------------------------------------------------------------------

def load_visual_looks(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    target = Path(path) if path is not None else VISUAL_PRESETS_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    looks = data.get("looks", [])
    if len(looks) != 24:
        raise ValueError(f"Expected 24 visual looks in {target}, found {len(looks)}.")
    return looks


def load_audio_variations(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    target = Path(path) if path is not None else AUDIO_PRESETS_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    variations = data.get("audio_variations", [])
    if len(variations) != 12:
        raise ValueError(f"Expected 12 audio variations in {target}, found {len(variations)}.")
    return variations


def _resolve_visual_look(
    visual_id: Union[str, int], looks: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    catalog = looks if looks is not None else load_visual_looks()
    if isinstance(visual_id, int):
        for look in catalog:
            if look["index"] == visual_id:
                return copy.deepcopy(look)
        raise KeyError(f"Visual look index {visual_id} out of range (0..{len(catalog) - 1}).")
    key = str(visual_id).strip()
    if key.isdigit():
        return _resolve_visual_look(int(key), catalog)
    low = key.lower()
    for look in catalog:
        if look["id"].lower() == low or look["short"].lower() == low or look["name"].lower() == low:
            return copy.deepcopy(look)
    raise KeyError(f"Visual look '{visual_id}' not found.")


def _resolve_audio_variation(
    audio_id: Union[str, int], variations: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    catalog = variations if variations is not None else load_audio_variations()
    if isinstance(audio_id, int):
        for item in catalog:
            if item["index"] == audio_id:
                return copy.deepcopy(item)
        raise KeyError(f"Audio variation index {audio_id} out of range (0..{len(catalog) - 1}).")
    key = str(audio_id).strip()
    if key.isdigit():
        return _resolve_audio_variation(int(key), catalog)
    low = key.lower()
    for item in catalog:
        if item["id"].lower() == low or item["name"].lower() == low:
            return copy.deepcopy(item)
    raise KeyError(f"Audio variation '{audio_id}' not found.")


# ---------------------------------------------------------------------------
# Canonical 7-Layer LBL Stack Builder
# ---------------------------------------------------------------------------

def build_default_layer_stack(visual_look: Dict[str, Any]) -> LayerStack:
    """Build the canonical L0 -> L1a -> L1b -> L1c -> L1d -> L2 -> L3 stack."""
    u = visual_look["uniforms"]
    fx = visual_look.get("shader_fx", {})
    elasticity = visual_look.get("elasticity_model", "spring")
    phys_gain = float(visual_look.get("physGain", 1.0))

    layers = [
        LayerNode(
            id="L0_bg_plate",
            name="L0 · Background Plate & Occlusion-Fill",
            kind="plate",
            semantic_masks=("background",),
            elasticity_model="kinematic",
            opacity=1.0,
            blend_mode="normal",
            params={"bgFill": u["bgFill"], "bgDim": u["bgDim"]},
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L0"},
        ),
        LayerNode(
            id="L1a_soft_tissue",
            name="L1a · Subskin & Soft-Tissue Elasticity",
            kind="physics",
            semantic_masks=("body", "face"),
            elasticity_model=elasticity,
            opacity=1.0,
            blend_mode="normal",
            params={
                "physMode": ELASTICITY_PHYS_MODE[elasticity],
                "physGain": phys_gain,
                "elastic": u["elastic"],
                "skin": u["skin"],
                "volume": u["volume"],
            },
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L1a"},
        ),
        LayerNode(
            id="L1b_skin_sss",
            name="L1b · Skin Micro-Detail & Subsurface Scattering",
            kind="semantic_grade",
            semantic_masks=("face", "body"),
            elasticity_model=elasticity,
            opacity=1.0,
            blend_mode="normal",
            params={
                "skinMicro": u["skinMicro"],
                "skinWarm": u["skinWarm"],
                "lipTint": u["lipTint"],
            },
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L1b"},
        ),
        LayerNode(
            id="L1c_hair_optics",
            name="L1c · Hair Strand Physics & Selective Bloom",
            kind="semantic_grade",
            semantic_masks=("hair",),
            elasticity_model=elasticity,
            opacity=1.0,
            blend_mode="screen" if u["hairGlow"] > 0.35 else "normal",
            params={
                "hairHue": u["hairHue"],
                "hairSat": u["hairSat"],
                "hairGlow": u["hairGlow"],
                "hairLift": u["hairLift"],
                "biolumPulse": fx.get("biolumPulse", 0.0),
            },
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L1c"},
        ),
        LayerNode(
            id="L1d_wardrobe_chrome",
            name="L1d · Wardrobe Iridescence & Chrome Chain",
            kind="neural_material",
            semantic_masks=("clothing", "other"),
            elasticity_model=elasticity,
            opacity=1.0,
            blend_mode="normal",
            params={
                "clothHue": u["clothHue"],
                "clothSat": u["clothSat"],
                "clothMetallic": u["clothMetallic"],
                "clothHolo": u["clothHolo"],
                "accChrome": u["accChrome"],
                "wetClearcoat": fx.get("wetClearcoat", 0.0),
            },
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L1d"},
        ),
        LayerNode(
            id="L2_neural_uv_brush",
            name="L2 · Neural Material Heads & UV Polygon Brush",
            kind="uv_brush",
            semantic_masks=SEMANTIC_CLASSES,
            elasticity_model=elasticity,
            opacity=1.0,
            blend_mode="normal",
            params={
                "lightPower": u["lightPower"],
                "lightX": u["lightX"],
                "lightY": u["lightY"],
                "rough": u["rough"],
                "smoothNorm": u["smoothNorm"],
                "celSteps": u["celSteps"],
                "noir": u["noir"],
                "clay": u["clay"],
                "wire": bool(u["wire"]),
                "sharp": u["sharp"],
                "exposure": u["exposure"],
                **copy.deepcopy(fx),
            },
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L2"},
        ),
        LayerNode(
            id="L3_stereo_vr180",
            name="L3 · Ortho-Stereo DIBR & VR180 Dome Projection",
            kind="stereo_vr",
            semantic_masks=SEMANTIC_CLASSES,
            elasticity_model="kinematic",
            opacity=1.0,
            blend_mode="normal",
            params={
                "relief": u["relief"],
                "depthStrength": u["depthStrength"],
                "edgeConf": u["edgeConf"],
                "stereoAccent": fx.get("stereoAccent", 0.0),
                "stereoBaselineMm": 63.0,
                "vrProjection": "ortho_sbs_vr180",
            },
            metadata={"spec_ref": "RADICAL_LAYERED_ARCHITECTURE L3"},
        ),
    ]
    return LayerStack(layers=layers)


# ---------------------------------------------------------------------------
# Top-Level Composable Graph API
# ---------------------------------------------------------------------------

def bind_audio_reactive(
    target: Union[LayerStack, VariationRecipe],
    stem: str,
    param: str,
    gain: float,
    **kwargs: Any,
) -> AudioReactiveBinding:
    """Bind one of the 5 Phonk stems to a parameter on a LayerStack or VariationRecipe."""
    return target.bind_audio_reactive(stem, param, gain, **kwargs)


def bind_uv_polygon_override(
    target: Union[LayerStack, VariationRecipe],
    uv_tri: Sequence[Sequence[float]],
    overrides: Dict[str, Any],
    **kwargs: Any,
) -> UVPolygonOverride:
    """Attach a quadtree-stable normalized UV polygon override to a LayerStack or VariationRecipe."""
    return target.bind_uv_polygon_override(uv_tri, overrides, **kwargs)


def compose_recipe(
    visual_id: Union[str, int],
    audio_id: Union[str, int],
    story_harness: str = "article-to-story",
    extra_layers: Optional[Sequence[Union[LayerNode, Dict[str, Any], Tuple[Optional[str], Union[LayerNode, Dict[str, Any]]]]]] = None,
    *,
    attach_default_hooks: bool = True,
    seed: int = 42,
) -> VariationRecipe:
    """Compose a full VariationRecipe from visual look × audio preset × story harness × extra LBL layers.

    `extra_layers` accepts any combination of:
    - `(after_id, LayerNode | dict)` tuples inserted right after `after_id`
    - `LayerNode` or dict (inserted after `L1d_wardrobe_chrome`, or after `item['after_id']` if provided in dict)
    """
    if story_harness not in STORY_HARNESSES:
        raise ValueError(
            f"Unknown story_harness '{story_harness}'. Must be one of {STORY_HARNESSES}."
        )
    visual = _resolve_visual_look(visual_id)
    audio = _resolve_audio_variation(audio_id)
    stack = build_default_layer_stack(visual)

    if attach_default_hooks:
        for hook in audio.get("visual_shader_hooks", []):
            target_lid = hook.get("layer_id")
            if target_lid and target_lid not in stack.ids():
                target_lid = None
            stack.bind_audio_reactive(
                stem=hook["stem"],
                param=hook["target_param"],
                gain=float(hook["gain"]),
                layer_id=target_lid,
                curve=hook.get("curve", "linear"),
            )

    if extra_layers:
        for spec in extra_layers:
            if isinstance(spec, tuple) and len(spec) == 2:
                after_id, node_obj = spec
                stack.insert_between(after_id, node_obj)
            elif isinstance(spec, dict) and "after_id" in spec:
                spec_copy = copy.deepcopy(spec)
                after_id = spec_copy.pop("after_id")
                stack.insert_between(after_id, spec_copy)
            else:
                default_anchor = "L1d_wardrobe_chrome" if "L1d_wardrobe_chrome" in stack.ids() else None
                stack.insert_between(default_anchor, spec)

    recipe_id = f"{visual['id']}__{audio['id']}__{story_harness}"
    return VariationRecipe(
        recipe_id=recipe_id,
        visual_look=visual,
        audio_variation=audio,
        story_harness=story_harness,
        layer_stack=stack,
        seed=int(seed),
        mutation_lineage={
            "generation": 0,
            "seed": int(seed),
            "intensity": 0.0,
            "parent_fingerprint": None,
        },
    )


# Parameter clamp ranges used by deterministic recipe mutation
_VISUAL_UNIFORM_BOUNDS: Dict[str, Tuple[float, float]] = {
    "hairHue": (0.0, 1.0),
    "hairSat": (0.0, 2.0),
    "hairGlow": (0.0, 1.0),
    "hairLift": (0.0, 1.0),
    "lipTint": (0.0, 1.0),
    "skinMicro": (0.0, 1.0),
    "skinWarm": (0.0, 1.0),
    "clothHue": (0.0, 1.0),
    "clothSat": (0.0, 2.0),
    "clothMetallic": (0.0, 1.0),
    "clothHolo": (0.0, 1.0),
    "accChrome": (0.0, 1.0),
    "lightPower": (0.0, 1.0),
    "lightX": (-1.6, 1.6),
    "lightY": (-1.2, 1.2),
    "rough": (0.10, 0.95),
    "smoothNorm": (0.0, 1.0),
    "sharp": (0.0, 0.75),
    "exposure": (0.80, 1.25),
    "bgDim": (0.20, 1.0),
    "relief": (0.65, 1.45),
    "depthStrength": (0.15, 0.55),
    "volume": (0.15, 0.55),
    "skin": (0.10, 0.60),
    "elastic": (0.05, 0.65),
}

_SHADER_FX_BOUNDS: Dict[str, Tuple[float, float]] = {
    "halation": (0.0, 0.90),
    "grain": (0.0, 0.65),
    "chromaticAberration": (0.0, 0.45),
    "causticIntensity": (0.0, 1.0),
    "contourDensity": (0.0, 1.0),
    "halftoneDot": (0.0, 1.0),
    "wetClearcoat": (0.0, 1.0),
    "biolumPulse": (0.0, 1.0),
    "stereoAccent": (0.0, 1.0),
    "vignette": (0.0, 0.65),
    "anisotropicBloom": (0.0, 0.95),
}

_AUDIO_PARAM_BOUNDS: Dict[str, Tuple[float, float]] = {
    "bass_drive": (1.2, 6.0),
    "bass_hard_clip": (0.0, 0.85),
    "bass_lp": (240.0, 1400.0),
    "bass_glide_ms": (14.0, 110.0),
    "cowbell_detune_cents": (2.0, 36.0),
    "cowbell_brightness": (0.50, 1.60),
    "cowbell_grit": (1.0, 3.8),
    "cowbell_chord_mix": (0.0, 0.95),
    "cowbell_delay_wet": (0.05, 0.65),
    "kick_drive": (1.2, 4.0),
    "snare_crunch": (1.1, 3.8),
    "vocal_formant_shift": (0.72, 1.35),
    "vocal_grit": (1.1, 3.5),
    "drone_level": (0.05, 0.55),
    "flutter_ms": (0.0, 3.8),
    "reverb_wet": (0.05, 0.68),
    "sidechain_depth": (0.20, 0.92),
    "sidechain_release": (0.05, 0.24),
}


def _jitter(
    rng: random.Random,
    val: float,
    lo: float,
    hi: float,
    intensity: float,
    wrap: bool = False,
) -> float:
    span = hi - lo
    delta = rng.uniform(-1.0, 1.0) * span * 0.35 * intensity
    if wrap:
        return _round_float((val + delta) % 1.0)
    return _round_float(_clamp(val + delta, lo, hi))


def mutate_recipe(
    recipe: VariationRecipe,
    seed: int,
    intensity: float = 0.25,
) -> VariationRecipe:
    """Deterministically generate a parametric variation of `recipe` without mutating the input."""
    intensity = _clamp(intensity, 0.0, 1.0)
    parent_fp = recipe.fingerprint()
    mutated = VariationRecipe.from_dict(recipe.to_dict())
    rng = random.Random(int(seed))

    if intensity > 0.0:
        # 1. Mutate visual look uniforms & shader_fx cleanly within physical guardrails
        u = mutated.visual_look["uniforms"]
        for key, (lo, hi) in _VISUAL_UNIFORM_BOUNDS.items():
            if key in u and isinstance(u[key], (int, float)):
                wrap = key in ("hairHue", "clothHue")
                u[key] = _jitter(rng, float(u[key]), lo, hi, intensity, wrap=wrap)

        fx = mutated.visual_look.get("shader_fx", {})
        for key, (lo, hi) in _SHADER_FX_BOUNDS.items():
            if key in fx and isinstance(fx[key], (int, float)):
                if float(fx[key]) > 0.0 or intensity >= 0.45:
                    fx[key] = _jitter(rng, float(fx[key]), lo, hi, intensity)

        # 2. Mutate audio variation BPM, swing, DSP parameters, and 5-stem gains
        aud = mutated.audio_variation
        aud["bpm"] = _round_float(
            _clamp(float(aud["bpm"]) + rng.uniform(-12.0, 12.0) * intensity, 76.0, 174.0),
            2,
        )
        aud["swing"] = _round_float(
            _clamp(float(aud.get("swing", 0.02)) + rng.uniform(-0.08, 0.08) * intensity, 0.0, 0.26),
            4,
        )
        ap = aud["params"]
        for key, (lo, hi) in _AUDIO_PARAM_BOUNDS.items():
            if key in ap and isinstance(ap[key], (int, float)):
                ap[key] = _jitter(rng, float(ap[key]), lo, hi, intensity)

        for stem in PHONK_STEMS:
            base_g = float(aud["stem_gains"].get(stem, 0.85))
            new_g = _jitter(rng, base_g, 0.35, 1.15, intensity)
            aud["stem_gains"][stem] = new_g
            if "stem_dsp" in aud and stem in aud["stem_dsp"]:
                aud["stem_dsp"][stem]["gain"] = new_g

        # 3. Synchronize canonical layer stack params + subtly perturb audio-reactive gains
        for layer in mutated.layer_stack.layers:
            for key in list(layer.params.keys()):
                if key in u and isinstance(u[key], (int, float)):
                    layer.params[key] = u[key]
                elif key in fx and isinstance(fx[key], (int, float)):
                    layer.params[key] = fx[key]
            for binding in layer.audio_bindings:
                binding.gain = _round_float(
                    _clamp(
                        binding.gain * (1.0 + rng.uniform(-0.35, 0.35) * intensity),
                        -1.5,
                        1.5,
                    )
                )

    prev_gen = int(recipe.mutation_lineage.get("generation", 0))
    mutated.seed = int(seed)
    mutated.recipe_id = f"{recipe.recipe_id}__mut_s{int(seed)}_g{prev_gen + 1}"
    mutated.mutation_lineage = {
        "generation": prev_gen + 1,
        "seed": int(seed),
        "intensity": _round_float(intensity),
        "parent_fingerprint": parent_fp,
    }
    return mutated


def export_recipe_json(recipe: VariationRecipe, path: Optional[Union[str, Path]] = None) -> str:
    """Serialize recipe to deterministic JSON (and optionally write to `path`)."""
    raw = recipe.to_json(indent=2)
    if path is not None:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(raw + "\n", encoding="utf-8")
    return raw


def import_recipe_json(payload_or_path: Union[str, Path]) -> VariationRecipe:
    """Load a VariationRecipe from a JSON string or file path."""
    if isinstance(payload_or_path, Path):
        return VariationRecipe.from_json(payload_or_path.read_text(encoding="utf-8"))
    stripped = str(payload_or_path).strip()
    if stripped.startswith("{"):
        return VariationRecipe.from_json(stripped)
    return VariationRecipe.from_json(Path(stripped).read_text(encoding="utf-8"))


def recipe_combinatorics_summary() -> Dict[str, Any]:
    """Return exact combinatorics across visual looks, audio presets, story harnesses, and LBL stacks."""
    looks = load_visual_looks()
    audios = load_audio_variations()
    base_matrix = len(looks) * len(audios) * len(STORY_HARNESSES)
    return {
        "visual_looks": len(looks),
        "audio_variations": len(audios),
        "story_harnesses": len(STORY_HARNESSES),
        "semantic_classes": len(SEMANTIC_CLASSES),
        "elasticity_models": len(ELASTICITY_MODELS),
        "phonk_stems": len(PHONK_STEMS),
        "base_matrix_combinations": base_matrix,
        "formula": f"{len(looks)} looks x {len(audios)} audio x {len(STORY_HARNESSES)} harnesses = {base_matrix:,} base recipes x arbitrary LBL stacks x deterministic seed mutations",
    }


# ---------------------------------------------------------------------------
# Command-Line Interface (Matches Open.html "Copy CLI Command")
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Teleion Universal Layer-Between-Layer & Composable Variation Engine CLI."
    )
    parser.add_argument("--list", action="store_true", help="List all 24 looks, 12 audio presets, and 4 harnesses")
    parser.add_argument("--visual", default="00_original_setpoint", help="Visual look ID or index (0..23)")
    parser.add_argument("--audio", default="tokyo_drift_144", help="Audio variation ID or index (0..11)")
    parser.add_argument("--harness", default="article-to-story", choices=STORY_HARNESSES, help="Story harness")
    parser.add_argument("--mutate-seed", type=int, default=None, help="Optional deterministic mutation seed")
    parser.add_argument("--intensity", type=float, default=0.25, help="Mutation intensity in [0.0, 1.0]")
    parser.add_argument("--insert-after", default=None, help="Insert a custom sublayer after this layer ID")
    parser.add_argument("--layer-id", default=None, help="Custom inserted layer ID")
    parser.add_argument("--layer-name", default="Custom Interposed Sublayer", help="Custom inserted layer name")
    parser.add_argument("--layer-kind", default="post_fx", choices=LAYER_KINDS, help="Custom inserted layer kind")
    parser.add_argument("--masks", default=",".join(SEMANTIC_CLASSES), help="Comma-separated semantic masks")
    parser.add_argument("--out", default=None, help="Write JSON recipe to file instead of stdout")
    args = parser.parse_args(argv)

    if args.list:
        summary = {
            "combinatorics": recipe_combinatorics_summary(),
            "visual_looks": [{"index": l["index"], "id": l["id"], "name": l["name"]} for l in load_visual_looks()],
            "audio_variations": [
                {"index": a["index"], "id": a["id"], "name": a["name"], "bpm": a["bpm"], "key": a["key"]}
                for a in load_audio_variations()
            ],
            "story_harnesses": list(STORY_HARNESSES),
        }
        print(json.dumps(summary, indent=2))
        return 0

    extra: List[Tuple[Optional[str], LayerNode]] = []
    if args.layer_id:
        mask_list = [m.strip() for m in args.masks.split(",") if m.strip()]
        extra.append(
            (
                args.insert_after,
                LayerNode(
                    id=args.layer_id,
                    name=args.layer_name,
                    kind=args.layer_kind,
                    semantic_masks=tuple(mask_list),
                ),
            )
        )

    recipe = compose_recipe(
        visual_id=args.visual,
        audio_id=args.audio,
        story_harness=args.harness,
        extra_layers=extra or None,
    )
    if args.mutate_seed is not None:
        recipe = mutate_recipe(recipe, seed=args.mutate_seed, intensity=args.intensity)

    raw = export_recipe_json(recipe, args.out)
    if args.out:
        print(f"Exported recipe '{recipe.recipe_id}' (sha256={recipe.fingerprint()[:12]}...) -> {args.out}")
    else:
        print(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
