#!/usr/bin/env python3
"""Standalone CLI wrapper for the paper-to-story story harness (Academic Research Paper)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harnesses.paper_to_story import run_cli

if __name__ == "__main__":
    raise SystemExit(run_cli())
