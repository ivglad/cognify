---
name: rag-python
description: Разработка RAG подсистемы (Python/FastAPI). Архитектура пайплайна (Redis Streams), воркеры, ML-компоненты и конфигурация (OmegaConf). Используйте, когда задача относится к `rag/`, FastAPI API, Redis Streams пайплайну, воркерам, чанкингу, эмбеддингам, индексации в Qdrant или конфигам `app.yaml`.
---

# RAG System Development (Python)

## Стек технологий

- **Runtime**: Python 3.11+
- **Framework**: FastAPI (API слой)
- **Config**: OmegaConf (`app.yaml` + profiles)
- **Queue/Messaging**: Redis Streams (основной механизм пайплайна)
- **Vector DB**: Qdrant
- **ML/NLP**: Docling (конвертация), sentence-transformers (эмбеддинг), Spacy/PyMorphy.
- **Libs**: Pydantic v2, Uvicorn, Streamlit (опционально для UI тестов).

## Архитектура: Pipeline & Workers

Система построена как **Event-Driven Pipeline** на базе Redis Streams.
Основные компоненты (`rag/workers/stream.py`):

1.  **ConvertorWorker** (`streams['ingest']` -> `streams['converted']`)
    - Использует `ConvertorWorker` (Docling) для нормализации документов.
    - **Важно**: Запускается в отдельном процессе (`multiprocessing.Process` с контекстом `spawn`) для изоляции утечек памяти и жесткого таймаута (OCR может зависать).
    - Артефакт: `normalized.pkl`.

2.  **ChunkerWorker** (`streams['converted']` -> `streams['chunked']`)
    - Разбивает нормализованный документ на чанки.
    - **Важно**: Проводит валидацию — если чанков 0 или они пустые, выбрасывает ошибку (защита от "битых" PDF).
    - Артефакт: `chunks.pkl`.

3.  **EmbedderWorker** (`streams['chunked']` -> `streams['embedded']`)
    - Генерирует векторные представления.
    - Артефакт: `embedded.pkl`.

4.  **IndexerWorker** (`streams['embedded']` -> Qdrant)
    - Сохраняет векторы в Qdrant.
    - Очищает временные артефакты (`_cleanup_job_dir`) после успеха.

### Механизмы надежности

- **Distributed Locks**: Используется Redis lock (`lock:worker:tenant:doc`) для предотвращения конкурентной обработки одного документа.
- **Retries**: Вшитая логика повторов. Если попытки исчерпаны -> DLQ (`dlq` stream).
- **Artifacts**: Все промежуточные данные хранятся в `RAG_DATA_DIR` (обычно `/app/data/<job_id>`) в формате pickle.
- **Отмена задач**: При удалении документа выставляется Redis-маркер отмены (`dw:t:<tenant_id>:rag:cancel:<document_id>`). Воркеры прекращают обработку и завершают дочерние процессы конвертации для освобождения VRAM.

## Конфигурация (OmegaConf)

- Базовый конфиг: `rag/config/app.yaml`.
- Профили: `rag/config/profiles/*.yaml`.
- Выбор профиля: через переменную окружения `RAG_RUNTIME` (напр., `gpu` или `cpu`).
- Загрузка: `config.get_config()`.

### LLM и маршрутизация моделей

RAG поддерживает маршрутизацию LLM через OpenAI-совместимый прокси (`llm-proxy`) с fallback на Yandex:

- Backend может передать список приоритетных моделей через поле запроса `llm_models` (например, в `/answer`).
- Если `llm_models` задан, RAG пытается вызвать модели через прокси по очереди.
- Если прокси не настроен или модели недоступны, используется fallback-провайдер.

Переменные окружения для прокси:

- `LLM_PROXY_BASE_URL` — base_url OpenAI-совместимого API (например, `http://llm-proxy:8317/v1`).
- `LLM_PROXY_API_KEY` — ключ доступа (Bearer).

Важно: LLM-провайдер для ответа выбирается программно (роутером провайдеров), поэтому секция `llm_provider` в `rag/config/app.yaml` не является единственным источником правды.

## Правила разработки

1.  **Типизация**: Строгая типизация (`mypy --strict`). Используйте `from __future__ import annotations`.
2.  **Асинхронность**: API эндпоинты (`rag/api`) асинхронные. Воркеры синхронные (CPU-bound), но работают в параллельных процессах/потоках.
3.  **Pydantic**: Используйте Pydantic V2 модели для валидации данных API и сообщений.
4.  **Логирование**: Используйте `loguru`.
