#!/usr/bin/env bash
set -euo pipefail

PREFETCH_ENABLED=${PREFETCH_ENABLED:-1}
PREFETCH_TASKS=${PREFETCH_TASKS:-}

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

# Prefetch — скачивание моделей в кэш до запуска сервисов
case "${PREFETCH_ENABLED,,}" in
  1|true|yes|on)
    echo "[entrypoint] Prefetch enabled (tasks='${PREFETCH_TASKS}')"
    if ! python -m cli.prefetch; then
      echo "[entrypoint] Prefetch failed, continuing..."
    fi
    ;;
  0|false|no|off)
    echo "[entrypoint] Prefetch disabled"
    ;;
  *)
    echo "[entrypoint] Prefetch enabled by default"
    if ! python -m cli.prefetch; then
      echo "[entrypoint] Prefetch failed, continuing..."
    fi
    ;;
esac

# Включаем оффлайн режим для HuggingFace после префетча,
# если это явно не отключено через переменную окружения
export HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-1}

exec "$@"
