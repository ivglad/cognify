---
name: backend-laravel
description: Разработка Backend части на Laravel 12. Правила архитектуры, использование Filament 4, мульти-тенантность и лучшие практики PHP. Используйте, когда задача относится к `backend/`, API, Eloquent, миграциям, FormRequest, JsonResource, Filament, `tenant_id`/изоляции данных.
---

# Backend Development (Laravel)

## Стек технологий

- **PHP**: 8.2+
- **Framework**: Laravel 12.x
- **Admin Panel**: Filament 4.x
- **Permissions**: spatie/laravel-permission
- **Media**: spatie/laravel-medialibrary
- **Documentation**: dedoc/scramble

## Архитектурные правила

### 1. Мульти-тенантность

Проект поддерживает мульти-тенантность (изоляция данных по организациям).

- **User**: Привязан к Tenant через `tenant_id`.
- **Фильтрация**: Все запросы, зависящие от тенанта, должны явно фильтроваться.
  - ✅ `$query->where('tenant_id', auth()->user()->tenant_id)`
  - Или через Global Scopes, если они настроены.
- **Spatie Permissions**: Роли и права также могут быть привязаны к тенанту. Учитывайте `team_id` (или аналог в конфигурации Permission), если используется Team-based permissions.

### 2. Filament (Админ-панель)

Вся админка строится на Filament v4.

- Ресурсы лежат в `app/Filament/Resources`.
- Используйте `Closure` для кастомизации колонок и полей.
- Иконки: используйте Heroicons (стандарт Filament).

### 2.1. LLM Proxy и маршрутизация моделей

В проекте есть поддержка `llm-proxy` (OpenAI-совместимый прокси) и маршрутизации моделей LLM.

- Профили маршрутизации хранятся в таблице `llm_routing_profiles` (модель `App\Models\LlmRoutingProfile`).
- Кэш доступных моделей из прокси хранится в `llm_proxy_models` (модель `App\Models\LlmProxyModel`).
- Управление маршрутами доступно через Filament-ресурс `LlmRoutingProfiles` (доступ обычно ограничен супер-админом).
- Синхронизация моделей выполняется сервисом `App\Services\LlmProxyService` и запускается планировщиком (scheduler) регулярно.

### 3. Clean Code в Laravel

- **Контроллеры**: Должны быть "тонкими".
  - Валидация -> в `FormRequest`.
  - Сложная бизнес-логика -> в `Services` или `Actions` (паттерн Action).
  - Ответ -> `JsonResource` или редирект (для web).
- **Модели**:
  - `fillable` или `guarded` (предпочтительно `guarded = []` с осторожностью).
  - Касты (`casts`) для типов данных.
  - Отношениям давайте понятные имена (`users()`, `activePosts()`).
- **Константы**:
  - Статусы (напр. `STATUS_ACTIVE`) храните в константах модели или Enum (PHP 8.1+ Enums предпочтительнее).

### 4. Работа с API

- API маршруты в `routes/api.php`.
- Используйте `Sanctum` для авторизации.
- Возвращайте унифицированные ответы (Resource Classes).

## Переменные окружения

- `LLM_PROXY_BASE_URL` — base_url OpenAI-совместимого API `llm-proxy` (например, `http://llm-proxy:8317/v1`).
- `LLM_PROXY_API_KEY` — ключ доступа (Bearer).

### 5. Media Library

Для загрузки файлов используйте Spatie Media Library.

- Не сохраняйте файлы напрямую в `public`, если это не статика.
- Используйте коллекции (`InteractsWithMedia`).
