#!/usr/bin/env bash
set -euo pipefail

echo "[entrypoint] Warming up models (can be skipped if already cached)..."
python -m rag.cli.warmup || echo "[entrypoint] Warmup failed or not required, continuing..."

exec "$@"
