---
name: backend-laravel
description: Разработка backend-части на Laravel 12 в `backend/`. Используйте, когда задача затрагивает API-контроллеры, FormRequest/JsonResource, сервисы/репозитории, мульти-тенантность (`tenant_id`), Spatie permissions teams, admin-контракты `/api/admin/*` и интеграции (RAG, LLM Proxy, Telegram, SpeechKit).
---

# Backend Development (Laravel)

## 1. Технологический контур

- PHP `8.2+`, Laravel `12`.
- Auth: Sanctum.
- Roles/Permissions: Spatie (teams через `tenant_id`).
- Документы и медиа: Spatie Media Library.

Ключевые слои:

- `app/Http/Controllers` и `app/Http/Controllers/Admin`
- `app/Http/Requests`, `app/Http/Resources`
- `app/Services`, `app/Repositories`
- `app/Traits/BelongsToTenant.php`, `app/Scopes/TenantScope.php`

## 2. Reuse-First workflow

1. Найди существующий доменный сервис/репозиторий, близкий к задаче.
2. Используй существующие FormRequest/Resource паттерны вместо кастомного формата в контроллере.
3. Переиспользуй текущие интеграционные сервисы (`RAGService`, `LlmProxyService`, `YandexService` и т.д.).
4. Меняй API-контракты только после анализа клиентов (`frontend`, `admin`, integrations).

## 3. Обязательная мульти-тенантность

- Любая tenant-зависимая выборка и запись должна учитывать `tenant_id`.
- Используй `BelongsToTenant`/`TenantScope` и явные фильтры там, где scope неприменим.
- Проверяй, что права доступа валидируются на backend, а не только в UI.
- Для super admin сценариев не допускай утечки данных между tenant.

## 4. Правила архитектуры

- Держи контроллеры тонкими: входная валидация, вызов сервиса, сериализация ответа.
- Бизнес-правила размещай в service/repository, а не в контроллерах и не в роут-файлах.
- Используй `JsonResource` или согласованный JSON-формат для ответов.
- Для связанных записей/мультишаговых изменений применяй `DB::transaction`.
- Устраняй N+1 через `with`, `load`, `loadMissing`.

## 5. Контракты admin API

- Эндпоинты `/api/admin/*` должны оставаться совместимыми с `admin/src/features/*`.
- Не переименовывай поля и не меняй структуру пагинации без синхронных правок клиента.

## 6. Анти-паттерны

- Прямые внешние HTTP-вызовы из контроллера вместо сервисного слоя.
- Массовое присвоение без контроля допустимых полей.
- Повторение одинаковых query-условий в нескольких контроллерах.
- Проверка доступа только на фронтенде.

## 7. Проверка перед завершением

```bash
cd backend
php artisan test
```

Если менялся только стиль PHP-кода, дополнительно полезно проверить формат:

```bash
cd backend
php artisan pint --test
```
