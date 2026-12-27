#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "${SCRIPT_DIR}/../../../audio_variations.py" ]]; then
  FACTORY_DIR="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
else
  FACTORY_DIR="${TELEION_VARIATION_FACTORY_DIR:-$HOME/projects/teleion-variation-factory}"
fi

PYTHON="${PYTHON:-python3}"
if [[ ! -d "$FACTORY_DIR" ]]; then
  echo "Error: Factory directory not found at $FACTORY_DIR (set TELEION_VARIATION_FACTORY_DIR)." >&2
  exit 1
fi

CMD="${1:-help}"
shift || true

case "$CMD" in
  visual)
    exec "$PYTHON" "${FACTORY_DIR}/visual_variations.py" "$@"
    ;;
  world)
    exec "$PYTHON" "${FACTORY_DIR}/world_variations.py" "$@"
    ;;
  audio)
    exec "$PYTHON" "${FACTORY_DIR}/audio_variations.py" "$@"
    ;;
  story)
    exec "$PYTHON" "${FACTORY_DIR}/story_variations.py" "$@"
    ;;
  scaffold)
    exec "$PYTHON" "${FACTORY_DIR}/create_story_harness.py" "$@"
    ;;
  test)
    exec "$PYTHON" -m unittest discover -s "${FACTORY_DIR}/tests" -v "$@"
    ;;
  help|-h|--help)
    cat <<'EOF'
Usage: run.sh <visual|world|audio|story|scaffold|test> [args...]
  visual    Run visual_variations.py (24 presets x 11 axes)
  world     Run world_variations.py (12 biomes & alternate physics)
  audio     Run audio_variations.py (12 genres x 6 hot sublayers)
  story     Run story_variations.py (6 multi-platform story variations)
  scaffold  Run create_story_harness.py (custom story harness scaffolder)
  test      Run Teleion Variation Factory unittest suite
EOF
    ;;
  *)
    echo "Unknown subcommand '$CMD'. Run '$0 help' for usage." >&2
    exit 2
    ;;
esac
