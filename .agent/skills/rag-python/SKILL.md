---
name: rag-python
description: Разработка RAG-подсистемы в `rag/` (FastAPI + Redis Streams workers + Qdrant). Используйте, когда задача затрагивает API `/answer/search/ingest`, воркеры конвейера, чанкинг/эмбеддинги/индексацию, конфиги OmegaConf, LLM routing и интеграцию с Code Executor.
---

# RAG System Development (Python)

## 1. Стек

- Python `3.11+`
- FastAPI + Uvicorn
- Pydantic v2
- Redis Streams
- Qdrant
- OmegaConf (`config/app.yaml`, `config/profiles/*.yaml`)
- ML/NLP: Docling, FlagEmbedding, spaCy, pymorphy3, RapidOCR

## 2. Архитектура

### API слой

- Роуты: `rag/api/routes/*` (`answer`, `search`, `ingest`, `documents`, `jobs`, `upload`, `embed`).
- Сервисный слой: `rag/api/services/*`.

### Worker слой

- Оркестрация pipeline: `rag/workers/stream.py`.
- Стадии: `convertor -> chunker -> embedder -> indexer`.
- Результаты стадий сохраняются в артефакты (`normalized.pkl`, `chunks.pkl`, `embedded.pkl`).

### Процессы

- Воркеры поднимаются через `rag/worker/process.py`.
- Для конвертации используется изоляция отдельным процессом (spawn), чтобы снижать риск зависаний/утечек.

## 3. Надёжность пайплайна

- lock на уровне документа (`tenant_id + document_id`) для предотвращения параллельной гонки.
- retries и перевод в DLQ при исчерпании попыток.
- отмена задач через Redis-маркер cancel.
- очистка job-артефактов после успешной индексации.

## 4. LLM routing и Code Executor

- RAG поддерживает вызовы через `llm-proxy` с fallback-сценариями.
- Настройки прокси: `LLM_PROXY_BASE_URL`, `LLM_PROXY_API_KEY`.
- Для вычислительных задач используется клиент `rag/api/services/code_executor.py` (`http://code-executor:8100`).
- Любые изменения контрактов `code-executor` должны быть обратно совместимы.

## 5. Практики разработки

- Строгая типизация (`mypy --strict`).
- Явные pydantic-схемы для API и внутренних payload.
- Не блокируйте event loop тяжёлыми синхронными операциями в API-обработчиках.
- Логи должны позволять трассировать `tenant_id`, `document_id`, `job_id`, стадию и ошибку.

## 6. Производительность

- Контролируйте размер чанков и batch-параметры эмбеддинга.
- Избегайте лишних сериализаций/десериализаций больших объектов.
- Следите за размером артефактов и своевременной очисткой временных директорий.

## 7. Проверка перед завершением

```bash
cd rag
mypy .
```

Или минимум:

```bash
cd rag
python -m compileall .
```

Если меняли API-контракты — проверьте совместимость с backend и integrations.
