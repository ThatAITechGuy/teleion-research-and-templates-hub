#!/usr/bin/env bash
set -euo pipefail
PYTHON="${PYTHON:-python3}"
if [[ -x /opt/homebrew/bin/python3 ]]; then PYTHON="/opt/homebrew/bin/python3"; fi
STORY_CLI="${TELEION_STORY_CLI:-$HOME/projects/teleion-public-data-and-story-lab/story-harnesses/story_cli.py}"
if [[ ! -f "$STORY_CLI" && -f "$HOME/projects/story-harnesses/story_cli.py" ]]; then
  STORY_CLI="$HOME/projects/story-harnesses/story_cli.py"
fi
exec "$PYTHON" "$STORY_CLI" github-project-to-story "$@"
