# Docwise: описание проекта

Документ описывает проект на уровне архитектуры, модулей и ключевых принципов. Инструкции по установке и запуску вынесены в корневой `README.md`.

## Связанные документы

- Установка и запуск: `../README.md`
- Архитектура RAG: `README_RAG.md`

## 1. Общая схема

Основные сервисы:

- **nginx** — единая точка входа (HTTP).
- **frontend** — Vue-приложение (Vite dev server в dev, собранный бандл в prod).
- **backend** — Laravel-приложение (админка, бизнес-логика, интеграции).
- **rag** — RAG‑подсистема (FastAPI + воркеры конвейера).
- **llm-proxy** — OpenAI‑совместимый прокси LLM (маршрутизация моделей, Management UI).
- **db** — PostgreSQL.
- **qdrant** — векторная БД.
- **redis** — очереди/стримы.
- **speech** — сервис синтеза/распознавания речи (Yandex SpeechKit).
- **telegram-bot** — Telegram‑бот, работающий с backend и speech.

---

## 1.1. Мульти-тенантность (актуальная реализация)

Приложение работает в режиме **multi-tenant**:

- **Tenant (организация)** — модель `Tenant` и таблица `tenants`.
- **Пользователь** привязан к организации через `users.tenant_id`.
- **Супер-админ** (`users.is_super_admin = true`) не ограничен организацией.

### 1.1.1. Изоляция данных в Laravel (Eloquent)

Для моделей доменных данных используется трейт `BelongsToTenant`, который:

- добавляет глобальный scope `TenantScope` (авто-фильтрация по `tenant_id`);
- при создании записи автоматически проставляет `tenant_id` из текущего пользователя (если он есть).

Исключение:

- если пользователь — **супер-админ**, фильтрация по `tenant_id` не применяется.

### 1.1.2. Роли и разрешения (Spatie Permission Teams)

Включён режим `teams` в `backend/config/permission.php`:

- в качестве ключа команды используется `tenant_id` (`team_foreign_key = tenant_id`);
- контекст текущего tenant для Spatie выставляется middleware `SetPermissionTeam`.

Важно:

- супер-админ работает без tenant-контекста (team id = `null`);
- для обычных пользователей `tenant_id` устанавливается автоматически на каждый запрос.

### 1.1.3. Хранение файлов per-tenant (MediaLibrary)

Документы хранятся изолированно по tenant:

- диск MediaLibrary по умолчанию: `tenants` (`backend/config/media-library.php`);
- корневая директория диска: `storage/app/tenants` (`backend/config/filesystems.php`);
- структура путей формируется `TenantPathGenerator`.

### 1.1.4. RAG и tenant_id

RAG-слой получает `tenant_id` от backend и использует его как ключ изоляции:

- tenant обязателен для загрузки/поиска/удаления в RAG API;
- backend по умолчанию берёт `tenant_id` из текущего auth-контекста.

---

## 2. Требования к окружению

Минимальный набор для разработки:

- **Git**;
- **Docker** + **Docker Compose v2** (команда `docker compose`);
- **make** (GNU Make);
- доступ к интернету для скачивания Docker‑образов и ML‑моделей (RAG, Docling, Hugging Face и др.).

Для RAG по умолчанию используется режим **GPU**:

- в файле `.env` переменная `RAG_RUNTIME=gpu` (берётся из `.env.example`);
- для запуска GPU‑режима нужен Docker Runtime с поддержкой GPU (например, `nvidia-container-toolkit`).

Если GPU недоступен, можно перевести RAG в **CPU‑режим**, изменив значение `RAG_RUNTIME` на `cpu` и пересобрав образ RAG (см. ниже).

---

## 3. Файлы конфигурации окружения

Файлы окружения `.env` используются как в dev, так и в prod. На dev они обычно создаются автоматически через `make init`, на prod — через `make env` или ручное копирование файлов из `.env.example`.

Шаблоны:

- корень:
  - `.env.example` → `.env`
- backend (Laravel):
  - `backend/.env.example` → `backend/.env`
- frontend (Vue):
  - `frontend/.env.example` → `frontend/.env`
- RAG:
  - `rag/.env.example` → `rag/.env`
- Telegram‑бот:
  - `integrations/telegram/.env.example` → `integrations/telegram/.env`
- Yandex SpeechKit:
  - `integrations/speech/yandex/.env.example` → `integrations/speech/yandex/.env`
- LLM Proxy:
  - `integrations/llm-proxy/config.example.yaml` → `integrations/llm-proxy/config.yaml`

### 3.1. Корневой `.env`

Файл: `.env` (создаётся из `.env.example`). Ключевые переменные:

- `DOCKER_PROJECT_NAME=docwise` — имя проекта в Docker (идёт в имена контейнеров);
- `RAG_RUNTIME=gpu|cpu` — режим работы RAG (GPU по умолчанию);
- `HOST_FRONTEND_PORT=8001` — внешний порт HTTP (nginx);
- `HOST_BACKEND_PORT=8000` — внутренний порт backend (используется прокси);
- `HOST_ADMINER_PORT=8002` — порт Adminer;
- `HOST_QDRANT_PORT=8003` — порт Qdrant;
- `HOST_UID`, `HOST_GID` — UID/GID текущего пользователя (подставляются автоматически через `make init`).

### 3.2. `backend/.env`

Файл: `backend/.env` (создаётся из `backend/.env.example`). Основное:

- настройки Laravel (APP*\*, LOG*\_, CACHE\_\_, SESSION\_\* и др.);
- PostgreSQL (`DB_*`) — хост `db`, порт `5432` (контейнер базы из `docker-compose.yml`);
- Redis (`REDIS_*`) — хост `redis`;
- URL RAG:
  - `RAG_URL=http://rag:8000` — внутренний адрес сервиса RAG;
- интеграция с Yandex LLM:
  - `YANDEX_API_URL`, `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`;
- интеграция со SpeechKit:
  - `SPEECHKIT_URL=http://speech:8000`, `SPEECHKIT_TIMEOUT`.

### 3.3. `frontend/.env`

Файл: `frontend/.env` (создаётся из `frontend/.env.example`). Основное:

- `VITE_ENABLE_PWA`, `VITE_ENABLE_PWA_DEV` — активация PWA для prod/dev;
- `CHOKIDAR_USEPOLLING`, `CHOKIDAR_INTERVAL` — настройки file‑watcher для Docker/WSL2.

Адрес backend и RAG для фронтенда проксируются через nginx, поэтому дополнительно прописывать URL в этом файле обычно не требуется.

### 3.4. `rag/.env`

Файл: `rag/.env` (создаётся из `rag/.env.example`). Содержит:

- настройки Redis‑стримов (`RAG_REDIS_*`), директорий данных (`RAG_DATA_DIR`, `RAG_UPLOADS_DIR`);
- лимиты загрузок и список поддерживаемых типов файлов (`RAG_UPLOAD_*`);
- параметры реранкера (ONNX‑модель, кэш);
- настройки Hugging Face, spaCy, Docling, RapidOCR;
- размерность эмбеддингов и модель (`VECTOR_DENSE_DIMENSIONS`, `EMBED_MODEL_ID`);
- URL собственного API эмбеддингов для воркеров (`EMBED_API_URL`);
- `YANDEX_API_KEY`, `YANDEX_FOLDER_ID` — для LLM‑провайдера.

### 3.5. Интеграции

- Telegram‑бот (`integrations/telegram/.env`):
  - `TELEGRAM_BOT_TOKEN` — токен бота;
  - `BACKEND_API_URL` — URL API backend, по умолчанию `http://localhost:8001/api`;
  - `SPEECHKIT_API_URL` — URL API сервиса речи, по умолчанию `http://localhost:8002/api/v1`.

- Yandex SpeechKit (`integrations/speech/yandex/.env`):
  - `YANDEX_API_KEY`, `YANDEX_FOLDER_ID` — ключ и каталог в Yandex Cloud;
  - `AUDIO_DIR=/app/audio` — путь до каталога с аудио в контейнере.

- LLM Proxy (`integrations/llm-proxy/config.yaml`):
  - OpenAI‑совместимый API на `:8317` (внутри docker‑сети `http://llm-proxy:8317/`);
  - ключи доступа задаются через `api-keys`;
  - панель/управление — через `remote-management.secret-key` и переменную контейнера `MANAGEMENT_STATIC_PATH`.

LLM Proxy подключён к общему входу через nginx по префиксу `/api/llm/`.

Это позволяет:

- использовать `llm-proxy` как внутреннюю зависимость RAG (маршрутизация моделей);
- при необходимости использовать `llm-proxy` как внешнее API для сторонних клиентов через nginx.

---

## Установка и запуск

Инструкции по установке и запуску находятся в корневом `README.md`.
