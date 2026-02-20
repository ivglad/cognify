---
name: rag-python
description: Разработка RAG-подсистемы в `rag/` (FastAPI + Redis Streams workers + Qdrant). Используйте, когда задача затрагивает API `/answer/search/ingest`, pipeline-воркеры, чанкинг/эмбеддинги/индексацию, OmegaConf-конфиги, LLM routing и интеграцию с Code Executor.
---

# RAG System Development (Python)

## 1. Ключевой стек

- Python `3.11+`, FastAPI, Pydantic v2.
- Redis Streams pipeline + worker-процессы.
- Qdrant для векторного индекса.
- Конфигурация: OmegaConf (`config/app.yaml`, `config/profiles/*.yaml`).
- В рантайме `rag` запускает API и стадии воркеров через supervisord (один контейнер с конвейером `convertor → chunker → embedder → indexer`).

Опорные файлы:

- `rag/api/routes/*`, `rag/api/services/*`
- `rag/worker/process.py`, `rag/workers/stream.py`
- `rag/workers/convertor.py`, `chunker.py`, `embedder.py`, `indexer.py`

## 2. Reuse-First workflow

1. Найди существующую стадию/сервис, близкую к задаче.
2. Встраивай изменение в текущий pipeline, а не создавай параллельный поток обработки.
3. Добавляй поля в payload и артефакты обратно совместимо.
4. Конфигурируй поведение через OmegaConf, избегай hardcode.

## 3. Надёжность pipeline (обязательно)

- Сохраняй lock-механику на уровне `tenant_id + document_id`.
- Сохраняй корректную обработку retries и DLQ.
- Учитывай отмену через cancel marker.
- Очищай временные артефакты после успешной обработки.
- При изменениях ingestion учитывай текущие контракты `POST /upload`, `POST /ingest`, `GET /jobs/{job_id}`, `POST /jobs/batch`.

## 4. API и производительность

- Не блокируй event loop тяжёлыми синхронными операциями в API-роутах.
- Тяжёлые этапы обработки выполняй в worker-контуре.
- Контролируй размер чанков, батчей и объём промежуточных файлов.
- Не дублируй сериализацию крупных объектов без необходимости.

## 5. Интеграции

- Сохраняй совместимость с backend и integrations при изменении API-контрактов.
- Для `code-executor` учитывай текущий контракт `rag/api/services/code_executor.py`.
- Для LLM routing соблюдай конфиги `LLM_PROXY_BASE_URL`, `LLM_PROXY_API_KEY`.
- Учитывай, что `llm-proxy` также публикуется через nginx (`/api/llm/`), поэтому изменения alias/моделей должны быть обратно совместимы для backend/admin.

## 6. Анти-паттерны

- Параллельные альтернативные пайплайны без связи с текущим stream-процессором.
- Хардкод URL/таймаутов/моделей вне конфигов.
- Потеря контекста трассировки в логах (`tenant_id`, `document_id`, `job_id`, stage).
- Смешивание API-слоя и worker-логики в одном модуле.

## 7. Проверка перед завершением

```bash
cd rag
uv run mypy .
```

Если менялись линтер-правила или импортные зависимости, дополнительно:

```bash
cd rag
uv run ruff check .
```

Минимальный smoke-check, если полная проверка недоступна:

```bash
cd rag
python -m compileall .
```
