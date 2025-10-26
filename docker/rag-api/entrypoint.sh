#!/usr/bin/env bash
set -euo pipefail

ENABLED=${WARMUP_ENABLED:-1}
MODE=${WARMUP_MODE:-prefetch}
TASKS=${WARMUP_TASKS:-}

case "${ENABLED,,}" in
  1|true|yes|on)
    echo "[entrypoint] Warmup enabled (mode=${MODE}, tasks='${TASKS}')"
    if ! python -m rag.cli.warmup; then
      echo "[entrypoint] Warmup failed or not required, continuing..."
    fi
    ;;
  0|false|no|off)
    echo "[entrypoint] Warmup disabled"
    ;;
  *)
    echo "[entrypoint] Warmup enabled by default (mode=${MODE}, tasks='${TASKS}')"
    if ! python -m rag.cli.warmup; then
      echo "[entrypoint] Warmup failed or not required, continuing..."
    fi
    ;;
esac

exec "$@"
