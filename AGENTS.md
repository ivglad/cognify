# AGENTS.md

Этот файл содержит инструкции для всех AI-агентов, работающих с данным проектом.

## Основные правила

**ОБЯЗАТЕЛЬНО** изучите и применяйте "Конституцию проекта" перед началом работы:

- [Навык: Project Guidelines](.windsurf/skills/project-guidelines/SKILL.md) — Язык (Русский), Commit Convention, Clean Code.

## Кратко о структуре проекта

- `backend/` — Laravel (бизнес-логика, API, Filament)
- `frontend/` — Vue 3 (UI)
- `rag/` — Python (RAG/поиск/воркеры)
- `integrations/` — интеграционные сервисы и конфиги (Telegram, SpeechKit, LLM Proxy)

Запуск/инфраструктура проекта завязаны на `Makefile` и `docker-compose.yml`.

`llm-proxy` поднимается как отдельный сервис в docker-compose и доступен через nginx по префиксу `/api/llm/`.
Конфигурация прокси хранится в `integrations/llm-proxy/config.yaml` (шаблон: `config.example.yaml`).

## Доступные навыки (Skills)

Проект оснащен набором процедурных навыков (`Agent Skills Standards`). Используйте их для выполнения специфических задач вместо того, чтобы "изобретать велосипед".

Навыки можно активировать вручную через `@skill-name` (например, `@docwise-ops`) или они могут быть выбраны автоматически по описанию (`description`) в `SKILL.md`.

### 🧱 DevOps & Infrastructure

Для любых операций с Docker, базой данных и запуском проекта используйте **Make-команды**.

- **Навык**: [Docwise Ops](.windsurf/skills/docwise-ops/SKILL.md)
- **Примеры**: `make up`, `make backend-migrate`, `make backend-logs`.
- ❌ Не используйте `docker-compose` или `php artisan` напрямую без веской причины.

### 🐘 Backend (Laravel)

Для разработки бизнес-логики, админки и API.

- **Навык**: [Backend Laravel](.windsurf/skills/backend-laravel/SKILL.md)
- **Ключевое**: Filament 4, фильтрация по `tenant_id`, тонкие контроллеры.

### ⚡ Frontend (Vue 3)

Для разработки UI.

- **Навык**: [Frontend Vue](.windsurf/skills/frontend-vue/SKILL.md)
- **Ключевое**: Auto Imports (не импортируйте `ref`, `computed` вручную!), TailwindCSS 4, PrimeVue 4.

### 🧠 RAG & RML

Для работы с подсистемой поиска и ML.

- **Навык**: [RAG Python](.windsurf/skills/rag-python/SKILL.md)
- **Ключевое**: Redis Streams Pipeline, изоляция конвертера (spawn context), валидация чанков.

### 🔌 Integrations

Для работы с Telegram ботом и SpeechKit.

- **Навык**: [Integrations Python](.windsurf/skills/integrations-python/SKILL.md)

## Структура проекта

Windsurf использует workspace-навыки из `.windsurf/skills/`.

Каталог `.agent/skills/` поддерживается как зеркало для совместимости с другими агентами/инструментами; содержимое навыков должно совпадать.
