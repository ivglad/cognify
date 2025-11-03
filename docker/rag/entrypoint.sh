#!/usr/bin/env bash
set -euo pipefail

ENABLED=${WARMUP_ENABLED:-1}
MODE=${WARMUP_MODE:-prefetch}
TASKS=${WARMUP_TASKS:-}

normalize_flag() {
  local raw_value="${1:-true}"
  case "${raw_value,,}" in
    1|true|yes|on)
      echo "true"
      ;;
    0|false|no|off)
      echo "false"
      ;;
    *)
      echo "true"
      ;;
  esac
}

export RUN_API="$(normalize_flag "${RUN_API:-true}")"
export ENABLE_CONVERT="$(normalize_flag "${ENABLE_CONVERT:-true}")"
export ENABLE_CHUNK="$(normalize_flag "${ENABLE_CHUNK:-true}")"
export ENABLE_EMBED="$(normalize_flag "${ENABLE_EMBED:-true}")"
export ENABLE_INDEX="$(normalize_flag "${ENABLE_INDEX:-true}")"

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
