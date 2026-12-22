#!/usr/bin/env bash
# Usage: fetch_repo.sh <github-url | local-path> [work-dir]
# Prints the absolute source root path as the LAST line of stdout.
set -euo pipefail

SRC_ARG="${1:?usage: fetch_repo.sh <github-url|local-path> [work-dir]}"
WORK="${2:-$PWD/.ui-replicator-src}"

if [ -d "$SRC_ARG" ]; then
  ROOT="$(cd "$SRC_ARG" && pwd)"
  echo "[info] local path, using in place: $ROOT" >&2
else
  URL="$SRC_ARG"
  # normalise: strip trailing slash, /tree/<branch>/..., .git
  URL="${URL%/}"
  BRANCH=""
  SUBDIR=""
  if [[ "$URL" =~ ^(https?://github\.com/[^/]+/[^/]+)/tree/([^/]+)(/(.*))?$ ]]; then
    BRANCH="${BASH_REMATCH[2]}"
    SUBDIR="${BASH_REMATCH[4]:-}"
    URL="${BASH_REMATCH[1]}"
  fi
  URL="${URL%.git}"
  NAME="$(basename "$URL")"
  mkdir -p "$WORK"
  ROOT="$WORK/$NAME"
  if [ -d "$ROOT/.git" ]; then
    echo "[info] already cloned: $ROOT (git pull skipped)" >&2
  else
    echo "[info] cloning $URL ${BRANCH:+(branch $BRANCH)} -> $ROOT" >&2
    if [ -n "$BRANCH" ]; then
      git clone --depth 1 --branch "$BRANCH" "$URL.git" "$ROOT" >&2
    else
      git clone --depth 1 "$URL.git" "$ROOT" >&2
    fi
  fi
  if [ -n "$SUBDIR" ]; then
    ROOT="$ROOT/$SUBDIR"
    echo "[info] focusing on subdir: $ROOT" >&2
  fi
fi

# List candidate original screenshots (ground truth references)
echo "[info] candidate original screenshots (use as ground truth):" >&2
find "$ROOT" -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.gif' -o -iname '*.webp' \) \
  -not -path '*/node_modules/*' -not -path '*/.git/*' -not -path '*/build/*' -not -path '*/dist/*' 2>/dev/null \
  | grep -iE 'screen|shot|preview|demo|docs/|readme|assets/(img|images)|media' | head -40 >&2 || true

# README image links (remote ones may need manual download)
for R in "$ROOT"/README*; do
  [ -f "$R" ] || continue
  echo "[info] image links in $(basename "$R"):" >&2
  grep -oE '!\[[^]]*\]\([^)]+\)|<img[^>]+src="[^"]+"' "$R" | head -30 >&2 || true
done

echo "$ROOT"
