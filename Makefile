# Проверка наличия зависимостей
.PHONY: deps-check
deps-check: ## Проверка наличия зависимостей и автоматическая доустановка
	@if ! $(DOCKER_COMPOSE) run --rm --no-deps --user app:app --entrypoint sh backend -c "test -f vendor/autoload.php" >/dev/null 2>&1; then \
		echo "$(COLOR_WARNING)PHP-зависимости отсутствуют — выполняю composer install...$(COLOR_RESET)"; \
		$(DOCKER_COMPOSE) run --rm --no-deps --user app:app backend composer install --prefer-dist --no-interaction; \
	fi
	@if ! $(DOCKER_COMPOSE) run --rm --no-deps --entrypoint sh frontend -c "test -x node_modules/.bin/vite" >/dev/null 2>&1; then \
		echo "$(COLOR_WARNING)npm-зависимости фронтенда отсутствуют — выполняю npm install...$(COLOR_RESET)"; \
		$(MAKE) frontend-install; \
	fi
	@if ! $(DOCKER_COMPOSE) run --rm --no-deps --entrypoint sh admin -c "test -x node_modules/.bin/vite" >/dev/null 2>&1; then \
		echo "$(COLOR_WARNING)npm-зависимости admin отсутствуют — выполняю npm install...$(COLOR_RESET)"; \
		$(MAKE) admin-install; \
	fi

.ONESHELL:
.NOTPARALLEL:
default: help;

# Переменные для повторяющихся команд
DOCKER_COMPOSE = docker compose
DOCKER_COMPOSE_EXEC = $(DOCKER_COMPOSE) exec
ARTISAN = $(DOCKER_COMPOSE) exec --user app:app backend php artisan

ENV_TEMPLATE_PAIRS = \
  .env:.env.example \
  rag/.env:rag/.env.example \
  backend/.env:backend/.env.example \
  frontend/.env:frontend/.env.example \
  admin/.env:admin/.env.example \
	integrations/telegram/.env:integrations/telegram/.env.example \
	integrations/speech/yandex/.env:integrations/speech/yandex/.env.example \
	integrations/llm-proxy/config.yaml:integrations/llm-proxy/config.example.yaml \
	integrations/code-executor/.env:integrations/code-executor/.env.example \


# Цвета для вывода
COLOR_RESET = \033[0m
COLOR_INFO = \033[36m
COLOR_SUCCESS = \033[32m
COLOR_WARNING = \033[33m
COLOR_ERROR = \033[31m

define REQUIRE_SERVICE
  if ! $(DOCKER_COMPOSE) ps --services --filter "status=running" | grep -q "^$(1)$$"; then \
    echo "$(COLOR_ERROR)❌ Сервис $(1) не запущен$(COLOR_RESET)"; \
    echo "$(COLOR_INFO)💡 Запустите контейнеры: make up$(COLOR_RESET)"; \
    exit 1; \
  fi
endef

define REQUIRE_SERVICE_PROD
  if ! $(DOCKER_COMPOSE_PROD) ps --services --filter "status=running" | grep -q "^$(1)$$"; then \
    echo "$(COLOR_ERROR)❌ Сервис $(1) не запущен (prod)$(COLOR_RESET)"; \
    echo "$(COLOR_INFO)💡 Запустите контейнеры: make up-prod$(COLOR_RESET)"; \
    exit 1; \
  fi
endef


.PHONY: help
help: ## Информация о доступных командах
	@egrep -h '\s##\s' Makefile | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(COLOR_INFO)%-20s$(COLOR_RESET) %s\n", $$1, $$2}'
	
.PHONY: env
env: ## Установка переменных окружения
	@echo "Установка переменных окружения..."
	@for pair in $(ENV_TEMPLATE_PAIRS); do \
	  dest=$${pair%%:*}; \
	  src=$${pair##*:}; \
	  if [ ! -f "$$dest" ]; then \
	    cp "$$src" "$$dest"; \
	    echo "Создан $$dest"; \
	  else \
	    echo "$$dest уже существует"; \
	  fi; \
	done

.PHONY: init
init: ## Инициализация проекта
	@echo "Инициализация проекта..."
	$(MAKE) env
	@HOST_UID=$$(id -u); HOST_GID=$$(id -g); TMP_FILE=$$(mktemp); \
	 echo "Обновление .env значениями HOST_UID/HOST_GID..."; \
	 if [ -f .env ]; then \
	   grep -v '^HOST_UID=' .env | grep -v '^HOST_GID=' > $$TMP_FILE; \
	   printf 'HOST_UID=%s\nHOST_GID=%s\n' "$$HOST_UID" "$$HOST_GID" >> $$TMP_FILE; \
	   mv $$TMP_FILE .env; \
	 else \
	   printf 'HOST_UID=%s\nHOST_GID=%s\n' "$$HOST_UID" "$$HOST_GID" > .env; \
	 fi
	$(DOCKER_COMPOSE) build
	$(MAKE) deps-check
	$(DOCKER_COMPOSE) up -d
	$(MAKE) backend-key
	@echo "Ожидание готовности БД..."
	@ATTEMPTS=60; \
	until $(DOCKER_COMPOSE) exec -T db sh -lc 'pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" >/dev/null 2>&1'; do \
	  printf "."; \
	  ATTEMPTS=$$((ATTEMPTS-1)); \
	  if [ $$ATTEMPTS -le 0 ]; then \
	    echo ""; \
	    echo "$(COLOR_ERROR)❌ БД не готова (таймаут)$(COLOR_RESET)"; \
	    exit 1; \
	  fi; \
	  sleep 1; \
	done; \
	echo ""; \
	echo "$(COLOR_SUCCESS)✅ БД готова$(COLOR_RESET)"
	$(MAKE) backend-migrate
	$(MAKE) backend-seed
	$(MAKE) backend-clear
	$(DOCKER_COMPOSE) down
	$(DOCKER_COMPOSE) up -d

.PHONY: up
up: ## Создание и запуск контейнеров
	@echo "Создание и запуск контейнеров..."
	$(MAKE) deps-check
	@$(DOCKER_COMPOSE) up -d || (echo "$(COLOR_ERROR)❌ Ошибка при запуске контейнеров$(COLOR_RESET)" && exit 1)

.PHONY: down
down: ## Остановка и удаление контейнеров
	@echo "Остановка и удаление контейнеров..."
	@$(DOCKER_COMPOSE) down || (echo "$(COLOR_ERROR)❌ Ошибка при остановке контейнеров$(COLOR_RESET)" && exit 1)

.PHONY: restart
restart: ## Перезапуск контейнеров
	@echo "Перезапуск контейнеров..."
	@$(DOCKER_COMPOSE) restart

.PHONY: build
build: ## Сборка образов
	@echo "Сборка образов..."
	@$(DOCKER_COMPOSE) build

# Переменная для прод-compose
DOCKER_COMPOSE_PROD = $(DOCKER_COMPOSE) -f docker-compose.prod.yml
ARTISAN_PROD = $(DOCKER_COMPOSE_PROD) exec --user app:app backend php artisan

# Директория для бэкапов
BACKUP_DIR ?= ./backups

# Имя проекта для формирования имён volumes (по умолчанию берётся из имени директории)
COMPOSE_PROJECT ?= $(shell basename $(CURDIR))

.PHONY: init-prod
init-prod: ## Полная инициализация prod-окружения (build + up + миграции + сиды)
	@echo "Полная инициализация prod-окружения..."
	@$(MAKE) build-prod
	@$(MAKE) up-prod
	@sleep 10
	@$(MAKE) backend-migrate-prod
	@$(MAKE) backend-seed-prod
	@$(MAKE) down-prod
	@$(MAKE) up-prod

.PHONY: up-prod
up-prod: ## Запуск контейнеров в прод-режиме
	@echo "Запуск контейнеров (prod)..."
	@$(DOCKER_COMPOSE_PROD) up -d || (echo "$(COLOR_ERROR)❌ Ошибка при запуске контейнеров (prod)$(COLOR_RESET)" && exit 1)

.PHONY: down-prod
down-prod: ## Остановка и удаление контейнеров в прод-режиме
	@echo "Остановка контейнеров (prod)..."
	@$(DOCKER_COMPOSE_PROD) down || (echo "$(COLOR_ERROR)❌ Ошибка при остановке контейнеров (prod)$(COLOR_RESET)" && exit 1)

.PHONY: restart-prod
restart-prod: ## Перезапуск контейнеров в прод-режиме
	@echo "Перезапуск контейнеров (prod)..."
	@$(DOCKER_COMPOSE_PROD) restart

.PHONY: build-prod
build-prod: ## Сборка всех Docker-образов для продакшена
	@echo "Сборка образов для продакшена..."
	@$(DOCKER_COMPOSE_PROD) build

.PHONY: build-rag-cpu
build-rag-cpu: ## Сборка CPU образа RAG
	@echo "Сборка CPU образа RAG..."
	@RAG_RUNTIME=cpu $(DOCKER_COMPOSE) build rag

.PHONY: build-rag-gpu
build-rag-gpu: ## Сборка GPU образа RAG
	@echo "Сборка GPU образа RAG..."
	@RAG_RUNTIME=gpu $(DOCKER_COMPOSE) build rag

.PHONY: build-sandbox
build-sandbox: ## Сборка sandbox образа для Code Executor
	@echo "Сборка sandbox образа..."
	@docker build -t docwise-sandbox:latest -f docker/code-executor/sandbox/Dockerfile .

.PHONY: frontend-logs
frontend-logs: ## Просмотр логов фронтенда
	@$(call REQUIRE_SERVICE,frontend)
	@echo "Логи фронтенда..."
	@$(DOCKER_COMPOSE) logs -f frontend

.PHONY: frontend-install
frontend-install: ## Установка npm-зависимостей фронтенда
	@echo "Установка npm-зависимостей (frontend)..."
	@$(DOCKER_COMPOSE) run --rm --no-deps frontend npm install --no-audit --no-fund

.PHONY: admin-console
admin-console: ## Открытие консоли admin
	@$(call REQUIRE_SERVICE,admin)
	@echo "Открытие консоли admin..."
	@$(DOCKER_COMPOSE) exec admin sh

.PHONY: admin-logs
admin-logs: ## Просмотр логов admin
	@$(call REQUIRE_SERVICE,admin)
	@echo "Логи admin..."
	@$(DOCKER_COMPOSE) logs -f admin

.PHONY: admin-install
admin-install: ## Установка npm-зависимостей admin
	@echo "Установка npm-зависимостей (admin)..."
	@$(DOCKER_COMPOSE) run --rm --no-deps admin npm install --no-audit --no-fund

.PHONY: backend-console
backend-console: ## Открытие консоли бэкенда
	@$(call REQUIRE_SERVICE,backend)
	@echo "Открытие консоли бэкенда..."
	@$(DOCKER_COMPOSE) exec --user app:app backend bash

.PHONY: backend-logs
backend-logs: ## Просмотр логов бэкенда
	@$(call REQUIRE_SERVICE,backend)
	@echo "Логи бэкенда..."
	@$(DOCKER_COMPOSE) logs -f backend

.PHONY: backend-clear
backend-clear: ## Очистка кешей и перегенерация автодискавери
	@$(call REQUIRE_SERVICE,backend)
	@echo "Очистка кешей и пересборка автодискавери..."
	@$(ARTISAN) optimize:clear
	@$(ARTISAN) package:discover --ansi

.PHONY: backend-migrate
backend-migrate: ## Прогон миграций БД
	@$(call REQUIRE_SERVICE,backend)
	@echo "Прогон миграций..."
	@$(ARTISAN) migrate --force

.PHONY: backend-seed
backend-seed: ## Прогон сидов БД
	@$(call REQUIRE_SERVICE,backend)
	@echo "Прогон сидов..."
	@$(ARTISAN) db:seed --force

.PHONY: backend-refresh
backend-refresh: ## Полное обновление схемы БД и сидов
	@$(call REQUIRE_SERVICE,backend)
	@echo "Повторный прогон миграций и сидов..."
	@$(ARTISAN) migrate:fresh --seed --force

.PHONY: backend-migrate-prod
backend-migrate-prod: ## Прогон миграций БД (prod)
	@$(call REQUIRE_SERVICE_PROD,backend)
	@echo "Прогон миграций (prod)..."
	@$(ARTISAN_PROD) migrate --force

.PHONY: backend-seed-prod
backend-seed-prod: ## Прогон сидов БД (prod)
	@$(call REQUIRE_SERVICE_PROD,backend)
	@echo "Прогон сидов (prod)..."
	@$(ARTISAN_PROD) db:seed --force

.PHONY: backend-refresh-prod
backend-refresh-prod: ## Полное обновление схемы БД и сидов (prod)
	@$(call REQUIRE_SERVICE_PROD,backend)
	@echo "Повторный прогон миграций и сидов (prod)..."
	@$(ARTISAN_PROD) migrate:fresh --seed --force

.PHONY: backend-key
backend-key: ## Генерация APP_KEY приложения
	@$(call REQUIRE_SERVICE,backend)
	@echo "Генерация APP_KEY..."
	@$(ARTISAN) key:generate --force

# =============================================================================
# Бэкап и восстановление (production)
# =============================================================================

.PHONY: backup-db-prod
backup-db-prod: ## Бэкап PostgreSQL базы данных (prod)
	@$(call REQUIRE_SERVICE_PROD,db)
	@mkdir -p $(BACKUP_DIR)
	@echo "Создание бэкапа PostgreSQL..."
	@$(DOCKER_COMPOSE_PROD) exec -T db sh -c 'pg_dump -U "$$POSTGRES_USER" "$$POSTGRES_DB"' \
		| gzip > $(BACKUP_DIR)/db_$$(date +%Y%m%d_%H%M%S).sql.gz
	@echo "$(COLOR_SUCCESS)✅ Бэкап БД создан: $(BACKUP_DIR)/db_*.sql.gz$(COLOR_RESET)"

.PHONY: backup-tenants-prod
backup-tenants-prod: ## Бэкап данных тенантов (prod)
	@mkdir -p $(BACKUP_DIR)
	@echo "Создание бэкапа данных тенантов..."
	@docker run --rm \
		-v $(COMPOSE_PROJECT)_tenant_data:/data:ro \
		-v $(PWD)/$(BACKUP_DIR):/backup \
		alpine tar czf /backup/tenants_$$(date +%Y%m%d_%H%M%S).tar.gz -C /data .
	@echo "$(COLOR_SUCCESS)✅ Бэкап тенантов создан: $(BACKUP_DIR)/tenants_*.tar.gz$(COLOR_RESET)"

.PHONY: backup-qdrant-prod
backup-qdrant-prod: ## Бэкап векторной базы Qdrant (prod)
	@mkdir -p $(BACKUP_DIR)
	@echo "Создание бэкапа Qdrant..."
	@docker run --rm \
		-v $(COMPOSE_PROJECT)_qdrant_data:/data:ro \
		-v $(PWD)/$(BACKUP_DIR):/backup \
		alpine tar czf /backup/qdrant_$$(date +%Y%m%d_%H%M%S).tar.gz -C /data .
	@echo "$(COLOR_SUCCESS)✅ Бэкап Qdrant создан: $(BACKUP_DIR)/qdrant_*.tar.gz$(COLOR_RESET)"

.PHONY: backup-prod
backup-prod: ## Полный бэкап всех данных (prod)
	@echo "$(COLOR_INFO)Создание полного бэкапа...$(COLOR_RESET)"
	@$(MAKE) backup-db-prod
	@$(MAKE) backup-tenants-prod
	@$(MAKE) backup-qdrant-prod
	@echo "$(COLOR_SUCCESS)✅ Полный бэкап завершён$(COLOR_RESET)"
	@ls -lh $(BACKUP_DIR)/*.gz 2>/dev/null | tail -10

.PHONY: restore-tenants-prod
restore-tenants-prod: ## Восстановление данных тенантов из бэкапа (BACKUP_FILE=имя_файла.tar.gz)
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "$(COLOR_ERROR)❌ Укажите BACKUP_FILE=имя_архива.tar.gz$(COLOR_RESET)"; \
		echo "$(COLOR_INFO)Доступные бэкапы:$(COLOR_RESET)"; \
		ls -lh $(BACKUP_DIR)/tenants_*.tar.gz 2>/dev/null || echo "  Бэкапы не найдены"; \
		exit 1; \
	fi
	@echo "$(COLOR_WARNING)⚠️  Восстановление перезапишет текущие данные тенантов!$(COLOR_RESET)"
	@read -p "Продолжить? [y/N] " confirm && [ "$$confirm" = "y" ] || exit 1
	@echo "Восстановление из $(BACKUP_FILE)..."
	@docker run --rm \
		-v $(COMPOSE_PROJECT)_tenant_data:/data \
		-v $(PWD)/$(BACKUP_DIR):/backup:ro \
		alpine sh -c "rm -rf /data/* && tar xzf /backup/$(BACKUP_FILE) -C /data"
	@echo "$(COLOR_SUCCESS)✅ Данные тенантов восстановлены$(COLOR_RESET)"

.PHONY: restore-db-prod
restore-db-prod: ## Восстановление БД из бэкапа (BACKUP_FILE=имя_файла.sql.gz)
	@$(call REQUIRE_SERVICE_PROD,db)
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "$(COLOR_ERROR)❌ Укажите BACKUP_FILE=имя_архива.sql.gz$(COLOR_RESET)"; \
		echo "$(COLOR_INFO)Доступные бэкапы:$(COLOR_RESET)"; \
		ls -lh $(BACKUP_DIR)/db_*.sql.gz 2>/dev/null || echo "  Бэкапы не найдены"; \
		exit 1; \
	fi
	@echo "$(COLOR_WARNING)⚠️  Восстановление перезапишет текущую базу данных!$(COLOR_RESET)"
	@read -p "Продолжить? [y/N] " confirm && [ "$$confirm" = "y" ] || exit 1
	@echo "Восстановление из $(BACKUP_FILE)..."
	@gunzip -c $(BACKUP_DIR)/$(BACKUP_FILE) | $(DOCKER_COMPOSE_PROD) exec -T db sh -c 'psql -U "$$POSTGRES_USER" "$$POSTGRES_DB"'
	@echo "$(COLOR_SUCCESS)✅ База данных восстановлена$(COLOR_RESET)"

.PHONY: volumes-list-prod
volumes-list-prod: ## Список и размер volumes (prod)
	@echo "$(COLOR_INFO)Docker volumes для проекта $(COMPOSE_PROJECT):$(COLOR_RESET)"
	@docker volume ls --filter "name=$(COMPOSE_PROJECT)" --format "table {{.Name}}\t{{.Driver}}"
	@echo ""
	@echo "$(COLOR_INFO)Размеры данных:$(COLOR_RESET)"
	@for vol in $$(docker volume ls --filter "name=$(COMPOSE_PROJECT)" -q); do \
		size=$$(docker run --rm -v $$vol:/data alpine sh -c "du -sh /data 2>/dev/null | cut -f1" || echo "N/A"); \
		printf "  %-50s %s\n" "$$vol" "$$size"; \
	done

