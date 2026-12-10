#!/usr/bin/env sh
# Install the Orchestrate skills into Claude Code's user skill folder.
# Usage: ./install.sh [--agents]   (--agents also copies into ~/.agents/skills)
set -eu
SRC="$(cd "$(dirname "$0")" && pwd)/skills"
install_to() {
  dest="$1"; mkdir -p "$dest"
  for d in "$SRC"/hackerrank-orchestrate*; do
    name="$(basename "$d")"
    rm -rf "$dest/$name"
    cp -R "$d" "$dest/$name"
    echo "installed $dest/$name"
  done
}
install_to "$HOME/.claude/skills"
if [ "${1:-}" = "--agents" ]; then install_to "$HOME/.agents/skills"; fi
