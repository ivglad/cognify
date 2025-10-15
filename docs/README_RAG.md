# Docwise RAG: архитектура и принципы

Документ для новых разработчиков. Описывает устройство RAG-подсистемы, ключевые модули, конфигурацию и принципы расширяемости. Frontend не описывается. Backend (Laravel) — кратко.

## Общая картина

- **Внешний вход**: `nginx` публикует HTTP; UI и любые клиенты обращаются к `rag-api` (FastAPI).
- **RAG API**: `rag/api/` — синхронные эндпоинты для инжеста, поиска и ответа на вопрос.
- **Пайплайн инжеста**: асинхронный конвейер на Redis Streams: `convertor → chunker → embedder → indexer`.
- **Векторная БД**: через адаптеры к `Qdrant` или `Infinity` (`rag/adapters/`).
- **Провайдеры**: эмбеддинги, нормализатор, реранкер, LLM — в `rag/providers/`.
- **Плагины**: конвертация и чанкинг документов — в `rag/plugins/` (Docling по умолчанию).
- **Хранилище артефактов**: файловое в томе `rag_data` (`/app/data`), по `job_id`.

```mermaid
flowchart TB
  subgraph Ingress
    NGINX[nginx]
  end
  subgraph API
    RAGAPI[rag-api (FastAPI)]
  end
  subgraph Workers
    W1[convertor]
    W2[chunker]
    W3[embedder]
    W4[indexer]
  end
  VDB[(Vector DB: Qdrant | Infinity)]
  REDIS[(Redis Streams)]
  DATA[(Artifacts: /app/data)]

  NGINX --> RAGAPI
  RAGAPI <-->|/search, /answer| VDB
  RAGAPI -->|/ingest → события| REDIS
  REDIS <-->|events| Workers
  W1 --> W2 --> W3 --> W4
  W1 & W2 & W3 & W4 --> DATA
```

## Конфигурация

Файл: `rag/config/app.yaml`

Ключевые секции:

- `converter`: имя плагина конвертации. По умолчанию `docling` (`rag/plugins/convert_docling.py`).
- `chunker`: имя плагина чанкинга. По умолчанию `docling_hybrid` (`rag/plugins/chunk_docling_hybrid.py`).
- `embedding_provider`: провайдер эмбеддингов. По умолчанию `sentence_transformers` с моделью `intfloat/multilingual-e5-base` и опцией `use_sparse`.
- `vector_db`: адаптер векторной БД (`qdrant`/`infinity`), параметры коллекции/размерности/весов и `fusion` (RRF).
- `normalizer`: нормализация текста (по умолчанию `default`).
- `reranker`: реранк результатов (по умолчанию `passthrough`).
- `llm_provider`: поставщик LLM (по умолчанию `stub`).

Загрузка и кэш конфигурации выполняет `get_config()` в `rag/config/__init__.py`.

## API-слой (`rag/api/`)

- Приложение: `rag/api/__init__.py` — `create_app()` поднимает FastAPI, `/health` и метрики Prometheus на `/metrics`.
- Маршрутизатор: `rag/api/routes/__init__.py` подключает модули `ingest`, `jobs`, `search`, `answer`.
- Схемы: `rag/api/schemas.py` — Pydantic-модели для запросов/ответов.
- Зависимости: `rag/api/deps.py` — настройки, Redis, загрузчики провайдеров/адаптеров через конфиг.

Эндпоинты:

- `POST /ingest` (`rag/api/routes/ingest.py`)
  - Принимает `IngestRequest` (список документов) и публикует сообщения в Redis stream.
  - Возвращает `202` и `job_id`. Статус задачи хранится в Redis (`rag/api/services/jobs.py`).
- `GET /jobs/{job_id}` (`rag/api/routes/jobs.py`)
  - Возвращает `JobStatusResponse` (статус и описание текущей стадии/ошибки).
- `POST /search` (`rag/api/routes/search.py`)
  - Гибридный поиск: нормализация запроса → эмбеддинги → `vector_db.hybrid_search()`.
  - Реализация сервиса: `rag/api/services/search.py`.
- `POST /answer` (`rag/api/routes/answer.py`)
  - Выполняет `search`, реранк (`Reranker`), собирает контекст и вызывает `LLMProvider`.

Важные зависимости (`rag/api/deps.py`):

- `AppSettings`: настройки потоков Redis (имена стримов, TTL), лимиты поиска.
- `get_embedding_provider()`, `get_vector_db_adapter()`, `get_normalizer()`, `get_reranker()`, `get_llm_provider()` — ленивые синглтоны на основе `app.yaml`.
- `get_redis()` — подключение к Redis.

## Пайплайн инжеста (воркеры)

Реализация: `rag/workers/`

- Базовые модели (`rag/workers/common.py`):
  - `DocumentSource`, `NormalizedDocument`, `Chunk`, `EmbeddedChunk`, `RetrievalResult`.
  - SPI-интерфейсы: `Converter`, `Chunker`, `EmbeddingProvider`, `VectorDBAdapter`, `Normalizer`, `Reranker`, `LLMProvider`.
- Потоковая обработка (`rag/workers/stream.py`):
  - Общая основа `RedisStreamWorker` — читает из стрима, пишет в следующий, ретраи, DLQ, курсор.
  - Воркеры стадий:
    - `ConvertorStreamWorker` → сохраняет `normalized.pkl`.
    - `ChunkerStreamWorker` → сохраняет `chunks.pkl`.
    - `EmbedderStreamWorker` → сохраняет `embedded.pkl`.
    - `IndexerStreamWorker` → пишет в VectorDB.
  - Артефакты по пути `/app/data/<job_id>/...` (переменная `RAG_DATA_DIR`, том `rag_data`).
- Рабочие узлы:
  - `rag/workers/convertor.py`: загружает `Converter` из конфигурации.
  - `rag/workers/chunker.py`: загружает `Chunker`.
  - `rag/workers/embedder.py`: вызывает `EmbeddingProvider` и формирует `EmbeddedChunk` (включая опциональный `sparse_vector`).
  - `rag/workers/indexer.py`: вызывает `VectorDBAdapter.upsert()`.

Потоки Redis (см. `rag/api/deps.py`):

- `ingest:documents` → `converted:documents` → `chunked:documents` → `embedded:documents`, DLQ `dlq:documents`.

В `docker-compose.yml` подняты контейнеры-воркеры, выполняющие соответствующие entrypoints:

- `rag-convertor`, `rag-chunker`, `rag-embedder`, `rag-indexer`.

## Плагины (`rag/plugins/`)

Регистратор: `rag/plugins/__init__.py`.

- Конвертеры: `docling` → `DoclingConverterPlugin` (`rag/plugins/convert_docling.py`).
- Чанкер: `docling_hybrid` → `DoclingHybridChunkerPlugin` (`rag/plugins/chunk_docling_hybrid.py`).

Docling-плагины:

- `DoclingConverterPlugin.convert()` — принимает `DocumentSource`, возвращает `NormalizedDocument` с Docling `document` и метаданными/ассетами.
- `DoclingHybridChunkerPlugin.build_chunks()` — режет документ на чанки с UUID `chunk_id`, модальностью и метаданными Docling.

Добавление нового плагина:

- Реализуйте класс, совместимый с `Converter`/`Chunker` из `rag/workers/common.py`.
- Зарегистрируйте в `_PLUGIN_REGISTRY` и укажите `name` в `rag/config/app.yaml`.

## Провайдеры (`rag/providers/`)

Регистратор: `rag/providers/__init__.py`.

- `embedding`: `sentence_transformers` → `SentenceTransformersEmbeddingProvider` (`rag/providers/embeddings_sentence_transformers.py`).
  - Dense: батчевое кодирование, опциональная нормализация.
  - Sparse: простой hashed bag-of-words с размером хэша `sparse_hash_size` (включается опцией `use_sparse`).
- `normalizer`: `default` → `DefaultNormalizer` (`rag/providers/normalizer_default.py`).
  - Нижний регистр, очистка пунктуации, простой стемминг RU/EN.
- `reranker`: `passthrough` → `PassthroughReranker` (обрезает до лимита без перерасчёта).
- `llm`: `stub` → `StubLLMProvider` (возвращает фиксированное сообщение-заглушку).

Добавление нового провайдера:

- Реализуйте интерфейс из `rag/workers/common.py` и зарегистрируйте его строкой вида `"pkg.mod:ClassName"` в `_REGISTRY`.

## Векторные адаптеры (`rag/adapters/`)

Регистратор: `rag/adapters/__init__.py`.

- `qdrant` → `QdrantVectorDBAdapter` (`rag/adapters/vectordb_qdrant.py`)
  - Поддержка dense и опционально sparse-векторов, фильтры по `tenant_id` и метаданным.
  - Гибридный поиск: объединение результатов путём RRF (на стороне приложения).
- `infinity` → `InfinityVectorDBAdapter` (`rag/adapters/vectordb_infinity.py`)
  - Табличная схема с полями `tenant_id`, `document_id`, `chunk_id`, `text`, `modality`, `metadata`, `vector`.
  - Поддержка dense и полнотекстового поиска, `fusion` (RRF) на стороне адаптера.

Общий контракт адаптера (`VectorDBAdapter`): `upsert(embeddings)` и `hybrid_search(query, tenant_id, limit, plan)`.

Гибридный план (`rag/api/services/search.py`):

- `dense.vector` — вектор запроса (если не передан, считается по запросу).
- `sparse.vector` — опционально (если `embedding_provider` умеет sparse).
- `fusion` — параметры объединения (`type: rrf`, `k`).
- `filters` — произвольные фильтры (минимум `tenant_id`).

## Жизненный цикл документа

1. `POST /ingest` с `IngestRequest` (`rag/api/schemas.py`) → документ(ы) попадают в `ingest:documents`.
2. `ConvertorStreamWorker` конвертирует источник в `NormalizedDocument` (Docling).
3. `ChunkerStreamWorker` режет на чанки (`Chunk`).
4. `EmbedderStreamWorker` считает эмбеддинги (`EmbeddedChunk`), опционально sparse.
5. `IndexerStreamWorker` записывает точки в Vector DB.
6. После индексации — доступны `POST /search` и `POST /answer`.

Статусы задач: `queued → converted → chunked → embedded → indexed` (см. `rag/api/services/jobs.py`).

## Очереди Redis Streams

- **[Стримы]** Каждая стадия использует именованные потоки из `rag/api/deps.py`: `ingest:documents → converted:documents → chunked:documents → embedded:documents`, а также `dlq:documents` для ошибок. Лимиты и параметры (maxlen, количество попыток, задержки) настраиваются через `RAG_*` и `AppSettings`.
- **[Продюсер]** `POST /ingest` из `rag/api/routes/ingest.py` публикует отдельное сообщение на каждый документ, добавляя общий `job_id`, метаданные и счётчик `attempt`. Все сообщения одной загрузки разделяют job и далее обрабатываются независимо.
- **[Потребители]** Воркеры из `rag/workers/stream.py` (`ConvertorStreamWorker`, `ChunkerStreamWorker`, `EmbedderStreamWorker`, `IndexerStreamWorker`) читают свои потоки, обновляют статус через `rag/api/services/jobs.py`, сохраняют артефакты в `RAG_DATA_DIR` и при необходимости публикуют сообщение в следующий поток.
- **[Ретраи и DLQ]** При ошибке сообщение переиздаётся с увеличенным `attempt` и задержкой (`redis_retry_delay_seconds`). Превышение `redis_max_attempts` фиксируется как `error` и переносится в `dlq:documents` вместе с деталями воркера.
- **[Параллелизм]** Пайплайн работает как конвейер: пока один документ конвертируется, другой уже может индексироваться. Горизонтальное масштабирование достигается развёртыванием нескольких контейнеров одной роли (см. `docker-compose.yml`), при этом важно поддерживать идемпотентность стадий.
- **[Множественные документы]** Пакет загрузки распределяется на отдельные сообщения; прогресс job обновляется по мере прохождения каждой стадии. Чанки получают стабильные идентификаторы, поэтому повторная обработка или ретраи не создают дубликатов в выбранной векторной БД.
- **[Удержание]** Потоки обрезаются до `redis_stream_maxlen` (approximate trim). Значение следует соотносить с ожидаемым объёмом очереди, чтобы предотвратить преждевременное удаление необработанных сообщений.
- **[Очистка артефактов]** После обновления статуса `indexed` воркер индексации удаляет каталог `RAG_DATA_DIR/<job_id>` с промежуточными файлами (`normalized.pkl`, `chunks.pkl`, `embedded.pkl`). Это снижает потребление диска. При необходимости сохранить артефакты для отладки нужно отключить очистку или создать резервную копию до завершения пайплайна.

## Разворачивание (Docker)

Сервисы см. `docker-compose.yml`:

- `rag-api` — HTTP API.
- `rag-convertor`, `rag-chunker`, `rag-embedder`, `rag-indexer` — воркеры пайплайна.
- `qdrant` и/или `infinity` — векторная БД.
- `redis` — стримы событий.
- `nginx` — публичная точка входа.

Тома: `rag_data` для артефактов, `qdrant_data` для хранения коллекций.

Переменные окружения `RAG_*` задаются через `.env` и `rag/.env` (см. `rag/api/deps.py`). Важные:

- `RAG_REDIS_URL`, имена стримов (`RAG_REDIS_*_STREAM`), `RAG_DATA_DIR`.
- `RAG_CONFIG_PATH` — путь к `app.yaml`, если отличается от дефолта.

## Быстрый старт API

- Инжест:

```bash
curl -X POST http://localhost:8001/api/rag/ingest \
  -H 'Content-Type: application/json' \
  -d '{
    "documents": [
      {
        "document_id": "doc-1",
        "tenant_id": "tenant-1",
        "uri": "file:///app/rag/tmp/bobr.xlsx",
        "content_hash": "<sha256>",
        "metadata": {"source": "demo"}
      }
    ]
  }'
```

- Статус задачи:

```bash
curl http://localhost:8001/api/rag/jobs/<job_id>
```

- Поиск:

```bash
curl -X POST http://localhost:8001/api/rag/search \
  -H 'Content-Type: application/json' \
  -d '{
    "tenant_id": "tenant-1",
    "query": "как работает пайплайн",
    "limit": 10,
    "plan": {"fusion": {"type": "rrf", "k": 60}}
  }'
```

- Ответ с контекстом:

```bash
curl -X POST http://localhost:8001/api/rag/answer \
  -H 'Content-Type: application/json' \
  -d '{
    "tenant_id": "tenant-1",
    "query": "как работает пайплайн",
    "context_limit": 5
  }'
```

Примечание: текущий `LLMProvider` — заглушка (`rag/providers/llm_stub.py`). Для реального ответа требуется подключить провайдера.

### Smoke-тест пайплайна

- **Подготовка**: убедитесь, что контейнеры запущены (`make up`), установлен `jq`, а тестовый файл доступен в `rag/tmp/`. В репозитории уже есть пример `rag/tmp/archive.xlsx`.
- **Команда**: выполняет инжест документа, ожидает статус `indexed`, затем делает поисковый запрос.

```bash
JOB_ID=$(curl -s -X POST http://localhost:8001/api/rag/ingest \
  -H 'Content-Type: application/json' \
  -d '{
    "documents": [
      {
        "document_id": "smoke-doc",
        "tenant_id": "tenant-1",
        "uri": "file:///app/rag/tmp/bobr.xlsx",
        "content_hash": "",
        "metadata": {"source": "smoke-test"}
      }
    ]
  }' | jq -r '.job_id') && \
echo "JOB_ID=$JOB_ID" && \
until STATUS=$(curl -s http://localhost:8001/api/rag/jobs/$JOB_ID | jq -r '.status'); [ "$STATUS" = "indexed" ] || [ "$STATUS" = "error" ]; do \
  echo "job status: $STATUS"; sleep 2; \
done && \
if [ "$STATUS" = "indexed" ]; then \
  curl -s -X POST http://localhost:8001/api/rag/search \
    -H 'Content-Type: application/json' \
    -d '{
      "tenant_id": "tenant-1",
      "query": "smoke test",
      "limit": 3
    }'; \
else \
  echo "job failed" >&2; exit 1; \
fi
```

Результат поиска отображает топовые чанки. Для повторного теста можно удалить индекс или использовать новый `document_id`.

## Кратко о Backend (Laravel)

Laravel-сервис (`backend/`) — административная/доменных данных часть, интегрируется через HTTP с `rag-api` и хранит бизнес-данные. На горячем пути поискового запроса не участвует (по текущей архитектуре), что позволяет масштабировать RAG независимо.

## Расширяемость и замена компонентов

Ниже перечислены принципы модульности и порядок действий при замене каждого типа компонента. Все переключения выполняются конфигурацией (`rag/config/app.yaml`) без правок остального кода, при условии соблюдения контрактов SPI.

- **Уровни абстракции и реестры**

  - Реестры загрузки: `rag/plugins/__init__.py` (конвертер/чанкер), `rag/providers/__init__.py` (эмбеддинги/нормализатор/реранкер/LLM), `rag/adapters/__init__.py` (VectorDB).
  - Контракты SPI: интерфейсы в `rag/workers/common.py` и модели `DocumentSource`, `NormalizedDocument`, `Chunk`, `EmbeddedChunk`, `RetrievalResult`.
  - Выбор реализации: секции `converter`, `chunker`, `embedding_provider`, `vector_db`, `normalizer`, `reranker`, `llm_provider` в `app.yaml`.

- **Замена конвертера документов (Converter)**

  - Совместимость: вход `DocumentSource`, выход `NormalizedDocument` с сериализуемым содержимым и базовыми метаданными.
  - Действия: реализовать совместимый класс, зарегистрировать в реестре плагинов, указать имя в `app.yaml: converter`.

- **Замена чанкинга (Chunker)**

  - Совместимость: формирование последовательности `Chunk` с уникальным `chunk_id`, модальностью и полезными метаданными.
  - Действия: реализовать класс, зарегистрировать, выбрать в `app.yaml: chunker`.

- **Замена провайдера эмбеддингов (EmbeddingProvider)**

  - Совместимость: корректные dense-векторы; при `use_sparse=true` — разрежённые представления, согласованные с выбранным адаптером VectorDB.
  - Действия: выбрать провайдера и его параметры в `app.yaml: embedding_provider`; при необходимости использовать GPU/батчевание.

- **Замена нормализатора (Normalizer)**

  - Совместимость: стабильная нормализация RU/EN без разрушения ключевых сущностей; настраиваемые опции.
  - Действия: выбрать реализацию в `app.yaml: normalizer`.

- **Замена реранкера (Reranker)**

  - Совместимость: принимает `RetrievalResult`, сортирует по релевантности, уважает лимит контекста.
  - Действия: выбрать реализацию в `app.yaml: reranker`; учесть производительность (CPU/GPU).

- **Замена поставщика LLM (LLMProvider)**

  - Совместимость: асинхронная генерация ответа по строковому prompt, опции могут быть заданы в запросе (`answer_options`).
  - Действия: выбрать реализацию в `app.yaml: llm_provider` (например, Yandex/Sber/OpenRouter) и соответствующие параметры/пресеты.

- **Замена векторной БД (VectorDBAdapter)**

  - Совместимость: `upsert()` и `hybrid_search()`; единый план запроса (dense/sparse/weights/fusion/filters) из `rag/api/schemas.py`.
  - Действия: выбрать адаптер в `app.yaml: vector_db` (`qdrant`/`infinity`), задать схему/коллекцию; при миграции выполнить реиндексацию при несовместимости payload.

- **Замена API-обвязки и основного бэкенда**

  - Контракты REST стабильны на уровне `rag-api` (`/ingest`, `/jobs/{id}`, `/search`, `/answer`), что позволяет заменить Laravel на другой бекенд без изменения RAG.
  - Рекомендуется S2S-аутентификация (JWT/JWKS) и единая входная точка через Nginx.

- **Изоляция воркеров и независимое масштабирование**

  - Все стадии связаны через Redis Streams и обмениваются сообщениями с `job_id` и ссылками на артефакты, что позволяет заменять/масштабировать роли по отдельности.

- **Совместимость данных между стадиями**

  - Минимальные требования: сериализуемый `NormalizedDocument`; `Chunk` с текстом, модальностью и метаданными; `EmbeddedChunk` с dense и, при необходимости, sparse-векторами; унифицированный `RetrievalResult`.

- **Управление конфигурацией и версиями**

  - Переключения выполняются через `app.yaml` и переменные `RAG_*`. Контракты SPI/REST — семантическая версияция; ломающие изменения — как мажорные.

- **Проверка качества и регрессии**
  - Контрактные тесты для REST и e2e-сценарии инжеста/поиска/ответа; экспериментальные матрицы по чанкингу/фьюжну/реранку.

## Наблюдаемость и надёжность

- Метрики: Prometheus-метрики на `/metrics` (`prometheus_fastapi_instrumentator`).
- Логи: структурированные логи воркеров в stdout (`logging` в `rag/workers/stream.py`).
- Ретраи и DLQ: управление повторными попытками и очередью мёртвых сообщений в `RedisStreamWorker`.

## Ограничения текущей версии

- `LLMProvider` — заглушка.
- Реранк — проходной (`passthrough`).
- Sparse-вектора — упрощённые (hashed BoW) на стороне эмбеддингов.
- Артефакты этапов сохраняются в pickle-файлы — просто и быстро, но не оптимально для долгосрочного хранения.

## Полезные ссылки в репозитории

- Конфиг: `rag/config/app.yaml`
- API-приложение: `rag/api/__init__.py`
- Схемы API: `rag/api/schemas.py`
- Поиск: `rag/api/services/search.py`
- Пайплайн (воркеры/стримы): `rag/workers/stream.py`
- Плагины Docling: `rag/plugins/convert_docling.py`, `rag/plugins/chunk_docling_hybrid.py`
- Провайдеры: `rag/providers/*`
- Адаптеры VectorDB: `rag/adapters/*`
- Docker Compose: `docker-compose.yml`
