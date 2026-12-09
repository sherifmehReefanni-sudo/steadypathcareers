#!/usr/bin/env bash
# Publish step for Cloudflare Pages (Dec 9, 2026). Copies the public site into one folder and leaves out what only the repo needs:
# _tools/ (build scripts, pricing source, site checks), .github/, the root dot-files and the root .md notes (AGENTS.md and the like).
# Nothing is changed or built: every other file is copied as it is.
#
# Not used until the owner sets it in the Cloudflare dashboard (Workers & Pages > the site > Settings > Build):
#   Build command:           bash _tools/build-dist.sh dist
#   Build output directory:  dist
# Until then Pages keeps publishing the repo root, and the hiding rules in _redirects stay the only guard.
# Checked by _tools/site-tests/test_site_hygiene.py (test_build_output_leaves_out_internal_files).
set -euo pipefail
OUT="${1:?usage: bash _tools/build-dist.sh <output folder>}"
cd "$(dirname "$0")/.."
SRC="$(pwd)"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
if [ "$OUT" = "$SRC" ]; then echo "output folder must not be the site root" >&2; exit 1; fi
find "$OUT" -mindepth 1 -delete
# every top-level entry except _tools, dot-files and folders, root .md files, and the output folder itself
for p in * .[!.]* ..?*; do
  [ -e "$p" ] || continue
  case "$p" in
    _tools|.*|*.md) continue ;;
  esac
  [ "$SRC/$p" = "$OUT" ] && continue
  cp -R "$p" "$OUT/"
done
echo "published folder ready: $OUT ($(find "$OUT" -type f | wc -l) files)"
