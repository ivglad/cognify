---
name: docwise-ops
description: Операции с инфраструктурой проекта Docwise. Используйте, когда нужно запускать/останавливать окружение, выполнять миграции, смотреть логи, управлять Docker-сервисами, собирать RAG/sandbox и выполнять backup/restore через Makefile.
---

# Docwise Ops & Infrastructure

## 1. Главное правило

Используй `make` как основной интерфейс к инфраструктуре. Прямые `docker compose`/`php artisan` допустимы только если эквивалентной make-цели нет.

## 2. Базовый жизненный цикл

- `make help` — сначала проверь доступные команды.
- `make env` — создаёт env/конфиг-файлы из шаблонов.
- `make init` — полная dev-инициализация (env + build + deps + up + key + migrate + seed + clear).
- `make deps-check` — быстрая проверка/доустановка зависимостей в контейнерах.
- `make up`, `make down`, `make restart`, `make build`.
- Prod-цикл: `make init-prod`, `make up-prod`, `make down-prod`, `make restart-prod`, `make build-prod`.

## 3. Backend и база

- `make backend-console`, `make backend-logs`.
- `make backend-key`, `make backend-clear`.
- `make backend-migrate`, `make backend-seed`, `make backend-refresh`.
- Prod: `make backend-migrate-prod`, `make backend-seed-prod`, `make backend-refresh-prod`.

Перед миграциями/сидами убедись, что сервисы `backend` и `db` запущены.

## 4. Frontend и admin

- `make frontend-install`, `make frontend-logs`.
- `make admin-install`, `make admin-logs`, `make admin-console`.

При изменении lock-файлов ставь зависимости через make-цели, а не вручную в локальной ОС.

## 5. RAG и интеграции

- Сборка RAG: `make build-rag-cpu` или `make build-rag-gpu` (в зависимости от `RAG_RUNTIME`).
- Сборка sandbox: `make build-sandbox`.
- Интеграционные сервисы (`speech`, `telegram-bot`, `code-executor`, `llm-proxy`) поднимаются через `make up`; если для логов нет make-цели, используй `docker compose logs -f <service>`.
- Для `llm-proxy` обязательно синхронизируй `integrations/llm-proxy/config.yaml` и `integrations/llm-proxy/config.example.yaml`.

## 6. Backup/Restore (prod)

- Бэкапы: `make backup-prod`, `make backup-db-prod`, `make backup-tenants-prod`, `make backup-qdrant-prod`.
- Восстановление: `make restore-db-prod BACKUP_FILE=...`, `make restore-tenants-prod BACKUP_FILE=...`.
- Диагностика volumes: `make volumes-list-prod`.

Перед restore проверь имя файла и учитывай, что операция перезаписывает данные.

## 7. Диагностический порядок

1. Проверь конфигурацию и статус (`make help`, `make up`/`make up-prod`).
2. Сними логи нужного сервиса (`make *-logs` или `docker compose logs -f <service>`).
3. Переходи в консоль контейнера (`make *-console`) только после анализа логов.

## 8. Анти-паттерны

- Обход Makefile без причины.
- Запуск потенциально разрушительных команд (`backend-refresh`, restore) без явного контекста.
- Изменение инфраструктурных конфигов без синхронизации шаблонов (`*.example`, `config.example.yaml`).

## 9. Ключевые файлы

- `Makefile`
- `docker-compose.yml`, `docker-compose.prod.yml`
- `.env`, `backend/.env`, `frontend/.env`, `admin/.env`, `rag/.env`
- `integrations/telegram/.env`, `integrations/speech/yandex/.env`, `integrations/code-executor/.env`
- `integrations/llm-proxy/config.yaml`, `integrations/llm-proxy/config.example.yaml`
