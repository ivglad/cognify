# Docwise RAG: архитектура и принципы

Документ для новых разработчиков. Описывает устройство RAG-подсистемы, ключевые модули, конфигурацию и принципы расширяемости. Frontend не описывается. Backend (Laravel) — кратко.

## Общая картина

- **Внешний вход**: `nginx` публикует HTTP; UI и любые клиенты обращаются к `rag` (FastAPI).
- **RAG API**: `rag/api/` — синхронные эндпоинты для загрузки, поиска и ответа на вопрос.
- **Пайплайн загрузки**: асинхронный конвейер на Redis Streams: `convertor → chunker → embedder → indexer`.
- **Векторная БД**: через адаптеры к `Qdrant` или `Infinity` (`rag/index/`).
- **Провайдеры**: эмбеддинги, нормализатор, реранкер, LLM — в `rag/embed/`, `rag/normalize/`, `rag/rerank/`, `rag/llm/`.
- **Плагины**: конвертация и чанкинг документов — в `rag/convert/` и `rag/chunk/` (Docling по умолчанию).
- **Хранилище артефактов**: файловое в томе `rag_data` (`/app/data`).

```mermaid
flowchart TB
  subgraph Ingress
    NGINX[nginx]
  end
  subgraph API
    RAGAPI[rag (FastAPI)]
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
  RAGAPI -->|/upload → события| REDIS
  REDIS <-->|events| Workers
  W1 --> W2 --> W3 --> W4
  W1 & W2 & W3 & W4 --> DATA
```

## Конфигурация

Файл: `rag/config/app.yaml`

Ключевые секции:

- `converter`: имя плагина конвертации. По умолчанию `docling` (`rag/convert/docling/plugin.py`).
- `chunker`: имя плагина чанкинга. По умолчанию `docling` (`rag/chunk/docling/plugin.py`).
  - `tokenizer.model_id`: берётся из `EMBED_MODEL_ID` (по умолчанию `BAAI/bge-m3`).
  - `tokenizer.max_tokens`: 512.
  - `context_limit`: 768 — общий лимит контекста для Docling-чанкера (см. `rag/config/app.yaml`).
  - `chunk_tokens`: 512 — верхний лимит токенов на объединённый чанк при кастомном мерже.
  - `token_headroom`: 200 — запас для промптов.
  - `serializer`: настройка сериализации Docling-чанков (Markdown-параметры, placeholder картинок и т.д.).
- `embedding_provider`: провайдер эмбеддингов для **API**. По умолчанию `bge_m3` (`rag/embed/bge_m3.py`) — локальная модель `BAAI/bge-m3`, умеет dense и sparse (лексические веса). Размерность dense-вектора задаётся через `VECTOR_DENSE_DIMENSIONS` (по умолчанию `1024`).
- `worker_embedding_provider`: провайдер эмбеддингов для **воркеров**. По умолчанию `http` (`rag/embed/http_client.py`) — воркеры не загружают модель, а вызывают API-эндпоинт `POST /embed`.
- `vector_db`: адаптер векторной БД (`qdrant`/`infinity`) и параметры коллекции/размерности/весов и `fusion`.
- `normalizer`: нормализация текста (по умолчанию `spacy`, см. `rag/normalize/spacy_normalizer.py`).
- `reranker`: реранк результатов (по умолчанию `bge_onnx`, см. `rag/rerank/bge_onnx.py`).
- `llm_provider`: поставщик LLM.

Актуальная реализация LLM в RAG использует маршрутизацию:

- при наличии списка моделей `llm_models` (передаётся из backend) RAG пытается вызвать эти модели через `llm-proxy` (OpenAI‑совместимый API);
- если `llm-proxy` не настроен или все модели недоступны — используется fallback-провайдер (Yandex).

Переменные окружения (см. `rag/.env.example`):

- `HF_HOME=/cache/huggingface`, `HUGGINGFACE_HUB_CACHE=/cache/huggingface` — единый каталог кэша, примонтирован как volume `models_cache`.
- `HF_HUB_ENABLE_HF_TRANSFER=0` — отключает rust-переносчик Hugging Face при проблемах с TLS/прокси.
- `EMBED_MODEL_ID` — идентификатор модели BGE-M3 (по умолчанию `BAAI/bge-m3`).
- `VECTOR_DENSE_DIMENSIONS=1024` — размерность dense-вектора.
- `LLM_PROXY_BASE_URL=http://llm-proxy:8317/v1` — base_url OpenAI‑совместимого API прокси.
- `LLM_PROXY_API_KEY` — ключ доступа к прокси (Bearer).

Загрузка конфигурации выполняется `get_config()` из `rag/config/__init__.py` (импортируется как `from config import get_config`). Профиль подхватывается по переменной `RAG_RUNTIME` (`cpu`/`gpu`) из `rag/config/profiles/`.

## Обновление `libs/docling` (форк)

`Docling` подключён как vendored-исходники в `libs/docling` и устанавливается в RAG-образ при сборке (`uv pip install ./libs/docling`, см. `docker/rag/Dockerfile.*`).

В репозитории используется подход **git subtree**.

Обновление до актуального состояния форка:

```bash
git subtree pull --prefix=libs/docling https://github.com/ivglad/docling.git main --squash
```

После обновления:

- проверьте версию в `libs/docling/pyproject.toml` (`[project].version`);
- при необходимости пересоберите RAG-образ (`make build-rag-gpu` или `make build-rag-cpu`).

## Прогрев моделей

- **Prefetch (скачивание в кэш до старта сервисов)**: выполняется в `docker/rag/entrypoint.sh` через `python -m cli.prefetch` (модуль `rag/cli/prefetch.py`). Управляется переменными `PREFETCH_ENABLED` и `PREFETCH_TASKS`.
- **Warmup (загрузка в память/VRAM)**: выполняется при старте API в lifespan-хуке (`rag/api/__init__.py` вызывает `api.warmup.warmup_all()` из `rag/api/warmup.py`).

## API-слой (`rag/api/`)

- Приложение: `rag/api/__init__.py` — `create_app()` поднимает FastAPI с `root_path` `/api/rag`, liveness `/health`, readiness `/ready` и метрики Prometheus на `/metrics`.
- Маршрутизатор: `rag/api/routes/__init__.py` подключает модули `upload`, `ingest`, `jobs`, `search`, `answer`, `embed`, `documents`.
- Схемы: `rag/api/schemas.py` — Pydantic-модели для запросов/ответов.
- Зависимости: `rag/api/deps.py` — настройки, Redis, загрузчики провайдеров/адаптеров через конфиг.

Эндпоинты:

- `POST /upload` (`rag/api/routes/upload.py`)
  - Принимает `multipart/form-data` с обязательным `tenant_id`, массивом `files[]` и опциональным JSON `metadata`.
  - Сохраняет оригиналы в `RAG_UPLOADS_DIR` атомарно, создаёт отдельный `job_id` на каждый файл и публикует сообщения в стрим.
  - Поддерживает идемпотентность через заголовок `Idempotency-Key` и дедупликацию по SHA256 содержимого.
  - Возвращает `202` и `IngestUploadResponse` с `batch_id` и массивом `DocumentUploadInfo`.
- `GET /jobs/{job_id}` (`rag/api/routes/jobs.py`)
  - Возвращает `JobStatusResponse` (статус и описание текущей стадии/ошибки).
- `POST /jobs/batch` (`rag/api/routes/jobs.py`)
  - Принимает список `job_ids` и возвращает массив статусов в `JobsBatchResponse`.
- `POST /search` (`rag/api/routes/search.py`)
  - Гибридный поиск: нормализация запроса → эмбеддинги → `vector_db.hybrid_search()`.
  - Реализация сервиса: `rag/api/services/search.py`.
- `POST /answer` (`rag/api/routes/answer.py`)
  - Выполняет `search`, реранк (`Reranker`), собирает контекст и вызывает `LLMProvider`.

- `POST /ingest` (`rag/api/routes/ingest.py`)
  - Ставит в очередь **уже существующий файл** по `uri` (поддерживается `file://...` или абсолютный путь).
  - Валидация ограничивает путь разрешёнными директориями (`/app/uploads/documents`, `/app/uploads`).
- `POST /embed` (`rag/api/routes/embed.py`)
  - Внутренний эндпоинт эмбеддингов для воркеров (`worker_embedding_provider`), возвращает dense и опционально sparse.
- `DELETE /documents` (`rag/api/routes/documents.py`)
  - Удаление документов из векторной БД и очистка связанных ключей в Redis; при наличии `document_ids` также удаляет файлы по URI.
  - Формат ключей Redis: `dw:t:<tenant_id>:rag:*`.

Важные зависимости (`rag/api/deps.py`):

- `AppSettings`: настройки потоков Redis (имена стримов, TTL), лимиты поиска.
- `get_embedding_provider()`, `get_vector_db_adapter()`, `get_normalizer()`, `get_reranker()`, `get_llm_provider()` — ленивые синглтоны на основе `app.yaml`.
- `get_redis()` — подключение к Redis.
- `get_pipeline_timings()` — измерение времени обработки запросов для логирования.

## Пайплайн инжеста (воркеры)

Реализация: `rag/workers/` (воркеры стадий) и `rag/worker/process.py` (runner на Trio + Redis Streams).

- Базовые типы и интерфейсы находятся в `rag/core/types.py` и `rag/core/interfaces.py`: `DocumentSource`, `NormalizedDocument`, `Chunk`, `EmbeddedChunk`, `RetrievalResult`, а также SPI `Converter`, `Chunker`, `EmbeddingProvider`, `VectorDBAdapter`, `Normalizer`, `Reranker`, `LLMProvider`.
- Потоковая обработка (`rag/workers/stream.py`):
  - Базовый класс `RedisStreamWorker` реализует обработку Redis Streams через Consumer Groups, публикацию в следующий поток, ретраи и отправку в DLQ.
  - Конкретные воркеры (`ConvertorStreamWorker`, `ChunkerStreamWorker`, `EmbedderStreamWorker`, `IndexerStreamWorker`) наследуются от `RedisStreamWorker` и используют соответствующие классы из `rag/workers/*.py`.
  - В `rag/worker/process.py` реализован runner на Trio, запускаемый в контейнере через supervisord (см. `docker/rag/supervisord.conf`): `python -m worker.process --stage=...`.

### Воркеры

- `ConvertorWorker` (`rag/workers/convertor.py`):
  - Конвертирует `DocumentSource` → `NormalizedDocument` через `load_converter()`.
  - По умолчанию: `docling`.
- `ChunkerWorker` (`rag/workers/chunker.py`):
  - Разбивает `NormalizedDocument` → `Chunk` через `load_chunker()`.
  - По умолчанию: `docling`.
- `EmbedderWorker` (`rag/workers/embedder.py`):
  - Создаёт эмбеддинги `Chunk` → `EmbeddedChunk` через `worker_embedding_provider`.
  - По умолчанию: `http` (вызов `POST /embed` локального API).
- `IndexerWorker` (`rag/workers/indexer.py`):
  - Индексирует `EmbeddedChunk` → векторная БД через `load_vector_db_adapter()`.
  - По умолчанию: `qdrant`.

В `docker-compose.yml` поднимается контейнер `rag` с `supervisord`, который управляет API и всеми стадиями воркеров (см. `docker/rag/supervisord.conf`).

### Конфигурация воркеров

Секция `workers` в `app.yaml`:

- `convert.concurrency`: количество параллельных воркеров конвертации (1-4).
- `chunk.concurrency`: количество параллельных воркеров чанкинга (1-4).
- `embed.concurrency` и `embed.batch_size`: управление эмбеддинг-воркерами.
- `index.concurrency`: количество воркеров индексации (1-4).

### Runtime конфигурация

Секция `runtime` в `app.yaml`:

- `lock_ttl_seconds`: TTL локов стадий для предотвращения дедлока.
- `reclaimer_min_idle_ms` и `reclaimer_interval_seconds`: параметры очистки ресурсов.

## Плагины и провайдеры

Все реестры реализованы через модули верхнего уровня:

- Конвертеры — `rag/convert/__init__.py` (по умолчанию `DoclingConverterPlugin` из `rag/convert/docling/plugin.py`).
- Чанкеры — `rag/chunk/__init__.py` (по умолчанию `DoclingHybridChunkerPlugin` из `rag/chunk/docling/plugin.py`).
- Провайдер эмбеддингов — `rag/embed/__init__.py` (BGE-M3 в `rag/embed/bge_m3.py`, HTTP-клиент в `rag/embed/http_client.py`).
- Нормализатор — `rag/normalize/__init__.py` (реализация `DefaultNormalizer` в `rag/normalize/default.py`).
- Реранкер — `rag/rerank/__init__.py` (реализация `PassthroughReranker` в `rag/rerank/passthrough.py`).
- LLM — `rag/llm/__init__.py`:
  - `openai-proxy` → `OpenAIProxyProvider` (`rag/llm/openai_proxy.py`) — OpenAI‑совместимый прокси.
  - `router` → `LlmRouterProvider` (`rag/llm/router.py`) — маршрутизация моделей через прокси с fallback.
  - `yandex` → `YandexLLMProvider` (`rag/llm/yandex.py`) — fallback (по умолчанию).

Выбор конкретной реализации и её параметров выполняется через секции `converter`, `chunker`, `embedding_provider`, `normalizer`, `reranker`, `llm_provider` в `rag/config/app.yaml`. Реестры ожидают имя (`name`) или путь к классу; дополнительные опции передаются в конструктор. Все реализации обязаны следовать интерфейсам из `rag/core/interfaces.py`.

## Векторные адаптеры (`rag/index/`)

Регистратор: `rag/index/__init__.py`.

- `qdrant` → `QdrantVectorDBAdapter` (`rag/index/qdrant.py`)
  - Поддержка dense и опционально sparse-векторов.
  - Изоляция по tenant реализована через **отдельные коллекции per-tenant**.
  - Формат имени коллекции: `tenant_<tenant_id>__chunks`.
  - Гибридный поиск: объединение результатов путём RRF (внутри адаптера).
  - Параметры: `host`, `port`, `collection`, `dense_dim`, `use_sparse`, `dense_weight`, `sparse_weight`, `fusion`.

Общий контракт адаптера (`VectorDBAdapter`): `upsert(embeddings)` и `hybrid_search(query, tenant_id, limit, plan)`.

Гибридный план (`rag/api/services/search.py`):

- `dense.vector` — вектор запроса (если не передан, рассчитывается по запросу).
- `sparse.vector` — для адаптера Qdrant; рассчитывается при `use_sparse=true` у провайдера эмбеддингов, иначе раздел удаляется.
- `text.query` — для адаптера Infinity; по умолчанию используется исходный `query`, если `plan.text.query` не задан.
- `fusion` — параметры объединения (`type: rrf`, `k`).
- `filters` — произвольные фильтры (например, по метаданным). `tenant_id` передаётся отдельно и используется адаптером для выбора per-tenant неймспейса (например, коллекции в Qdrant).

## Жизненный цикл документа

1. **Загрузка** — `POST /upload` сохраняет файл в `RAG_UPLOADS_DIR`, вычисляет SHA256, проверяет дедупликацию.
2. **Конвертация** — воркер `ConvertorWorker` превращает файл в `NormalizedDocument` (Docling).
3. **Чанкинг** — воркер `ChunkerWorker` разбивает документ на чанки с иерархией.
4. **Эмбеддинг** — воркер `EmbedderWorker` создаёт dense/sparse векторы для каждого чанка.
5. **Индексация** — воркер `IndexerWorker` сохраняет эмбеддинги в векторную БД.
6. **Поиск** — `POST /search` выполняет гибридный поиск по векторной БД.
7. **Ответ** — `POST /answer` использует результаты поиска для генерации ответа через LLM.

Артефакты хранятся в файловой системе:

- Оригиналы: `RAG_UPLOADS_DIR` (по умолчанию `/app/uploads`).
- Промежуточные артефакты: `RAG_DATA_DIR/<job_id>/` (normalized.pkl, chunks.pkl, embedded.pkl) - удаляются после индексации.

Статусы отслеживаются через Redis:

- `job:{job_id}` — JSON с полями `status` и `detail`, обновляемый сервисом `rag/api/services/jobs.py`.
- TTL записей контролируется настройкой `AppSettings.redis_job_ttl_seconds` (`RAG_REDIS_JOB_TTL_SECONDS`, по умолчанию 7 дней).

## Очереди Redis Streams

- **Стримы** — Каждая стадия использует именованные потоки из `rag/api/deps.py`: `ingest:documents → converted:documents → chunked:documents → embedded:documents`, а также `dlq:documents` для ошибок. Лимиты и параметры (maxlen, количество попыток, задержки) настраиваются через `RAG_*` и `AppSettings`.
- **Продюсер** — `POST /upload` из `rag/api/routes/upload.py` публикует отдельное сообщение на каждый файл, присваивая собственный `job_id`, метаданные и `attempt`.
- **Потребители** — Воркеры из `rag/workers/stream.py` (`ConvertorStreamWorker`, `ChunkerStreamWorker`, `EmbedderStreamWorker`, `IndexerStreamWorker`) используют Redis Streams Consumer Groups (по одной группе на стадию), обновляют статусы через `rag/api/services/jobs.py`, сохраняют артефакты в `RAG_DATA_DIR` и публикуют данные в следующий поток.
- **Ретраи и DLQ** — При ошибке сообщение переиздаётся с увеличенным `attempt` и задержкой (`redis_retry_delay_seconds`). Превышение `redis_max_attempts` фиксируется как `error` и переносится в `dlq:documents` вместе с деталями воркера.
- **Параллелизм** — Пайплайн работает как конвейер: пока один документ конвертируется, другой уже может индексироваться. Внутриконтейнерное масштабирование достигается настройкой `concurrency` в `rag/config/app.yaml`. Горизонтальное масштабирование требует запуска дополнительных экземпляров контейнера с отключёнными ненужными компонентами.
- **Множественные документы** — Пакет загрузки распределяется на отдельные сообщения; прогресс job обновляется по мере прохождения каждой стадии. Чанки получают стабильные идентификаторы, поэтому повторная обработка или ретраи не создают дубликатов в выбранной векторной БД.
- **Удержание** — Потоки обрезаются до `redis_stream_maxlen` (approximate trim). Значение следует соотносить с ожидаемым объёмом очереди, чтобы предотвратить преждевременное удаление необработанных сообщений.
- **Очистка артефактов** — После обновления статуса `indexed` воркер индексации удаляет каталог `RAG_DATA_DIR/<job_id>` с промежуточными файлами (`normalized.pkl`, `chunks.pkl`, `embedded.pkl`). Это снижает потребление диска. При необходимости сохранить артефакты для отладки нужно отключить очистку или создать резервную копию до завершения пайплайна.

## Разворачивание (Docker)

Сервисы см. `docker-compose.yml` (dev) и `docker-compose.prod.yml` (prod):

- `rag` — контейнер с HTTP API (FastAPI) и воркерами пайплайна (convert, chunk, embed, index).
- `qdrant` — векторная БД (по умолчанию).
- `redis` — Redis Streams.
- `nginx` — публичная точка входа.

Дополнительно в dev-compose присутствуют `frontend`, `backend`, `db`, `adminer`, а также интеграции (`speech`, `telegram-bot`).

`llm-proxy` поднимается отдельным сервисом и доступен через nginx по префиксу `/api/llm/`.

Важно: адаптер `infinity` поддержан кодом, но сервис Infinity **не поднимается** в текущем `docker-compose.yml` по умолчанию.

Тома: `rag_data` для артефактов, `rag_uploads` для оригиналов загрузок, `qdrant_data` для хранения коллекций, `hf_cache` для кэша моделей.

### Запуск

Рекомендуемый способ для dev:

```bash
make init
```

Повторный запуск без полной инициализации:

```bash
make up
```

### Конфигурация

- Переменные окружения в `rag/.env`.
- Основной конфиг в `rag/config/app.yaml`.

### Масштабирование

**Внутриконтейнерное масштабирование**:

Все воркеры (convert, chunk, embed, index) запускаются в одном контейнере `rag` через supervisord с настраиваемой параллельностью через `rag/config/app.yaml`:

```yaml
workers:
  convert:
    concurrency: 1 # 1–4; зависит от CPU/GPU
  chunk:
    concurrency: 1 # 1–4; зависит от CPU
  embed:
    concurrency: 1 # зависит от GPU/CPU
    batch_size: 8 # 4–64; синхронизировано с embedding_provider
  index:
    concurrency: 1 # 1–4; зависит от CPU и БД
```

**Горизонтальное масштабирование**:

Для горизонтального масштабирования необходимо запустить дополнительные экземпляры RAG-сервиса с отключёнными ненужными компонентами через переменные окружения:

```bash
# Дополнительные экземпляры для эмбеддинга
docker compose run -d --name rag-embedder-2 \
  -e RUN_API=false -e ENABLE_CONVERT=false -e ENABLE_CHUNK=false \
  -e ENABLE_EMBED=true -e ENABLE_INDEX=false \
  rag python -m worker.process --stage=embed

# Дополнительные экземпляры для индексации
docker compose run -d --name rag-indexer-2 \
  -e RUN_API=false -e ENABLE_CONVERT=false -e ENABLE_CHUNK=false \
  -e ENABLE_EMBED=false -e ENABLE_INDEX=true \
  rag python -m worker.process --stage=index
```

### Мониторинг

- При доступе через nginx (dev):
  - `GET /api/rag/health`
  - `GET /api/rag/ready`
  - `GET /api/rag/metrics`

FastAPI Swagger доступен только вне production: `GET /api/rag/docs`.

### Логи

```bash
docker compose logs -f rag
```

Переменные окружения `RAG_*` задаются через `.env` и `rag/.env` (см. `rag/api/deps.py`). Важные:

- `RAG_REDIS_URL`, имена стримов (`RAG_REDIS_*_STREAM`), `RAG_DATA_DIR`.
- `RAG_CONFIG_PATH` — путь к `app.yaml`, если отличается от дефолта.
- `RAG_UPLOADS_DIR` — каталог оригиналов загрузок (по умолчанию `/app/uploads`).
- `RAG_UPLOAD_MAX_SIZE_MB` — лимит размера загружаемого файла (по умолчанию `512`).
- `RAG_UPLOAD_ALLOWED_TYPES` — список разрешённых расширений (через запятую), например:
  `pdf,docx,pptx,xlsx,html,htm,md,asciidoc,adoc,csv,vtt,xml,png,jpg,jpeg,tiff,tif,wav,mp3`.

Примечание: в текущей архитектуре эмбеддинги формируются внутри `rag` (локальная модель в API + HTTP-доступ для воркеров через `/embed`), отдельный сервис TEI в этом репозитории не используется.

Laravel-сервис (`backend/`) — административная/доменных данных часть, интегрируется через HTTP с `rag` и хранит бизнес-данные. На горячем пути поискового запроса не участвует (по текущей архитектуре), что позволяет масштабировать RAG независимо.

## Расширяемость и замена компонентов

Ниже перечислены принципы модульности и порядок действий при замене каждого типа компонента. Все переключения выполняются конфигурацией (`rag/config/app.yaml`) без правок остального кода, при условии соблюдения контрактов SPI.

- **Уровни абстракции и реестры**
  - Реестры загрузки: `rag/convert/__init__.py` (конвертер), `rag/chunk/__init__.py` (чанкер), `rag/embed/__init__.py` (эмбеддинги), `rag/normalize/__init__.py` (нормализатор), `rag/rerank/__init__.py` (реранкер), `rag/llm/__init__.py` (LLM), `rag/index/__init__.py` (VectorDB).
  - Контракты SPI: интерфейсы в `rag/core/interfaces.py`, типы данных — в `rag/core/types.py`.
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
  - Контракты REST стабильны на уровне `rag` (`/upload`, `/jobs/{id}`, `/search`, `/answer`), что позволяет заменить Laravel на другой бекенд без изменения RAG.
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

## Полезные ссылки в репозитории

- Конфиг: `rag/config/app.yaml`
- API-приложение: `rag/api/__init__.py`
- Схемы API: `rag/api/schemas.py`
- Поиск: `rag/api/services/search.py`
- Пайплайн (runner): `rag/worker/process.py` (используется в Docker через supervisord)
- Пайплайн (альтернативная реализация stream worker): `rag/workers/stream.py`
- Плагины Docling: `rag/convert/docling/plugin.py`, `rag/chunk/docling/plugin.py`
- Реестры провайдеров: `rag/embed/__init__.py`, `rag/normalize/__init__.py`, `rag/rerank/__init__.py`, `rag/llm/__init__.py`
- Реестр VectorDB: `rag/index/__init__.py`
- Docker Compose: `docker-compose.yml`

## Примечание про публикацию RAG в prod

В dev nginx подключает `docker/nginx/includes/rag.conf`, который проксирует `/api/rag/` на `rag:8000`.
В текущем prod-конфиге nginx (`docker/nginx/default.prod.conf`) этот include отсутствует, поэтому внешний доступ к `/api/rag/` в prod **не настроен**. Если он нужен, это место требует явной настройки nginx.
