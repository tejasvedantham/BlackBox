#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ -x /opt/homebrew/opt/node@24/bin/node ]; then
  export PATH="/opt/homebrew/opt/node@24/bin:$PATH"
fi
export PYTHONPATH="$PWD/blackbox-platform/backend:$PWD/reference-app:$PWD"
if [ -d node_modules/@ffmpeg-installer ]; then
  for pkg in ffmpeg ffprobe; do
    path=$(node -p "require('@$pkg-installer/$pkg').path")
    export PATH="$(dirname "$path"):$PATH"
  done
fi
case "${1:-}" in
  setup)
    uv sync --frozen
    npm ci --no-audit --no-fund
    uv run --frozen playwright install chromium --only-shell
    docker build -t blackbox-runtime:1 infrastructure
    npm run build ;;
  replay) shift; exec uv run --frozen python infrastructure/rehearse.py "$@" ;;
  demo) shift; exec uv run --frozen python infrastructure/launch.py "$@" ;;
  capture) shift; npm run build; exec uv run --frozen python infrastructure/capture.py "$@" ;;
  npm) shift; exec npm "$@" ;;
  test) shift; exec uv run --frozen pytest "$@" ;;
  python) shift; exec uv run --frozen python "$@" ;;
  *) exec uv run --frozen python -m blackbox "$@" ;;
esac
