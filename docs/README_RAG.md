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

- `converter`: имя плагина конвертации. По умолчанию `docling` (`rag/convert/docling.py`).
- `chunker`: имя плагина чанкинга. По умолчанию `docling` (`rag/chunk/docling.py`).
  - `tokenizer.model_id`: `google/embeddinggemma-300m` (динамически синхронизируется с лимитом `tokenizer.max_tokens`).
  - `context_limit`: 2048 — верхний лимит текста, включая запас под подсказки.
  - `chunk_tokens`: 512 — целевой размер чанка (регулируется под TEI-лимиты токенов).
  - `token_headroom`: 200 — запас на промпты и служебные токены.
  - `serializer`: Docling-опции постобработки, например `image_placeholder`.
- `embedding_provider`: провайдер эмбеддингов. По умолчанию `tei` (`rag/embed/tei.py`) — контейнер с Hugging Face Text Embeddings Inference, доступный по HTTP (`TEI_BASE_URL`) и использующий модель `google/embeddinggemma-300m`. При включённом `use_sparse=true` дополнительно загружается `fastembed` (например, `Qdrant/bm25`). Локальная альтернатива — `sentence_transformers` (используется при выборе соответствующего имени).
- `vector_db`: адаптер векторной БД (`qdrant`/`infinity`), параметры коллекции/размерности/весов и `fusion` (RRF).
- `normalizer`: нормализация текста (по умолчанию `default`).
- `reranker`: реранк результатов (по умолчанию `passthrough`).
- `llm_provider`: поставщик LLM (по умолчанию `yandex`).

Переменные окружения для кэша моделей (`rag/.env`):
- `HF_HOME=/cache/huggingface`, `HUGGINGFACE_HUB_CACHE=/cache/huggingface`, `SENTENCE_TRANSFORMERS_HOME=/cache/huggingface/sentence-transformers` — единый каталог кэша, примонтирован как volume `hf_cache` во все RAG-сервисы.
- `HF_HUB_ENABLE_HF_TRANSFER=0` — отключает rust-переносчик Hugging Face при проблемах с TLS/прокси.
- `FASTEMBED_CACHE_PATH=/cache/huggingface/fastembed` — кэш моделей fastembed (BM25 и др.) в том же volume.
- Параметры TEI: `TEI_BASE_URL`, `TEI_MODEL_ID`, `TEI_VERIFY_SSL`, `TEI_NORMALIZE` и `TEI_ENDPOINT` — управляют HTTP-доступом Text Embeddings Inference и выбранной моделью. Размерность dense-вектора синхронизируется переменной `VECTOR_DENSE_DIMENSIONS`.

Загрузка и кэш конфигурации выполняет `get_config()` в `rag/config/__init__.py`.

### Прогрев моделей

- Скрипт `rag/cli/warmup.py` предзагружает dense и sparse-модели (SentenceTransformers + FastEmbed) и токенизатор Docling. При выборе TEI-провайдера загрузка SentenceTransformers пропускается — за прогрев отвечает сам сервис TEI. Скрипт запускается в entrypoint `docker/rag/entrypoint.sh` перед стартом `uvicorn` и может быть вызван вручную командой `docker compose run --rm rag python -m rag.cli.warmup`.
- При использовании TEI контейнеру требуется до 4 минут на загрузку модели (во время старта сервис возвращает ошибки 503/422). Перед запросами к RAG убедитесь, что `docker compose logs tei` показывает «Model loaded» или healthcheck `/health` отвечает `200`. Для локальной модели прогрев выполняет CLI.

## Ограничения текущей версии

- **Векторные адаптеры** — Qdrant и Infinity.
- **Провайдеры эмбеддингов** — только Sentence Transformers (google/embeddinggemma-300M, при включённом `use_sparse` возвращает sparse-вектора).
- **LLM провайдеры** — только Yandex.
- **Конвертеры** — только Docling.
- **Чанкеры** — только Docling Hybrid.
- **Нормализаторы** — только `default` (нижний регистр, очистка пунктуации и стемминг RU/EN).
- **Реранкеры** — только Passthrough (без ML-реранкера).
- **Языки** — В основном русский и английский.
- **Форматы документов** — Ограниченный набор форматов (PDF, DOCX, PPTX, XLSX, HTML, Markdown, AsciiDoc, CSV, VTT, XML, изображения, аудио).
- **Масштабирование** — Ограничено возможностями Docker Compose.
- **Безопасность** — Нет аутентификации и авторизации в API.
- **Мониторинг** — Только базовые метрики Prometheus.
- **Хранение** — Только файловая система для артефактов.

## API-слой (`rag/api/`)

- Приложение: `rag/api/__init__.py` — `create_app()` поднимает FastAPI с `root_path` `/api/rag`, `/health` и метрики Prometheus на `/metrics`.
- Маршрутизатор: `rag/api/routes/__init__.py` подключает модули `upload`, `jobs`, `search`, `answer`.
- Схемы: `rag/api/schemas.py` — Pydantic-модели для запросов/ответов.
- Зависимости: `rag/api/deps.py` — настройки, Redis, загрузчики провайдеров/адаптеров через конфиг.

Эндпоинты:

- `POST /upload` (`rag/api/routes/upload.py`)
  - Принимает `multipart/form-data` с `tenant_id`, массивом `files[]` и опциональным JSON `metadata`.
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

Важные зависимости (`rag/api/deps.py`):

- `AppSettings`: настройки потоков Redis (имена стримов, TTL), лимиты поиска.
- `get_embedding_provider()`, `get_vector_db_adapter()`, `get_normalizer()`, `get_reranker()`, `get_llm_provider()` — ленивые синглтоны на основе `app.yaml`.
- `get_redis()` — подключение к Redis.
- `get_pipeline_timings()` — измерение времени обработки запросов для логирования.

## Пайплайн инжеста (воркеры)

Реализация: `rag/workers/`

- Базовые типы и интерфейсы находятся в `rag/core/types.py` и `rag/core/interfaces.py`: `DocumentSource`, `NormalizedDocument`, `Chunk`, `EmbeddedChunk`, `RetrievalResult`, а также SPI `Converter`, `Chunker`, `EmbeddingProvider`, `VectorDBAdapter`, `Normalizer`, `Reranker`, `LLMProvider`.
- Потоковая обработка (`rag/workers/stream.py`):
  - Базовый класс `RedisStreamWorker` реализует обработку Redis Streams через Consumer Groups, публикацию в следующий поток, ретраи и отправку в DLQ.
  - Конкретные воркеры (`ConvertorStreamWorker`, `ChunkerStreamWorker`, `EmbedderStreamWorker`, `IndexerStreamWorker`) наследуются от `RedisStreamWorker` и используют соответствующие классы из `rag/workers/*.py`.
  - В `rag/worker/process.py` есть runner на Trio, запускающий отдельные процессы для стадий `convert`, `chunk`, `embed`, `index` с учётом настроек `workers.concurrency` и управления батчами для эмбеддинга.

### Воркеры

- `ConvertorWorker` (`rag/workers/convertor.py`):
  - Конвертирует `DocumentSource` → `NormalizedDocument` через `load_converter()`.
  - По умолчанию: `docling`.
- `ChunkerWorker` (`rag/workers/chunker.py`):
  - Разбивает `NormalizedDocument` → `Chunk` через `load_chunker()`.
  - По умолчанию: `docling`.
- `EmbedderWorker` (`rag/workers/embedder.py`):
  - Создаёт эмбеддинги `Chunk` → `EmbeddedChunk` через `load_embedding_provider()`.
  - По умолчанию: `sentence-transformers`.
- `IndexerWorker` (`rag/workers/indexer.py`):
  - Индексирует `EmbeddedChunk` → векторная БД через `load_vector_db_adapter()`.
  - По умолчанию: `qdrant`.

В `docker-compose.yml` поднимается один контейнер `rag` с supervisord, который управляет всеми воркерами:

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

- Конвертеры — `rag/convert/__init__.py` (по умолчанию `DoclingConverterPlugin` из `rag/convert/docling.py`).
- Чанкеры — `rag/chunk/__init__.py` (по умолчанию `DoclingHybridChunkerPlugin` из `rag/chunk/docling.py`).
- Провайдер эмбеддингов — `rag/embed/__init__.py` (доступны `SentenceTransformersEmbeddingProvider` и `TEIEmbeddingProvider` в `rag/embed/sentence_transformers.py` и `rag/embed/tei.py`).
- Нормализатор — `rag/normalize/__init__.py` (реализация `DefaultNormalizer` в `rag/normalize/default.py`).
- Реранкер — `rag/rerank/__init__.py` (реализация `PassthroughReranker` в `rag/rerank/passthrough.py`).
- LLM — `rag/llm/__init__.py` (реализация `YandexLLMProvider` в `rag/llm/yandex.py`).

Выбор конкретной реализации и её параметров выполняется через секции `converter`, `chunker`, `embedding_provider`, `normalizer`, `reranker`, `llm_provider` в `rag/config/app.yaml`. Реестры ожидают имя (`name`) или путь к классу; дополнительные опции передаются в конструктор. Все реализации обязаны следовать интерфейсам из `rag/core/interfaces.py`.

## Векторные адаптеры (`rag/adapters/`)

Регистратор: `rag/adapters/__init__.py`.

- `qdrant` → `QdrantVectorDBAdapter` (`rag/index/qdrant.py`)
  - Поддержка dense и опционально sparse-векторов, фильтры по `tenant_id` и метаданным.
  - Гибридный поиск: объединение результатов путём RRF (внутри адаптера).
  - Параметры: `host`, `port`, `collection`, `dense_dim`, `use_sparse`, `dense_weight`, `sparse_weight`, `fusion`.
- `infinity` → `InfinityVectorDBAdapter` (`rag/index/infinity.py`)
  - Табличная схема с полями `tenant_id`, `document_id`, `chunk_id`, `text`, `modality`, `metadata`, `vector`.
  - Поддержка dense-векторов и текстового поиска.
  - Параметры: `host`, `port`, `path`, `database`, `table`, `vector_field`, `text_field`, `metadata_field`, `dense_dim`, `metric`, `batch_size`, `rrf_k`.

Общий контракт адаптера (`VectorDBAdapter`): `upsert(embeddings)` и `hybrid_search(query, tenant_id, limit, plan)`.

Гибридный план (`rag/api/services/search.py`):

- `dense.vector` — вектор запроса (если не передан, рассчитывается по запросу).
- `sparse.vector` — для адаптера Qdrant; рассчитывается при `use_sparse=true` у провайдера эмбеддингов, иначе раздел удаляется.
- `text.query` — для адаптера Infinity; по умолчанию используется исходный `query`, если `plan.text.query` не задан.
- `fusion` — параметры объединения (`type: rrf`, `k`).
- `filters` — произвольные фильтры (минимум `tenant_id`).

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

Сервисы см. `docker-compose.yml`:

- `rag` — единый контейнер с HTTP API и всеми воркерами пайплайна (convert, chunk, embed, index).
- `tei` — обёртка над Hugging Face Text Embeddings Inference (может требовать GPU), отдаёт dense-эмбеддинги через HTTP.
- `qdrant` и/или `infinity` — векторная БД.
- `redis` — стримы событий.
- `nginx` — публичная точка входа.

Тома: `rag_data` для артефактов, `rag_uploads` для оригиналов загрузок, `qdrant_data` для хранения коллекций, `hf_cache` для кэша моделей.

### Запуск

```bash
docker compose up -d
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
    concurrency: 1  # 1–4; зависит от CPU/GPU
  chunk:
    concurrency: 1  # 1–4; зависит от CPU
  embed:
    concurrency: 1  # зависит от GPU/CPU
    batch_size: 8   # 4–64; синхронизировано с embedding_provider
  index:
    concurrency: 1  # 1–4; зависит от CPU и БД
```

**Горизонтальное масштабирование**:

Для горизонтального масштабирования необходимо запустить дополнительные экземпляры RAG-сервиса с отключёнными ненужными компонентами через переменные окружения:

```bash
# Дополнительные экземпляры для эмбеддинга
docker compose run -d --name rag-embedder-2 \
  -e RUN_API=false -e ENABLE_CONVERT=false -e ENABLE_CHUNK=false \
  -e ENABLE_EMBED=true -e ENABLE_INDEX=false \
  rag python -m rag.worker.process --stage=embed

# Дополнительные экземпляры для индексации
docker compose run -d --name rag-indexer-2 \
  -e RUN_API=false -e ENABLE_CONVERT=false -e ENABLE_CHUNK=false \
  -e ENABLE_EMBED=false -e ENABLE_INDEX=true \
  rag python -m rag.worker.process --stage=index
```

### Мониторинг

- Метрики Prometheus: `http://localhost:8001/metrics`.
- Health check: `http://localhost:8001/health`.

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
- `TEI_BASE_URL`, `TEI_MODEL_ID`, `TEI_ENDPOINT`, `TEI_VERIFY_SSL`, `TEI_NORMALIZE` — настройки сервиса Text Embeddings Inference; `VECTOR_DENSE_DIMENSIONS` должно совпадать с размерностью выбранной модели.

Laravel-сервис (`backend/`) — административная/доменных данных часть, интегрируется через HTTP с `rag` и хранит бизнес-данные. На горячем пути поискового запроса не участвует (по текущей архитектуре), что позволяет масштабировать RAG независимо.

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

## Ограничения текущей версии

- **Векторные адаптеры** — Только Qdrant и Infinity.
- **Провайдеры эмбеддингов** — Только Sentence Transformers и FastEmbed.
- **LLM провайдеры** — Только Yandex и Stub.
- **Конвертеры** — Только Docling.
- **Чанкеры** — Только Docling Hybrid.
- **Нормализаторы** — Только lowercase.
- **Реранкеры** — Только Cross-Encoder.
- **Языки** — В основном русский и английский.
- **Форматы документов** — Ограниченный набор форматов (PDF, DOCX, PPTX, XLSX, HTML, Markdown, AsciiDoc, CSV, VTT, XML, изображения, аудио).
- **Масштабирование** — Ограничено возможностями Docker Compose.
- **Безопасность** — Нет аутентификации и авторизации в API.
- **Мониторинг** — Только базовые метрики Prometheus.
- **Хранение** — Только файловая система для артефактов.

## Полезные ссылки в репозитории

- Конфиг: `rag/config/app.yaml`
- API-приложение: `rag/api/__init__.py`
- Схемы API: `rag/api/schemas.py`
- Поиск: `rag/api/services/search.py`
- Пайплайн (воркеры/стримы): `rag/workers/stream.py`
- Плагины Docling: `rag/plugins/convert_docling.py`, `rag/plugins/chunk_docling.py`
- Провайдеры: `rag/providers/*`
- Адаптеры VectorDB: `rag/adapters/*`
- Docker Compose: `docker-compose.yml`
