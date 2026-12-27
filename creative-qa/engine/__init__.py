"""Teleion Creative QA — Cinema Quality Gate & Hook/Intro Architecture."""

from .antipattern_gate import (
    Finding,
    GateReport,
    scan_captions_file,
    scan_code_file,
    scan_code_path,
    scan_story_file,
    scan_story_path,
    scan_video_file,
)
from .hook_and_intro_architect import (
    PRESETS,
    build_intro_timeline,
    contrast_ratio,
    evaluate_cubic_bezier,
    evaluate_spring,
)

__all__ = [
    "Finding",
    "GateReport",
    "PRESETS",
    "build_intro_timeline",
    "contrast_ratio",
    "evaluate_cubic_bezier",
    "evaluate_spring",
    "scan_captions_file",
    "scan_code_file",
    "scan_code_path",
    "scan_story_file",
    "scan_story_path",
    "scan_video_file",
]
