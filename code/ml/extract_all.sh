#!/bin/bash
# Extract every fully downloaded VeReMi archive (10 in parallel); skips done ones.
OUT=${1:-$HOME/datasets/VeReMi/features}
mkdir -p "$OUT"
cd "$(dirname "$0")"
ls ~/datasets/VeReMi/tgz/*.tgz | xargs -P 4 -I{} sh -c 'gzip -t "{}" 2>/dev/null && python3 veremi_extract.py "{}" "'"$OUT"'" --max-receivers 40 || echo "skip {}"'
