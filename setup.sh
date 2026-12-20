#!/bin/sh
# Install the omp-fe-sdlc skills into a skills directory. Idempotent.
set -eu

REPO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
TARGET_DIR="${1:-$HOME/.agents/skills}"

mkdir -p "$TARGET_DIR"

for skill_dir in "$REPO_DIR"/skills/*; do
  [ -d "$skill_dir" ] || continue
  name="$(basename "$skill_dir")"
  rm -rf "$TARGET_DIR/$name"
  cp -R "$skill_dir" "$TARGET_DIR/$name"
done

echo "Installed omp-fe-sdlc skills into $TARGET_DIR:"
for skill_dir in "$REPO_DIR"/skills/*; do
  [ -d "$skill_dir" ] || continue
  echo "  - $TARGET_DIR/$(basename "$skill_dir")"
done
