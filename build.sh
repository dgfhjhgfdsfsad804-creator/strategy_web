#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT="$ROOT_DIR/strategy_web.zip"

rm -f "$OUT"
zip -r "$OUT" strategy_web -x "*/node_modules/*" -x "*/.venv/*" -x "*/__pycache__/*"
echo "OK -> $OUT"
