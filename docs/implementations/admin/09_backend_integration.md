# 09. Backend Integration Plan

## Обзор

План подключения Admin Panel к реальному Backend API. Переход с mock-режима на production.

---

## Текущее состояние

### Frontend (admin)
- 12 файлов с `USE_MOCK = true`
- API клиент настроен (`lib/api.ts`) с Bearer token auth
- Endpoints ожидают формат `/api/admin/*` или `/api/auth/*`

### Backend (Laravel)
- Существуют endpoints: `/api/auth/login`, `/api/auth/profile`, `/api/auth/logout`
- `UserResource` возвращает `{ success, user: {...}, token }`
- **НЕТ** admin-специфичных endpoints (`/api/admin/*`)
- Нет `tenant_id`, `is_super_admin`, `is_approved` в `UserResource`

---

## Фаза 1: Авторизация ✅

| Шаг | Действие | Файлы | Статус |
|-----|----------|-------|--------|
| 1.1 | Исправить API paths в useAuth.ts | `admin/src/features/auth/api/useAuth.ts` | ✅ |
| 1.2 | Добавить поля в UserResource | `backend/app/Http/Resources/Users/UserResource.php` | ✅ |
| 1.3 | Переключить `USE_MOCK = false` | `admin/src/features/auth/api/useAuth.ts` | ✅ |
| 1.4 | Протестировать login/logout/profile | — | ✅ |

### API Mapping (Auth)

| Frontend ожидает | Backend имеет | Действие |
|------------------|---------------|----------|
| `/api/auth/login` | `/auth/login` | Исправить path |
| `/api/auth/profile` | `/auth/profile` | Исправить path |
| `/api/auth/logout` | `/auth/logout` | Исправить path |

### UserResource изменения

```php
// Добавить в toArray():
'tenant_id' => $this->tenant_id,
'is_super_admin' => $this->is_super_admin ?? false,
'is_approved' => $this->is_approved ?? true,
```

---

## Фаза 2: Dashboard ✅

| Шаг | Действие | Статус |
|-----|----------|--------|
| 2.1 | Создать `Admin\DashboardController` | ✅ |
| 2.2 | Endpoints `/api/admin/dashboard/stats`, `/charts/messages`, `/charts/resources` | ✅ |
| 2.3 | Переключить `USE_MOCK = false` в dashboard hooks | ✅ |

---

## Фаза 3: Модули ✅

| Модуль | Backend API | Статус |
|--------|-------------|--------|
| Organizations | `/api/admin/tenants` | ✅ |
| Users | `/api/admin/users` | ✅ |
| Documents | `/api/admin/documents` | ✅ |
| Chat History | `/api/admin/chats` | ✅ |
| Integrations | `/api/admin/telegram-bots`, `/api/admin/llm-profiles` | TODO |
| Access Control | `/api/admin/roles`, `/api/admin/permissions` | TODO |

---

## Тестовые данные

```
login: analyticum@mail.ru
pass: analyticumpro
```

---

## Чеклист переключения модуля на API

1. [ ] Проверить что backend endpoint существует
2. [ ] Сверить формат ответа с типами frontend
3. [ ] Переключить `USE_MOCK = false`
4. [ ] Протестировать CRUD операции
5. [ ] Проверить error handling

---

## Примечания

- `VITE_API_URL=/api` — все запросы идут через nginx proxy
- Bearer token хранится в `localStorage.auth_token`
- При 401 происходит редирект на `/dashboard/auth`
