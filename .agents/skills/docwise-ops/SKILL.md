---
name: docwise-ops
description: Операции с инфраструктурой проекта Docwise. Используйте, когда нужно запускать/останавливать окружение, выполнять миграции, смотреть логи, работать с сервисами Docker, собирать RAG/sandbox, делать backup/restore через Makefile.
---

# Docwise Ops & Infrastructure

Главное правило: **используйте `make` как основной интерфейс к инфраструктуре**.

## 1. Сервисы в dev (`docker-compose.yml`)

- `nginx` — единая HTTP-точка входа.
- `frontend` — клиентское Vue-приложение.
- `admin` — React админ-панель (`/dashboard`).
- `backend` — Laravel API.
- `rag` — FastAPI + воркеры пайплайна.
- `db` — PostgreSQL.
- `qdrant` — векторная БД.
- `redis` — стримы/кэш/очереди.
- `speech` — сервис SpeechKit.
- `telegram-bot` — Telegram интеграция.
- `code-executor` — изолированное выполнение Python-кода.
- `llm-proxy` — OpenAI-совместимый прокси.
- `adminer` — UI для БД.

## 2. Базовый жизненный цикл

- `make init` — полная инициализация (env, build, install deps, key, migrate, seed).
- `make up` — запуск окружения.
- `make down` — остановка окружения.
- `make restart` — перезапуск сервисов.
- `make build` — сборка образов.

## 3. Backend и БД

- `make backend-console` — shell в контейнере backend.
- `make backend-logs` — логи backend.
- `make backend-migrate` — миграции.
- `make backend-seed` — сиды.
- `make backend-refresh` — `migrate:fresh --seed`.
- `make backend-clear` — очистка/перестройка кешей.

## 4. Frontend/Admin

- `make frontend-install`, `make frontend-logs`.
- `make admin-install`, `make admin-logs`, `make admin-console`.

## 5. RAG/ML и sandbox

- `make build-rag-cpu` — сборка CPU-образа RAG.
- `make build-rag-gpu` — сборка GPU-образа RAG.
- `make build-sandbox` — сборка sandbox-образа `docwise-sandbox` для `code-executor`.

## 6. Продакшен

Используйте команды с суффиксом `-prod`:

- `make up-prod`, `make down-prod`, `make restart-prod`, `make build-prod`.
- `make backend-migrate-prod`, `make backend-seed-prod`, `make backend-refresh-prod`.

## 7. Backup/Restore (prod)

- `make backup-prod` — полный бэкап.
- `make backup-db-prod`, `make backup-tenants-prod`, `make backup-qdrant-prod`.
- `make restore-db-prod BACKUP_FILE=...`.
- `make restore-tenants-prod BACKUP_FILE=...`.
- `make volumes-list-prod`.

## 8. Правила и анти-паттерны

- Не обходите Makefile прямыми командами `docker compose`/`artisan`, если есть make-цель.
- Перед миграциями/сидами убедитесь, что сервис `backend` запущен.
- Для диагностики используйте сначала `make *-logs`, потом точечные проверки внутри контейнера.

## 9. Важные файлы

- `Makefile`
- `docker-compose.yml`
- `docker-compose.prod.yml`
- `.env`, `backend/.env`, `frontend/.env`, `admin/.env`, `rag/.env`
- `integrations/llm-proxy/config.yaml`
- `integrations/code-executor/.env`
