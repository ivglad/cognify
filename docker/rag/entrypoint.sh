set -euo pipefail

PREFETCH_ENABLED=${PREFETCH_ENABLED:-1}
PREFETCH_TASKS=${PREFETCH_TASKS:-}
SPACY_MODELS_ENABLED=${SPACY_MODELS_ENABLED:-1}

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

# Загрузка моделей spaCy для NLP-нормализации
case "${SPACY_MODELS_ENABLED,,}" in
  1|true|yes|on)
    echo "[entrypoint] Проверка/загрузка моделей spaCy..."
    python -c "
import spacy
models = ['ru_core_news_md', 'en_core_web_md']
for model in models:
    try:
        spacy.load(model)
        print(f'  {model}: OK (уже загружена)')
    except OSError:
        print(f'  {model}: загрузка...')
        spacy.cli.download(model)
        print(f'  {model}: OK')
" || echo "[entrypoint] Ошибка загрузки моделей spaCy, продолжаем..."
    ;;
  *)
    echo "[entrypoint] Загрузка моделей spaCy отключена"
    ;;
esac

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

# Режим работы с HuggingFace Hub задаётся переменной RAG_HF_MODE
#   offline — после префетча работаем только с локальным кэшем (HF_HUB_OFFLINE=1)
#   online  — разрешаем сетевые запросы во время работы приложения
RAG_HF_MODE=${RAG_HF_MODE:-offline}

case "${RAG_HF_MODE,,}" in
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
