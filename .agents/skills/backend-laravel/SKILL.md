---
name: backend-laravel
description: Разработка backend-части на Laravel 12 в Docwise. Используйте, когда задача относится к `backend/`: API-контроллерам, FormRequest, JsonResource, сервисам/репозиториям, мульти-тенантности (`tenant_id`), ролям/правам Spatie и интеграциям (RAG, LLM Proxy, Telegram, SpeechKit).
---

# Backend Development (Laravel)

## 1. Стек

- PHP `8.2+`
- Laravel `12.x`
- Auth: `laravel/sanctum`
- Roles/Permissions: `spatie/laravel-permission` (teams через `tenant_id`)
- Files: `spatie/laravel-medialibrary`
- API docs: `dedoc/scramble`

## 2. Ключевые директории

- `app/Http/Controllers` — API-контроллеры.
- `app/Http/Controllers/Admin` — API для React-админки.
- `app/Http/Requests` — валидация входных данных.
- `app/Http/Resources` — сериализация API-ответов.
- `app/Services` — бизнес-логика/интеграции.
- `app/Repositories` — доступ к данным и query-логика.
- `app/Traits/BelongsToTenant.php`, `app/Scopes/TenantScope.php` — tenant isolation.
- `routes/api.php`, `routes/api/admin.php` — API маршруты.

## 3. Мульти-тенантность (обязательно)

- Все tenant-зависимые операции должны учитывать `tenant_id`.
- Используйте существующие механизмы изоляции (`BelongsToTenant`, `TenantScope`) и явные фильтры там, где скоуп не применим.
- Для Spatie permissions учитывайте team context (`tenant_id`) через текущий контекст пользователя.
- Для `is_super_admin=true` не ломайте кросс-tenant сценарии админ-операций.

## 4. Admin API контракт

Админка — отдельный React-клиент (`admin/`), backend предоставляет контракт в `/api/admin/*`.

- Не меняйте структуру ответа/поля без анализа влияния на `admin/src/features/*`.
- Держите контроллеры тонкими:
  - валидация в `FormRequest` или `$request->validate()`;
  - бизнес-правила в сервисах/репозиториях;
  - ответы через `JsonResource`/нормализованный JSON.

## 5. Интеграции и доменные зоны

- RAG: сервис `App\Services\RAGService`, job-контур публикации/ответов.
- LLM Proxy: `App\Services\LlmProxyService`, модели и профили маршрутизации LLM.
- SpeechKit/Telegram: отдельные контроллеры/сервисы с tenant-контекстом.
- MediaLibrary: хранение tenant-aware путей через `TenantPathGenerator`.

## 6. Практики качества

- Предпочитайте value objects/enums/константы вместо магических значений.
- Не дублируйте query-условия: выносите повтор в repository/service.
- Следите за N+1 (`with`, `load`, `loadMissing`).
- В транзакционных сценариях используйте `DB::transaction`.
- Сложные изменения API подтверждайте тестами (feature/integration).

## 7. Проверка перед завершением

Минимум:

```bash
cd backend
php artisan test
```

Если менялись только формат/стиль — прогоните релевантные проверки (или зафиксируйте, что не запускалось).

## 8. Частые ошибки

- Потеря фильтра `tenant_id` в `index/show/update/delete`.
- Проверка прав только на UI-стороне без backend-валидации.
- Массовое присвоение без контроля допустимых полей.
- Прямой доступ к внешним API из контроллера вместо сервисного слоя.
