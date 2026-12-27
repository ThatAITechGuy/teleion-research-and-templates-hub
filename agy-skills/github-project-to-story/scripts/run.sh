#!/usr/bin/env bash
set -euo pipefail
PYTHON="${PYTHON:-python3}"
if [[ -x /opt/homebrew/bin/python3 ]]; then PYTHON="/opt/homebrew/bin/python3"; fi
exec "$PYTHON" "/Users/taylor/projects/story-harnesses/story_cli.py" github-project-to-story "$@"
