#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${QUADTREE_LAB_DIR:-$HOME/projects/teleion-quadtree-hyperrealism}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

usage() {
  cat <<'EOF'
Teleion Adaptive Quadtree Hyperrealism Lab — Portable Runner
Usage:
  run.sh serve [PORT]       Serve offline 2D & 3D WebGL2 studios via local HTTP (default: 8765)
  run.sh bench              Run 8-paradigm benchmark suite (if present)
  run.sh test               Run Python unit tests & Playwright WebGL2 studio tests
  run.sh test-studios       Run Playwright + Chromium WebGL2 studio verification
  run.sh help               Show this help message
EOF
}

cmd="${1:-help}"
shift || true

cd "$REPO_DIR"

case "$cmd" in
  serve)
    PORT="${1:-8765}"
    echo "Serving Teleion Adaptive Quadtree Hyperrealism Lab at http://127.0.0.1:${PORT}/index.html"
    exec "$PYTHON_BIN" -m http.server "$PORT" --bind 127.0.0.1
    ;;
  bench)
    if [[ -f "benchmarks/run_benchmarks_8_paradigms.py" ]]; then
      "$PYTHON_BIN" benchmarks/run_benchmarks_8_paradigms.py "$@"
    elif [[ -f "benchmarks/run_benchmarks.py" ]]; then
      "$PYTHON_BIN" benchmarks/run_benchmarks.py "$@"
    else
      echo "No benchmark runner found in ${REPO_DIR}/benchmarks/" >&2
      exit 1
    fi
    ;;
  test-studios)
    "$PYTHON_BIN" tests/test_studios_webgl2.py "$@"
    ;;
  test)
    if command -v pytest >/dev/null 2>&1; then
      "$PYTHON_BIN" -m pytest tests/ "$@"
    else
      "$PYTHON_BIN" tests/test_studios_webgl2.py "$@"
    fi
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Unknown command: $cmd" >&2
    usage >&2
    exit 2
    ;;
esac
