# Проверка наличия зависимостей
.PHONY: deps-check
deps-check: ## Проверка наличия зависимостей и автоматическая доустановка
	@if ! $(DOCKER_COMPOSE) run --rm --no-deps --user app:app --entrypoint sh backend -c "test -f vendor/autoload.php" >/dev/null 2>&1; then \
		echo "$(COLOR_WARNING)PHP-зависимости отсутствуют — выполняю composer install...$(COLOR_RESET)"; \
		$(MAKE) backend install; \
	fi
	@if ! $(DOCKER_COMPOSE) run --rm --no-deps --entrypoint sh frontend -c "test -x node_modules/.bin/vite" >/dev/null 2>&1; then \
		echo "$(COLOR_WARNING)npm-зависимости фронтенда отсутствуют — выполняю npm install...$(COLOR_RESET)"; \
		$(MAKE) frontend install; \
	fi

.ONESHELL: ;
.NOTPARALLEL: ;
default: help;

# Переменные для повторяющихся команд
DOCKER_PROJECT = $(shell grep DOCKER_PROJECT_NAME .env | cut -d '=' -f2 2>/dev/null || echo "default")
DOCKER_COMPOSE = docker compose
DOCKER_COMPOSE_EXEC = $(DOCKER_COMPOSE) exec
ARTISAN = $(DOCKER_COMPOSE) exec --user app:app backend php artisan

ENV_TEMPLATE_PAIRS = \
  .env:.env.example \
  .env.prod:.env.prod.example \
  backend/.env:backend/.env.example \
  frontend/.env:frontend/.env.example \
  rag/.env:rag/.env.example \
	integrations/telegram/.env:integrations/telegram/.env.example

# Цвета для вывода
COLOR_RESET = \033[0m
COLOR_INFO = \033[36m
COLOR_SUCCESS = \033[32m
COLOR_WARNING = \033[33m
COLOR_ERROR = \033[31m

# Определение списков доступных команд
define FRONTEND_COMMANDS
  console - Открыть консоль фронтенда
  logs    - Посмотреть логи фронтенда
  dev     - Запуск фронтенда в режиме разработки
  build   - Сборка frontend-образа
  install - Установка npm-зависимостей
endef
export FRONTEND_COMMANDS

define BACKEND_COMMANDS
  console - Открыть консоль бэкенда
  logs    - Посмотреть логи бэкенда
  clear   - Очистка кэша приложения
  migrate - Прогон миграций
  seed    - Прогон сидов
  refresh - Полное обновление схемы БД
  key     - Генерация APP_KEY
  build   - Сборка backend-образа
  install - Установка PHP-зависимостей
endef
export BACKEND_COMMANDS

FRONTEND_KNOWN_ARGS := console logs dev build install
BACKEND_KNOWN_ARGS := console logs clear migrate seed refresh key build install
FRONTEND_CMD :=
FRONTEND_EXTRA_ARGS :=
BACKEND_CMD :=
BACKEND_EXTRA_ARGS :=
define REQUIRE_SERVICE
  if ! $(DOCKER_COMPOSE) ps --services --filter "status=running" | grep -q "^$(1)$$"; then \
    echo "$(COLOR_ERROR)❌ Сервис $(1) не запущен$(COLOR_RESET)"; \
    echo "$(COLOR_INFO)💡 Запустите контейнеры: make up$(COLOR_RESET)"; \
    exit 1; \
  fi
endef

# Получение аргументов командной строки
ifeq (build,$(firstword $(MAKECMDGOALS)))
  # Для build берем первый аргумент после build как имя сервиса
  BUILD_ARGS := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  # Убираем эти цели из обработки, чтобы избежать ошибок "No rule to make target"
  ifneq ($(BUILD_ARGS),)
    $(eval $(BUILD_ARGS):;@:)
  endif
endif

# Обработка аргументов для команд frontend и backend
ifeq (frontend,$(firstword $(MAKECMDGOALS)))
  FRONTEND_CMD := $(word 2,$(MAKECMDGOALS))
  FRONTEND_EXTRA_ARGS := $(wordlist 3,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  ifneq ($(strip $(FRONTEND_CMD)),)
    override MAKECMDGOALS := $(filter-out $(FRONTEND_CMD) $(FRONTEND_EXTRA_ARGS),$(MAKECMDGOALS))
    $(eval $(FRONTEND_CMD):;@:)
  endif
endif

ifeq (backend,$(firstword $(MAKECMDGOALS)))
  BACKEND_CMD := $(word 2,$(MAKECMDGOALS))
  BACKEND_EXTRA_ARGS := $(wordlist 3,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  ifneq ($(strip $(BACKEND_CMD)),)
    override MAKECMDGOALS := $(filter-out $(BACKEND_CMD) $(BACKEND_EXTRA_ARGS),$(MAKECMDGOALS))
    $(eval $(BACKEND_CMD):;@:)
  endif
endif

##############################################################################
# БАЗОВЫЕ КОМАНДЫ
##############################################################################

.PHONY: help
help: ## Информация о доступных командах
	@egrep -h '\s##\s' Makefile | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(COLOR_INFO)%-20s$(COLOR_RESET) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(COLOR_INFO)Доступные подкоманды:$(COLOR_RESET)"
	@echo ""
	@echo "$(COLOR_INFO)frontend [команда]:$(COLOR_RESET)"
	@echo "$$FRONTEND_COMMANDS"
	@echo ""
	@echo "$(COLOR_INFO)backend [команда]:$(COLOR_RESET)"
	@echo "$$BACKEND_COMMANDS"
	@echo ""
	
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
	$(MAKE) backend key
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
	$(MAKE) backend migrate
	$(MAKE) backend seed
	$(MAKE) backend clear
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

.PHONY: up-prod
up-prod: ## Создание и запуск контейнеров в прод-режиме (docker-compose.prod.yml)
	@echo "Создание и запуск контейнеров (prod)..."
	@$(DOCKER_COMPOSE) -f docker-compose.prod.yml up -d --build || (echo "$(COLOR_ERROR)❌ Ошибка при запуске контейнеров (prod)$(COLOR_RESET)" && exit 1)



.PHONY: build-rag-cpu
build-rag-cpu: ## Сборка CPU образа RAG
	@echo "Сборка CPU образа RAG..."
	@RAG_RUNTIME=cpu $(DOCKER_COMPOSE) build rag

.PHONY: build-rag-gpu
build-rag-gpu: ## Сборка GPU образа RAG
	@echo "Сборка GPU образа RAG..."
	@RAG_RUNTIME=gpu $(DOCKER_COMPOSE) build rag

##############################################################################
# ФРОНТЕНД
##############################################################################

.PHONY: frontend
frontend: ## Выполнение команд для фронтенда, использование: make frontend [команда]
	@if [ -z "$(FRONTEND_CMD)" ]; then \
		echo "$(COLOR_ERROR)Требуется указать команду. Использование: make frontend [команда]$(COLOR_RESET)"; \
		echo "Доступные команды:"; \
		echo "$$FRONTEND_COMMANDS"; \
		exit 1; \
	elif [ -n "$(FRONTEND_EXTRA_ARGS)" ]; then \
		echo "$(COLOR_ERROR)Передано слишком много аргументов: $(FRONTEND_CMD) $(FRONTEND_EXTRA_ARGS)$(COLOR_RESET)"; \
		echo "Использование: make frontend [команда]"; \
		exit 1; \
	elif ! printf '%s\n' $(FRONTEND_KNOWN_ARGS) | grep -qx "$(FRONTEND_CMD)"; then \
		echo "$(COLOR_ERROR)Неизвестная команда: $(FRONTEND_CMD)$(COLOR_RESET)"; \
		echo "Доступные команды:"; \
		echo "$$FRONTEND_COMMANDS"; \
		exit 1; \
	else \
		$(MAKE) --no-print-directory frontend-$(FRONTEND_CMD); \
	fi

.PHONY: frontend-console frontend-logs frontend-dev frontend-build frontend-install
frontend-console:
	@$(call REQUIRE_SERVICE,frontend)
	@$(DOCKER_COMPOSE_EXEC) frontend bash

frontend-logs:
	@$(call REQUIRE_SERVICE,frontend)
	@echo "Логи фронтенда..."

frontend-dev:
	@$(call REQUIRE_SERVICE,frontend)
	@echo "Запуск фронтенда в режиме разработки..."
	@$(DOCKER_COMPOSE_EXEC) frontend npm run dev

frontend-build:
	@echo "Сборка frontend-образа..."
	@$(DOCKER_COMPOSE) build frontend

frontend-install:
	@echo "Установка npm-зависимостей (frontend)..."
	@$(DOCKER_COMPOSE) run --rm --no-deps frontend npm install --no-audit --no-fund

##############################################################################
# БЭКЕНД
##############################################################################

.PHONY: backend
backend: ## Выполнение команд для бэкенда, использование: make backend [команда]
	@if [ -z "$(BACKEND_CMD)" ]; then \
		echo "$(COLOR_ERROR)Требуется указать команду. Использование: make backend [команда]$(COLOR_RESET)"; \
		echo "Доступные команды:"; \
		echo "$$BACKEND_COMMANDS"; \
		exit 1; \
	elif [ -n "$(BACKEND_EXTRA_ARGS)" ]; then \
		echo "$(COLOR_ERROR)Передано слишком много аргументов: $(BACKEND_CMD) $(BACKEND_EXTRA_ARGS)$(COLOR_RESET)"; \
		echo "Использование: make backend [команда]"; \
		exit 1; \
	elif ! printf '%s\n' $(BACKEND_KNOWN_ARGS) | grep -qx "$(BACKEND_CMD)"; then \
		echo "$(COLOR_ERROR)Неизвестная команда: $(BACKEND_CMD)$(COLOR_RESET)"; \
		echo "Доступные команды:"; \
		echo "$$BACKEND_COMMANDS"; \
		exit 1; \
	else \
		$(MAKE) --no-print-directory backend-$(BACKEND_CMD); \
	fi

.PHONY: backend-console backend-logs backend-clear backend-migrate backend-seed backend-refresh backend-key backend-build
.PHONY: backend-install
backend-console:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Открытие консоли бэкенда..."
	@$(DOCKER_COMPOSE) exec --user app:app backend bash

backend-logs:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Логи бэкенда..."
	@$(DOCKER_COMPOSE) logs -f backend

backend-clear:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Очистка кешей и пересборка автодискавери..."
	@$(ARTISAN) optimize:clear
	@$(ARTISAN) package:discover --ansi

backend-migrate:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Прогон миграций..."
	@$(ARTISAN) migrate --force

backend-seed:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Прогон сидов..."
	@$(ARTISAN) db:seed --force

backend-refresh:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Повторный прогон миграций и сидов..."
	@$(ARTISAN) migrate:fresh --seed --force

backend-key:
	@$(call REQUIRE_SERVICE,backend)
	@echo "Генерация APP_KEY..."
	@$(ARTISAN) key:generate --force

backend-build:
	@echo "Сборка backend-образа..."
	@$(DOCKER_COMPOSE) build backend

backend-install:
	@echo "Установка PHP-зависимостей (backend)..."
	@$(DOCKER_COMPOSE) run --rm --no-deps --user app:app backend composer install --prefer-dist --no-interaction
