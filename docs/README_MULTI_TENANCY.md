# Multi-Tenancy (план реализации)

## 1. Цели и принципы

### 1.1. Цели

- Обслуживать несколько организаций (тенантов) на одном сервере.
- Изоляция данных и ресурсов по `tenant_id` (строка) во всех слоях: Laravel (Postgres), RAG (Qdrant/Redis), файловое хранилище, Telegram.
- Сохранить возможность дальнейшего перехода к физической изоляции (отдельные сервисы/БД/очереди/домен/поддомен) без переписывания бизнес-логики.
- Упростить бэкапы/восстановление по каждому тенанту.

### 1.2. Базовые инварианты (фиксируем)

- **`tenant_id` всегда строка**.
- **Выбор тенанта только из Laravel Auth**: `auth()->user()->tenant_id`.
- **Postgres**: таблицы **не делим** на тенантов, используем `tenant_id` + глобальные scopes.
- **Qdrant**: **коллекция на тенанта**: `tenant_<tenant_id>__chunks`.
- **Redis**:
  - ключи строго неймспейсятся: `dw:t:<tenant_id>:...`
  - **Streams общие**: `dw:streams:rag:<topic>`
- **Файлы**: один общий bind-root на хосте: `/srv/docwise/tenants/<tenant_id>/...`.
- Субдомены **пока не используем**, но структура должна позволять добавить их позже.

---

## 2. Нейминг и структура ресурсов

### 2.1. Redis namespaces

- Префикс проекта: `dw:`
- Префикс тенанта: `dw:t:<tenant_id>:`
- Streams (общие): `dw:streams:rag:<topic>`

Рекомендуемые домены ключей:

- `dw:t:<tenant_id>:rag:dedup:<hash>`
- `dw:t:<tenant_id>:rag:status:<job_id>`
- `dw:t:<tenant_id>:locks:<name>`
- `dw:t:<tenant_id>:rate:<name>`

### 2.2. Qdrant коллекции

- `tenant_<tenant_id>__chunks` — основная коллекция для чанков.
- Правило: один тенант = одна коллекция = простое удаление/бэкап/миграция.

### 2.3. Файловая структура на хосте

Единый root:

- `/srv/docwise/tenants/<tenant_id>/documents/` — исходные документы
- `/srv/docwise/tenants/<tenant_id>/audio/` — аудио
- `/srv/docwise/tenants/<tenant_id>/rag_uploads/` — временные загрузки/артефакты RAG (если нужны)
- `/srv/docwise/tenants/<tenant_id>/exports/` — выгрузки/бэкапы (опционально)

Важно:

- Внутри контейнеров монтировать единый root и использовать относительные пути по `tenant_id`.
- Не смешивать данные разных тенантов в одной директории.

---

## 3. План реализации по компонентам

### 3.1. Laravel Backend (tenant context)

#### 3.1.1. Актуализация модели тенанта

- Убедиться, что `tenant_id` трактуется как строка при передаче в интеграции (RAG/Telegram).
- Если где-то используется `slug`, **не опираться на него** для маршрутизации/изоляции.

#### 3.1.2. Tenant scope и запись `tenant_id`

- Проверить, что для всех моделей с tenant-данными подключён `TenantScope`.
- Проверить, что `BelongsToTenant` корректно выставляет `tenant_id` при создании.
- Для супер-админа определить явный механизм выбора текущего тенанта (например, через UI переключатель, но это отдельная задача). На текущем этапе достаточно поведения «не фильтровать».

#### 3.1.3. RAG интеграция (Backend → RAG)

- Привести к одному сервису (одна реализация RAGService).
- Устранить любые жёстко заданные значения `tenant_id`.
  - Критично: проверить наличие мест, где `tenant_id` задан как `'1'` или аналогичный placeholder.
- Контракт вызовов в RAG:
  - `tenant_id` всегда строка
  - `document_ids` и прочие идентификаторы передаются без смешивания тенантов

#### 3.1.4. LLM ключи/провайдеры per-tenant (на уровне Backend)

Цель: чтобы один тенант мог иметь свой LLM-провайдер/ключи.

Рекомендуемый минимальный подход:

- Добавить в БД таблицу/модель конфигурации провайдеров для тенанта (например, `tenant_llm_settings`).
- В админке/конфиге тенанта хранить:
  - `provider` (например, `yandex`)
  - ключи (`api_key`, `folder_id` и др.)
  - дефолтные параметры (модель, температура и т.п.)
- При вызове RAG из Backend прокидывать `llm_options` (или отдельный блок) с tenant-specific настройками.

Примечание:

- Это не требует немедленного внедрения S3 и не зависит от Redis/Qdrant.

---

### 3.2. RAG сервис (FastAPI)

#### 3.2.1. Redis: общие streams + tenant-aware payload

Фиксируем:

- Стримы общие, например:
  - `dw:streams:rag:ingest`
  - `dw:streams:rag:embed`

Требования:

- Каждый job/message в stream обязательно содержит:
  - `tenant_id` (строка)
  - `document_id` / `job_id`
  - ссылку на файл (URI/путь)

Ключи для дедупликации/локов/прогресса — **строго per-tenant**.

#### 3.2.2. Qdrant: коллекция на тенанта

Цель: заменить модель «одна коллекция + фильтр tenant_id» на «коллекция на тенанта».

Шаги:

- В адаптере Qdrant:
  - вычислять имя коллекции как `tenant_<tenant_id>__chunks`
  - создавать коллекцию лениво (при первом обращении) или через onboarding
  - все операции (upsert/search/delete) направлять в tenant-коллекцию

Миграция (если есть данные в общей коллекции):

- Для каждого тенанта:
  - выгрузить точки по фильтру `tenant_id`
  - залить в новую коллекцию
  - валидация количества/случайных выборок
  - после миграции отключить старую коллекцию

#### 3.2.3. LLM provider: tenant-specific ключи

Поскольку провайдер сейчас берёт ключи из env, best practice на данном этапе:

- Не плодить процессы RAG на тенанта.
- Реализовать поддержку tenant-specific runtime options:
  - провайдер должен уметь принимать ключи/параметры из request (`llm_options`)
  - env остаётся дефолтом (fallback)

Минимальный контракт:

- Backend передаёт `llm_options` в запросе к RAG (у вас это уже есть концептуально).
- RAG прокидывает их в `llm.complete(...)`.
- Провайдер (например, Yandex) использует ключи из runtime options.

---

### 3.3. Telegram integration

- Убедиться, что менеджер ботов использует `tenant_id` как ключ контекста.
- Все запросы к backend должны включать `tenant_id` (где требуется) и backend должен валидировать принадлежность пользователя тенанту.
- Хранение аудио/файлов:
  - писать в `/srv/docwise/tenants/<tenant_id>/audio/...`

---

## 4. Docker / инфраструктура

### 4.1. Bind root для файлов тенантов

- На хосте создать директорию:
  - `/srv/docwise/tenants`
- В docker-compose (prod) смонтировать её в сервисы, которым нужны файлы:
  - `backend`
  - `rag` (если читает исходные документы/артефакты)
  - `telegram-bot` (аудио)

Рекомендация:

- Монтировать root (один bind), а внутри работать с `tenant_id`.

### 4.2. Named volumes для инфраструктурных сервисов

- Postgres: named volume
- Redis: named volume
- Qdrant: named volume
- HF cache/models cache: named volume

Причина:

- Это стандартная практика для контейнерных stateful сервисов.

---

## 5. Бэкапы и восстановление (per-tenant)

### 5.1. Postgres

Минимальная стратегия:

- Бэкап «на тенанта» через дамп данных по `tenant_id` (табличные выборки) либо через отдельные таблицы-экспорты.

Рекомендуемая реализация:

- Скрипт/задача, которая:
  - принимает `tenant_id`
  - делает консистентный экспорт строк по `tenant_id` из ключевых таблиц
  - сохраняет артефакт в `/srv/docwise/tenants/<tenant_id>/exports/...`

### 5.2. Qdrant

- Так как коллекция отдельная:
  - бэкап = снепшот коллекции `tenant_<tenant_id>__chunks`
  - восстановление = restore этой коллекции

### 5.3. Files

- Бэкап каталога:
  - `/srv/docwise/tenants/<tenant_id>/`

---

## 6. Онбординг нового тенанта (автоматизация)

Цель: добавить тенанта без ручных правок инфраструктуры.

### 6.1. Backend

- Создать Tenant запись.
- Создать TelegramBot запись (если авто-создание уже реализовано — проверить).
- Создать/назначить пользователей в этот tenant.

### 6.2. Storage

- Создать директории:
  - `/srv/docwise/tenants/<tenant_id>/documents`
  - `/srv/docwise/tenants/<tenant_id>/audio`
  - `/srv/docwise/tenants/<tenant_id>/rag_uploads` (при необходимости)

### 6.3. Qdrant

- Создать коллекцию `tenant_<tenant_id>__chunks` (опционально заранее; иначе lazy-create).

### 6.4. Проверка

- Smoke тест:
  - загрузка документа
  - индексация
  - поиск/ответ
  - проверка отсутствия пересечения данных с другим tenant

---

## 7. Безопасность (минимально необходимое)

- RAG API должен принимать запросы только от backend (S2S auth):
  - статический API key или mTLS (на будущее)
  - проверка заголовка на стороне RAG

- Backend всегда валидирует:
  - пользователь принадлежит `tenant_id`
  - super-admin ограничения отдельно

---

## 8. Путь к S3/MinIO (отложенное улучшение)

Сейчас S3 не обязателен.

Чтобы не блокировать будущую миграцию:

- В Laravel работать с файлами через `Storage` (disks).
- Нейминг ключей в будущем S3:
  - `tenants/<tenant_id>/documents/...`
  - `tenants/<tenant_id>/audio/...`

Когда появится второй сервер или требование HA:

- Подключить S3 (или MinIO) и переключить disk конфигом.

---

## 9. Acceptance Criteria (критерии готовности)

- Любой запрос/операция, создающая или читающая tenant-данные, работает только в контексте `tenant_id` из auth.
- Redis ключи (кроме streams) строго `dw:t:<tenant_id>:...`.
- Streams общие и содержат `tenant_id` в payload.
- Qdrant хранит данные в `tenant_<tenant_id>__chunks`, нет смешивания коллекций.
- Файлы физически разнесены по `/docwise/tenants/<tenant_id>/...`.
- Есть проверяемый процесс бэкапа/восстановления по одному тенанту (SQL + Qdrant + files).

---

## 10. Статус реализации

### 10.1. Выполненные изменения

#### Laravel Backend

- ✅ `PublishDocumentToRAG` — `tenant_id` берётся из `Document->getTenantIdForRag()`
- ✅ `GenerateAnswerInRAG` — убраны дефолтные значения, `tenantId` обязательный параметр
- ✅ `RAGService` — методы `answer()` и `answerSync()` используют `getCurrentTenantId()` как fallback
- ✅ `ChatHistoryController` — исправлено использование `tenant_id` вместо `telegram_id`
- ✅ `config/services.php` — добавлен `api_key` для S2S аутентификации
- ✅ HTTP вызовы к RAG API передают заголовок `X-API-Key`

#### RAG API

- ✅ Redis streams: `dw:streams:rag:<topic>` (ingest, converted, chunked, embedded, dlq)
- ✅ Redis ключи: `dw:t:<tenant_id>:rag:dedup:<hash>`, `dw:t:<tenant_id>:rag:hash:<doc_id>`, `dw:t:<tenant_id>:rag:idemp:<key>`
- ✅ Redis job ключи: `dw:rag:job:<job_id>`
- ✅ Redis локи воркеров: `dw:t:<tenant_id>:rag:lock:<stage>:<document_id>`
- ✅ Qdrant коллекции per-tenant: `tenant_<tenant_id>__chunks`
- ✅ S2S аутентификация через `X-API-Key` (middleware `S2SAuthMiddleware`)
- ✅ Коллекции создаются автоматически при первом обращении к тенанту

#### Конфигурация

- ✅ `backend/.env.example` — добавлен `RAG_API_KEY`
- ✅ `rag/.env.example` — добавлен `RAG_API_KEY`, обновлены streams naming

#### Docker / Infrastructure

- ✅ `docker-compose.prod.yml` — единый bind mount `/docwise/tenants` для всех данных
- ✅ `.env.example` — добавлен `DATA_ROOT=/docwise`
- ✅ `Makefile` — команда `make init-tenants-dir` создаёт `/docwise/tenants`
- ✅ RAG `ingest.py` — добавлен `/app/uploads/tenants` в разрешённые пути
- ✅ RAG `documents.py` — исправлены Redis-ключи на формат `dw:t:<tenant_id>:rag:*`
- ✅ `GenerateAnswerInRAG` — добавлена передача `X-API-Key`
- ✅ `ChatHistoryController` и `AudioController` — исправлена передача `tenant_id` из пользователя
- ✅ `PublishDocumentToRAG` — путь включает tenant_id: `{tenant_id}/documents/{media_id}/`
- ✅ `TenantPathGenerator` — кастомный PathGenerator для Spatie MediaLibrary
- ✅ `media-library.php` — конфигурация с per-tenant PathGenerator
- ✅ `filesystems.php` — все диски (tenants, documents, audio) указывают на `app/tenants`
- ✅ Telegram voice.py — сохраняет аудио в `{tenant_id}/audio/{telegram_id}/`
- ✅ Speech yandex_stt.py — читает из per-tenant структуры

#### Структура путей в prod (per-tenant)

```
Host: /docwise/tenants/
└── {tenant_id}/
    ├── documents/       # Spatie MediaLibrary файлы
    │   └── {media_id}/
    │       └── filename
    ├── audio/           # Голосовые сообщения Telegram
    │   └── {telegram_id}/
    │       └── uuid.ogg
    └── exports/         # Экспортированные данные

Backend контейнер:
└── /var/www/backend/storage/app/tenants → /docwise/tenants (bind mount)

RAG контейнер:
└── /app/uploads/tenants → /docwise/tenants:ro (bind mount)

Speech контейнер:
└── /app/tenants → /docwise/tenants:ro (bind mount)

Telegram-bot контейнер:
└── /app/tenants → /docwise/tenants (bind mount, write)
```

### 10.2. Ожидающие реализации

- ⏳ UI переключатель тенанта для super-admin
- ⏳ Скрипты бэкапа/восстановления per-tenant

### 10.3. Переменные окружения

| Переменная    | Описание                                | Где используется        |
| ------------- | --------------------------------------- | ----------------------- |
| `RAG_API_KEY` | API ключ для S2S аутентификации         | backend, rag            |
| `DATA_ROOT`   | Корневая директория для данных тенантов | docker-compose.prod.yml |

### 10.4. Breaking Changes

- Redis streams переименованы (требуется очистка или миграция существующих streams)
- Qdrant коллекции теперь per-tenant (требуется миграция данных из общей коллекции)
