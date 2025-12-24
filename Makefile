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
	integrations/telegram/.env:integrations/telegram/.env.example \
	integrations/speech/yandex/.env:integrations/speech/yandex/.env.example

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

# Переменная для прод-compose
DOCKER_COMPOSE_PROD = $(DOCKER_COMPOSE) -f docker-compose.prod.yml
ARTISAN_PROD = $(DOCKER_COMPOSE_PROD) exec --user app:app backend php artisan

.PHONY: init-tenants-dir
init-tenants-dir: ## Создание структуры директорий для per-tenant данных
	@echo "Создание структуры директорий для тенантов..."
	@. ./.env 2>/dev/null || true; \
	DATA_ROOT=$${DATA_ROOT:-/docwise}; \
	echo "Корневая директория: $$DATA_ROOT"; \
	sudo mkdir -p "$$DATA_ROOT/tenants"; \
	sudo chown -R $$(id -u):$$(id -g) "$$DATA_ROOT"; \
	chmod 755 "$$DATA_ROOT" "$$DATA_ROOT/tenants"; \
	echo "$(COLOR_SUCCESS)✅ Структура создана: $$DATA_ROOT/tenants$(COLOR_RESET)"

.PHONY: init-prod
init-prod: ## Полная инициализация prod-окружения (build + up + миграции + сиды)
	@echo "Полная инициализация prod-окружения..."
	@$(MAKE) init-tenants-dir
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

.PHONY: frontend-logs
frontend-logs: ## Просмотр логов фронтенда
	@$(call REQUIRE_SERVICE,frontend)
	@echo "Логи фронтенда..."
	@$(DOCKER_COMPOSE) logs -f frontend

.PHONY: frontend-install
frontend-install: ## Установка npm-зависимостей фронтенда
	@echo "Установка npm-зависимостей (frontend)..."
	@$(DOCKER_COMPOSE) run --rm --no-deps frontend npm install --no-audit --no-fund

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
