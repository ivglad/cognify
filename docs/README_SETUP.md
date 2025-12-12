# Docwise: установка и запуск

## 1. Общая схема

Проект разворачивается целиком в Docker через `docker compose` и `Makefile` из корня репозитория.
Основные сервисы:

- **nginx** — единая точка входа (HTTP).
- **frontend** — Vue-приложение (Vite dev server в dev, собранный бандл в prod).
- **backend** — Laravel-приложение (админка, бизнес-логика, интеграции).
- **rag** — RAG‑подсистема (FastAPI + воркеры конвейера).
- **db** — PostgreSQL.
- **qdrant** — векторная БД.
- **redis** — очереди/стримы.
- **speech** — сервис синтеза/распознавания речи (Yandex SpeechKit).
- **telegram-bot** — Telegram‑бот, работающий с backend и speech.

Основные сценарии работы:

- первый запуск для разработки — `make init`;
- последующие запуски/остановка — `make up` / `make down`;
- prod‑режим — `make build-prod`, `make up-prod` (при наличии внешнего сервера).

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

- настройки Laravel (APP*\*, LOG*_, CACHE\__, SESSION\_\* и др.);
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

---

## 4. Установка dev-окружения с нуля (Docker)

Все команды выполняются из **корня репозитория**.

### 4.1. Клонирование репозитория

```bash
git clone https://github.com/void-environment/docwise.git
cd docwise
```

### 4.2. Проверка/правка шаблонов окружения (опционально)

При необходимости до запуска можно отредактировать:

- `.env.example` — изменить `RAG_RUNTIME` (например, на `cpu`) и порты `HOST_*`;
- `backend/.env.example` — указать свои значения `APP_URL`, почтовых настроек и др.;
- `rag/.env.example` — режим работы с Hugging Face (`RAG_HF_MODE=offline|online`), лимиты и др.;
- `integrations/*/.env.example` — если планируются интеграции (Yandex, Telegram).

Изменения из `.env.example` будут перенесены в `.env` при выполнении `make init` (через цель `make env`).

### 4.3. Запуск инициализации

```bash
make init
```

Что делает `make init`:

1. Создаёт `.env` файлы из `.env.example` (корень, backend, frontend, rag, telegram, speech/yandex).
2. Прописывает в корневой `.env` значения `HOST_UID` и `HOST_GID` текущего пользователя.
3. Собирает Docker‑образы для всех сервисов (`docker compose build`).
4. Проверяет и при необходимости устанавливает зависимости:
   - PHP‑зависимости backend (composer install);
   - npm‑зависимости frontend (`npm install` внутри контейнера).
5. Поднимает контейнеры (`docker compose up -d`).
6. Генерирует `APP_KEY` Laravel (`php artisan key:generate`).
7. Ожидает готовности БД (PostgreSQL).
8. Прогоняет миграции и сиды базы (`php artisan migrate --force`, `db:seed`).
9. Очищает кеши и пересобирает автодискавери (`php artisan optimize:clear`, `package:discover`).
10. Перезапускает стек (down → up -d).

После успешного выполнения команда завершится без ошибок, а все основные сервисы будут запущены.

### 4.4. Доступ к приложению

По умолчанию (из `.env.example`):

- основное веб‑приложение (nginx + frontend + backend):
  - `http://localhost:8001`
- Adminer (управление PostgreSQL):
  - `http://localhost:8002`
- Qdrant (векторная БД, HTTP API):
  - `http://localhost:8003`

Порт `8001` можно изменить в `.env` через `HOST_FRONTEND_PORT` до запуска контейнеров.

---

## 5. Ежедневная работа (dev)

После того как `make init` уже был выполнен хотя бы один раз, для обычной разработки достаточно следующих команд.

### 5.1. Запуск стека

```bash
make up
```

- проверяет наличие зависимостей (composer/npm);
- поднимает все контейнеры в фоне (`docker compose up -d`).

### 5.2. Остановка стека

```bash
make down
```

- останавливает и удаляет контейнеры (`docker compose down`).

### 5.3. Перезапуск стека

```bash
make restart
```

### 5.4. Полезные команды для backend

- открыть консоль в контейнере backend:

  ```bash
  make backend-console
  ```

- логи backend:

  ```bash
  make backend-logs
  ```

- миграции БД:

  ```bash
  make backend-migrate
  ```

- сиды БД:

  ```bash
  make backend-seed
  ```

- полное обновление схемы + сиды:

  ```bash
  make backend-refresh
  ```

- очистка кешей Laravel:

  ```bash
  make backend-clear
  ```

### 5.5. Полезные команды для frontend

- установка npm‑зависимостей (если нужно вручную):

  ```bash
  make frontend-install
  ```

- логи frontend:

  ```bash
  make frontend-logs
  ```

### 5.6. Логи RAG и других сервисов

Через Docker напрямую, например:

```bash
docker compose logs -f rag
docker compose logs -f db
docker compose logs -f qdrant
```

---

## 6. Переключение RAG на CPU

По умолчанию используется GPU‑режим (`RAG_RUNTIME=gpu`). Для работы на CPU:

1. Остановить стек, если запущен:

   ```bash
   make down
   ```

2. В файле `.env` изменить:

   ```env
   RAG_RUNTIME=cpu
   ```

3. Пересобрать образ RAG (целевой CPU‑вариант):

   ```bash
   make build-rag-cpu
   ```

4. Поднять стек заново:

   ```bash
   make up
   ```

При необходимости вернуться к GPU‑режиму можно через `RAG_RUNTIME=gpu` и `make build-rag-gpu`.

---

## 7. Установка prod‑окружения с нуля (Docker)

Файл `docker-compose.prod.yml` описывает продакшен‑окружение. Основные отличия от dev:

- отдельные prod‑образы (`docwise-*-:prod`);
- отдельные тома для данных (`backend_storage`, `backend_public`, `documents_data`, `audio_data` и др.);
- health‑checks на всех ключевых сервисах;
- логгирование с увеличенными лимитами.

### 7.1. Подготовка кода и `.env`

На целевом сервере (prod):

```bash
git clone https://github.com/void-environment/docwise.git
cd docwise
```

Далее нужно создать `.env` файлы для prod-окружения.

- **Через Make (рекомендуется):**

  ```bash
  make env
  ```

  Эта команда создаст `.env`, `backend/.env`, `frontend/.env`, `rag/.env`, `integrations/telegram/.env`, `integrations/speech/yandex/.env` из соответствующих `.env.example` **без** сборки и запуска контейнеров.

- **Ручное копирование (если `make` недоступен):**

  ```bash
  cp .env.example .env
  cp backend/.env.example backend/.env
  cp frontend/.env.example frontend/.env
  cp rag/.env.example rag/.env
  cp integrations/telegram/.env.example integrations/telegram/.env
  cp integrations/speech/yandex/.env.example integrations/speech/yandex/.env
  ```

После создания файлов обязательно проверьте и измените значения под prod:

- `.env`:
  - `DOCKER_PROJECT_NAME` — имя проекта;
  - `RAG_RUNTIME` — `gpu` или `cpu`;
  - `HOST_FRONTEND_PORT` — внешний порт HTTP (часто `80`);
  - `HOST_ADMINER_PORT`, `HOST_QDRANT_PORT` — по необходимости;
  - `HOST_UID`, `HOST_GID` — UID/GID пользователя, под которым будут монтироваться тома.
- `backend/.env`:
  - `APP_ENV=production`, `APP_DEBUG=false`, `APP_URL=https://...`;
  - `DB_*` — параметры боевой базы данных (или значения по умолчанию для контейнера `db`);
  - ключи и настройки внешних сервисов (Yandex, почта и др.).
- `rag/.env`, `integrations/*.env`:
  - ключи/папки Yandex, режим Hugging Face, лимиты и пр.

### 7.2. Быстрая инициализация prod (init-prod)

После подготовки `.env` (см. 7.1) один из самых простых способов запустить prod-окружение «с нуля» — использовать обёртку:

```bash
make init-prod
```

Эта команда последовательно выполняет:

- `make build-prod` — сборка prod-образов;
- `make up-prod` — запуск prod-стека;
- `make backend-migrate-prod` — прогон миграций в prod;
- `make backend-seed-prod` — прогон сидов в prod.

Для типичного первого деплоя этого достаточно: после успешного выполнения `make init-prod` приложение будет собрано, запущено, а база — инициализирована.

Остальные подпункты раздела 7 описывают более детальный ручной сценарий, когда шаги хочется выполнять по отдельности.

### 7.3. Сборка prod‑образов

```bash
make build-prod
```

- использует `docker-compose.prod.yml`;
- собирает образы `docwise-nginx:prod`, `docwise-frontend:prod`, `docwise-backend:prod`, `docwise-rag:*‑prod`, `docwise-db:prod`, а также `speech` и `telegram-bot`.

### 7.4. Запуск prod‑стека

```bash
make up-prod
```

Для остановки:

```bash
make down-prod
```

Перезапуск:

```bash
make restart-prod
```

Настройка окружения для prod выполняется теми же `.env` файлами, но обычно с другими значениями (базы данных, внешние URL, ключи и т.д.).

После запуска стек будет доступен по адресу `http://<host>:${HOST_FRONTEND_PORT:-80}` (или через внешний обратный прокси/TLS, если он используется).

### 7.5. Миграции и сиды в prod

Если вы не используете `make init-prod` или хотите выполнять шаги вручную, миграции и сиды в prod нужно запускать отдельными командами. В отличие от dev-цели `make init`, в prod-стеке они **не выполняются автоматически**.

#### Первый запуск (инициализация схемы и сидов)

После того как стек поднят (`make up-prod`), выполните:

```bash
make backend-migrate-prod
make backend-seed-prod   # опционально, если нужны сиды
```

- `backend-migrate-prod` — прогоняет миграции в prod-среде (`php artisan migrate --force` внутри `docker-compose.prod.yml`).
- `backend-seed-prod` — прогоняет сиды в prod-среде (`php artisan db:seed --force`).

#### Обновления схемы на проде

При последующих обновлениях версии (новый код, новые миграции):

1. Обновите код на сервере:

   ```bash
   git pull
   ```

2. Пересоберите prod-образы:

   ```bash
   make build-prod
   ```

3. Перезапустите стек:

   ```bash
   make restart-prod
   ```

4. Если появились новые миграции, примените их:

   ```bash
   make backend-migrate-prod
   ```

Для полного пересоздания схемы с сидами в prod (опасная операция, только для контролируемых сценариев) предусмотрена команда:

```bash
make backend-refresh-prod
```

Она выполняет `migrate:fresh --seed --force` внутри прод-окружения.

---

## 8. Интеграции: Yandex и Telegram

### 8.1. Yandex LLM и SpeechKit

Для работы с моделями Yandex необходимо указать в двух файлах (минимум):

- `backend/.env`:
  - `YANDEX_API_KEY`;
  - `YANDEX_FOLDER_ID`.

- `rag/.env`:
  - `YANDEX_API_KEY`;
  - `YANDEX_FOLDER_ID`.

Для сервиса речи:

- `integrations/speech/yandex/.env`:
  - `YANDEX_API_KEY`;
  - `YANDEX_FOLDER_ID`;
  - `AUDIO_DIR=/app/audio` (обычно оставляется по умолчанию).

После изменения значений перезапустите стек:

```bash
make restart
```

### 8.2. Telegram‑бот

В файле `integrations/telegram/.env` задаются:

- `TELEGRAM_BOT_TOKEN` — токен бота из BotFather;
- `BACKEND_API_URL` — адрес backend API (по умолчанию `http://localhost:8001/api`);
- `SPEECHKIT_API_URL` — адрес API сервиса речи (`http://localhost:8002/api/v1`).

После заполнения значений перезапуск стека поднимет контейнер `telegram-bot` с нужной конфигурацией.

---

## 9. Справка по командам Makefile

Для просмотра доступных команд в корне репозитория:

```bash
make help
```

Команда выведет список целей `Makefile` с кратким описанием, включая команды для управления dev/prod‑стеком и полезные утилитарные цели.
