---
name: docwise-ops
description: Управление инфраструктурой (DevOps) проекта Docwise. Docker Compose, Makefile, управление сервисами, базами данных и миграциями. Используйте, когда нужно поднять/остановить окружение, посмотреть логи, выполнить миграции/сиды, работать с PostgreSQL/Redis/Qdrant или контейнерами.
---

# Docwise Ops & Infrastructure

Этот навык описывает, как управлять окружением проекта. **Всегда используйте `make`**, где это возможно.

## Архитектура

Проект развернут в Docker Compose и состоит из следующих сервисов:

- **nginx**: Точка входа (порт 8001), проксирует на frontend и backend.
- **frontend**: Vue 3 приложение (dev server или собранная статика).
- **backend**: Laravel 12 приложение (API, админка, воркеры).
- **rag**: Python (FastAPI) сервис для RAG.
- **code-executor**: Сервис изолированного выполнения Python-кода в sandbox.
- **llm-proxy**: OpenAI-совместимый прокси LLM, доступен через nginx по префиксу `/api/llm/`.
- **db**: PostgreSQL (основная БД).
- **qdrant**: Векторная БД.
- **redis**: Очереди и кеш.
- **speech/telegram-bot**: Интеграции.

## Makefile (Основной инструмент)

Не запускайте длинные docker команды вручную. Используйте алиасы:

### Жизненный цикл

- **Запуск**: `make up` (поднимает все контейнеры в фоне).
- **Остановка**: `make down` (останавливает и удаляет контейнеры).
- **Перезапуск**: `make restart`.
- **Инициализация**: `make init` (первый запуск: .env, build, install, key, migrate, seed).

### База данных и Бэкенд

- **Миграции**: `make backend-migrate` (выполняет `artisan migrate --force`).
- **Сиды (Данные)**: `make backend-seed`.
- **Полный сброс БД**: `make backend-refresh` (migrate:fresh + seed).
- **Консоль**: `make backend-console` (bash внутри контейнера backend).
- **Логи**: `make backend-logs`.

### Фронтенд

- **Установка пакетов**: `make frontend-install`.
- **Логи**: `make frontend-logs`.

### Code Executor

- **Сборка sandbox**: `make build-sandbox` (образ для выполнения LLM-кода).
- **Сборка сервиса**: `docker compose build code-executor`.

### Продакшен

Для продакшена используются команды с суффиксом `-prod` (напр., `make up-prod`), которые используют `docker-compose.prod.yml`.

## Дебаг и анализ

- Если сервис не отвечает, проверьте логи: `make backend-logs` или `docker compose logs -f <service_name>`.
- **Access Logs**: Nginx пишет логи в stdout, доступно через `docker compose logs -f nginx`.

## Важные файлы

- `docker-compose.yml`: Описание сервисов для разработки.
- `docker-compose.prod.yml`: Описание сервисов для продакшена.
- `Makefile`: Скрипты автоматизации.
- `.env`: Переменные окружения (генерируется из `.env.example`).
- `integrations/llm-proxy/config.yaml`: Конфигурация `llm-proxy` (создаётся из `integrations/llm-proxy/config.example.yaml`).
- `integrations/code-executor/.env`: Конфигурация `code-executor`.
- `RAG_DATA_VOLUME` (в `integrations/code-executor/.env`): имя volume с данными RAG (например, `docwise-dev_rag_data`).
