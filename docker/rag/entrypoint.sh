#!/bin/sh
set -eu

PREFETCH_ENABLED=${PREFETCH_ENABLED:-1}
PREFETCH_TASKS=${PREFETCH_TASKS:-}
SPACY_MODELS_ENABLED=${SPACY_MODELS_ENABLED:-1}

normalize_flag() {
  raw_value=${1:-true}
  raw_value=$(printf '%s' "$raw_value" | tr '[:upper:]' '[:lower:]')
  case "$raw_value" in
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
case "$(printf '%s' "${PREFETCH_ENABLED:-1}" | tr '[:upper:]' '[:lower:]')" in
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

# Режим работы с HuggingFace Hub задаётся переменной RAG_HF_MODE
#   offline — после префетча работаем только с локальным кэшем (HF_HUB_OFFLINE=1)
#   online  — разрешаем сетевые запросы во время работы приложения
RAG_HF_MODE=${RAG_HF_MODE:-offline}

case "$(printf '%s' "${RAG_HF_MODE}" | tr '[:upper:]' '[:lower:]')" in
  offline)
    export HF_HUB_OFFLINE=1
    ;;
  online)
    unset HF_HUB_OFFLINE || true
    ;;
  *)
    # Неизвестный режим — по умолчанию offline
    export HF_HUB_OFFLINE=1
    ;;
esac

exec "$@"
