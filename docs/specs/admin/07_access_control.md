# 07. Доступы (Access Control)

## Обзор
Модуль управления ролями (Roles) и разрешениями (Permissions).
Используется `spatie/laravel-permission` с поддержкой `team_id` (= `tenant_id`).

*   Супер-админ видит глобальные роли/разрешения и все тенантов.
*   Обычный админ видит только роли своего `tenant_id` + глобальные.

Модуль находится в кластере **Accesses** (`/admin/accesses/...`).

---

## 1. Роли (Roles)

### Сущность Role
```json
{
  "id": 1,
  "name": "manager",
  "guard_name": "web",
  "tenant_id": 1,              // null = глобальная роль
  "tenant": { "id": 1, "name": "Acme Corp" },
  "permissions": [
    { "id": 10, "name": "document.create" }
  ],
  "permissions_count": 5,      // Computed
  "created_at": "2024-01-20T10:00:00Z"
}
```

### 1.1. Список ролей

**Endpoint**: `GET /api/admin/access/roles`

**Параметры**:
*   `tenant_id` (optional): Фильтр по организации.
*   `search`: Поиск по названию.

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `name` | string | Название (searchable, sortable) |
| `tenant.name` | string | Организация (placeholder: "Глобальная"). Visible for Super Admin |
| `permissions_count` | int | Кол-во разрешений (computed) |
| `guard_name` | string | Guard (toggleable, hidden by default) |
| `created_at` | datetime | Дата создания (toggleable, hidden) |

### 1.2. Создание роли

**Endpoint**: `POST /api/admin/access/roles`

**Тело запроса**:
```json
{
  "name": "Content Manager",
  "guard_name": "web",
  "tenant_id": 1,
  "permissions": [1, 5, 8]
}
```

**Логика tenant_id**:
*   Super Admin: может указать `tenant_id` или `null` (глобальная).
*   Обычный админ: `tenant_id` = его `tenant_id`.

**Логика permissions**:
*   Фильтруются по `tenant_id` роли или глобальные (`tenant_id IS NULL`).

### 1.3. Обновление роли

**Endpoint**: `PUT /api/admin/access/roles/{id}`

### 1.4. Удаление роли

**Endpoint**: `DELETE /api/admin/access/roles/{id}`

---

## 2. Разрешения (Permissions)

### Сущность Permission
```json
{
  "id": 1,
  "name": "user.view",
  "guard_name": "web",
  "tenant_id": null,           // null = глобальное
  "tenant": null,
  "created_at": "2024-01-20T10:00:00Z"
}
```

### 2.1. Список разрешений

**Endpoint**: `GET /api/admin/access/permissions`

**Параметры**:
*   `tenant_id` (optional).
*   `search`: Поиск по названию.

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `name` | string | Название (searchable, sortable) |
| `tenant.name` | string | Организация (placeholder: "Глобальное"). Visible for Super Admin |
| `guard_name` | string | Guard (toggleable, hidden by default) |
| `created_at` | datetime | Дата создания (toggleable, hidden) |

### 2.2. Создание разрешения

**Endpoint**: `POST /api/admin/access/permissions`

**Тело запроса**:
```json
{
  "name": "document.approve",
  "guard_name": "web",
  "tenant_id": 1
}
```

### 2.3. Обновление разрешения

**Endpoint**: `PUT /api/admin/access/permissions/{id}`

### 2.4. Удаление разрешения

**Endpoint**: `DELETE /api/admin/access/permissions/{id}`
