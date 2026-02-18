---
name: docwise-ops
description: Операции с инфраструктурой проекта Docwise. Используйте, когда нужно запускать/останавливать окружение, выполнять миграции, смотреть логи, управлять Docker-сервисами, собирать RAG/sandbox и выполнять backup/restore через Makefile.
---

# Docwise Ops & Infrastructure

## 1. Главное правило

Используй `make` как основной интерфейс к инфраструктуре. Прямые `docker compose`/`php artisan` допустимы только если эквивалентной make-цели нет.

## 2. Базовые команды жизненного цикла

- `make init` — полная инициализация окружения.
- `make up`, `make down`, `make restart`, `make build`.
- `make up-prod`, `make down-prod`, `make restart-prod`, `make build-prod`.

Перед операциями проверяй доступные команды через `make help`.

## 3. Backend и база

- `make backend-console`, `make backend-logs`.
- `make backend-migrate`, `make backend-seed`, `make backend-refresh`, `make backend-clear`.
- Для prod: `make backend-migrate-prod`, `make backend-seed-prod`, `make backend-refresh-prod`.

Перед миграциями и сидами убедись, что `backend` запущен.

## 4. Frontend и admin

- `make frontend-install`, `make frontend-logs`.
- `make admin-install`, `make admin-logs`, `make admin-console`.

## 5. RAG и sandbox

- `make build-rag-cpu`, `make build-rag-gpu`.
- `make build-sandbox`.

## 6. Backup/Restore (prod)

- Бэкапы: `make backup-prod`, `make backup-db-prod`, `make backup-tenants-prod`, `make backup-qdrant-prod`.
- Восстановление: `make restore-db-prod BACKUP_FILE=...`, `make restore-tenants-prod BACKUP_FILE=...`.
- Диагностика volumes: `make volumes-list-prod`.

Перед restore проверяй имя файла и понимай, что операция перезаписывает текущие данные.

## 7. Диагностический порядок

1. Проверь статус и конфигурацию (`make help`, `make up`/`make up-prod`).
2. Сними логи нужного сервиса через `make *-logs`.
3. Переходи в консоль контейнера через `make *-console` только после анализа логов.

## 8. Анти-паттерны

- Обход Makefile без причины.
- Запуск потенциально разрушительных команд (`refresh`, restore) без явного подтверждения контекста.
- Изменение инфраструктурных конфигов без синхронизации `.env.example`/шаблонов.

## 9. Ключевые файлы

- `Makefile`
- `docker-compose.yml`, `docker-compose.prod.yml`
- `.env` и сервисные env-файлы
- `integrations/llm-proxy/config.yaml`
