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
- API-документация: Scramble (`dedoc/scramble`).

Ключевые слои:

- `app/Http/Controllers` и `app/Http/Controllers/Admin`
- `app/Http/Controllers/Public*` для публичных интеграционных сценариев
- `app/Http/Requests`, `app/Http/Resources`
- `app/Http/Responses`
- `app/Services`, `app/Repositories`
- `app/Traits/BelongsToTenant.php`, `app/Scopes/TenantScope.php`

## 2. Reuse-First workflow

1. Найди существующий доменный сервис/репозиторий, близкий к задаче.
2. Используй существующие FormRequest/Resource паттерны вместо кастомного формата в контроллере.
3. Переиспользуй текущие интеграционные и доменные сервисы (`RAGService`, `LlmProxyService`, `YandexService`, `TenantAccessService`, `DemoProvisioningService` и т.д.).
4. Меняй API-контракты только после анализа клиентов (`frontend`, `admin`, integrations).

## 3. Обязательная мульти-тенантность

- Любая tenant-зависимая выборка и запись должна учитывать `tenant_id`.
- Используй `BelongsToTenant`/`TenantScope` и явные фильтры там, где scope неприменим.
- Проверяй, что права доступа валидируются на backend, а не только в UI.
- Для super admin сценариев не допускай утечки данных между tenant.
- Для demo-ограничений и статусов доступа используй `TenantAccessService` как единый guard-слой (а не дублируй проверки по контроллерам).

## 4. Контракты API (критично)

- `/api/admin/*` должен оставаться совместимым с `admin/src/features/*`.
- `/api/public/demo-access` используется внешними формами: не меняй обязательные поля и ошибки без обратной совместимости.
- `/api/auth/access-state` используется frontend (`frontend/src/composables/demo/useDemoAccess.js`): не ломай формат `access_type/access_status/limits/usage`.

## 5. Demo Access и фоновые процессы

- Основные сущности: `DemoRequest`, `DemoSettings`, demo-поля в `Tenant`.
- Бизнес-логика выдачи/настроек demo-доступа должна жить в сервисах (`DemoProvisioningService`, `DemoSettingsService`, `TenantAccessService`).
- Email-рассылки и повторные отправки выполняй через job/mail слой (`SendDemoAccessEmailJob`, `DemoAccessCredentialsMail`, `DemoManagerNotificationMail`).
- Планировщик в `routes/console.php` уже содержит:
  - синхронизацию моделей из `llm-proxy`;
  - `demo:expire-access`.
  Изменения этой логики делай согласованно с `config/demo.php` и потребителями в admin/frontend.

## 6. Правила архитектуры

- Держи контроллеры тонкими: входная валидация, вызов сервиса, сериализация ответа.
- Бизнес-правила размещай в service/repository, а не в контроллерах и не в роут-файлах.
- Используй `JsonResource` или согласованный JSON-формат для ответов.
- Для связанных записей/мультишаговых изменений применяй `DB::transaction`.
- Устраняй N+1 через `with`, `load`, `loadMissing`.

## 7. Анти-паттерны

- Прямые внешние HTTP-вызовы из контроллера вместо сервисного слоя.
- Массовое присвоение без контроля допустимых полей.
- Повторение одинаковых query-условий в нескольких контроллерах.
- Проверка доступа только на фронтенде.
- Дублирование demo-валидации/лимитов вне `TenantAccessService`.

## 8. Проверка перед завершением

```bash
cd backend
php artisan test
```

Если менялся только стиль PHP-кода, дополнительно полезно проверить формат:

```bash
cd backend
php artisan pint --test
```

Если менялись API-контракты, дополнительно проверь связанные клиенты:

- `admin/src/features/*/api/*`
- `frontend/src/helpers/api/api.js`
- `integrations/telegram/services/api_client.py`
