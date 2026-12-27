#!/usr/bin/env bash
set -euo pipefail

# Portable installer for the Teleion Open Showcase Agent Skills bundle.
# Usage:
#   ./skills/install_skills.sh                     # installs to $HOME/.gemini/config/skills
#   ./skills/install_skills.sh --target /some/dir  # installs to custom skills directory
#   ./skills/install_skills.sh --codex             # installs to $HOME/.codex/skills
#   ./skills/install_skills.sh --claude            # installs to $HOME/.claude/skills

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="${HOME}/.gemini/config/skills"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET_DIR="$2"
      shift 2
      ;;
    --codex)
      TARGET_DIR="${HOME}/.codex/skills"
      shift
      ;;
    --claude)
      TARGET_DIR="${HOME}/.claude/skills"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--target <dir> | --codex | --claude]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

mkdir -p "$TARGET_DIR"

count=0
for skill_dir in "$SCRIPT_DIR"/*/; do
  [[ -f "${skill_dir}SKILL.md" ]] || continue
  skill_name="$(basename "$skill_dir")"
  rm -rf "${TARGET_DIR}/${skill_name}"
  cp -R "${skill_dir%/}" "${TARGET_DIR}/${skill_name}"
  if [[ -f "${TARGET_DIR}/${skill_name}/scripts/run.sh" ]]; then
    chmod +x "${TARGET_DIR}/${skill_name}/scripts/run.sh"
  fi
  echo "Installed skill: ${skill_name} -> ${TARGET_DIR}/${skill_name}"
  count=$((count + 1))
done

echo "Done: installed ${count} Teleion agent skills into ${TARGET_DIR}"
