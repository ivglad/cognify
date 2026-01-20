# 02. Организации (Organizations / Tenants)

## Обзор
Модуль управления организациями (Тенантами). Обеспечивает изоляцию данных.
Доступен **только Супер-Администраторам**.

## Сущность Organization
```json
{
  "id": 1,
  "name": "Acme Corp",
  "slug": "acme-corp",
  "is_active": true,
  "users_count": 15,         // Computed: количество пользователей
  "created_at": "2024-01-20T10:00:00Z"
}
```

## 1. Список организаций

**Endpoint**: `GET /api/admin/tenants`

**Параметры**:
*   `page` (int): Номер страницы.
*   `per_page` (int): Кол-во на странице.
*   `search` (string): Поиск по названию или slug.
*   `sort` (string): Сортировка (`name`, `created_at`, `-created_at`).

**Колонки таблицы** (по Filament):
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | int | ID |
| `name` | string | Название (searchable, sortable) |
| `slug` | string | Slug (searchable) |
| `users_count` | int | Кол-во пользователей (computed) |
| `is_active` | bool | Активна |
| `created_at` | datetime | Дата создания |

## 2. Создание организации

**Endpoint**: `POST /api/admin/tenants`

**Тело запроса**:
```json
{
  "name": "New Company",
  "slug": "new-company",
  "is_active": true
}
```

**Валидация**:
*   `name`: required, string, max:255.
*   `slug`: required, string, max:255, unique:tenants,slug.
*   `is_active`: boolean, default: true.

**Побочный эффект**: При создании Tenant автоматически создается пустой `TelegramBot`.

## 3. Получение организации

**Endpoint**: `GET /api/admin/tenants/{id}`

## 4. Обновление организации

**Endpoint**: `PUT /api/admin/tenants/{id}`

**Тело запроса**: Аналогично созданию. `slug` должен быть уникальным (игнорируя текущую запись).

## 5. Удаление организации

**Endpoint**: `DELETE /api/admin/tenants/{id}`

**Особенности**:
*   Каскадное влияние на связанные данные (Users, Documents, ChatHistory, TelegramBot).
*   Рекомендуется soft delete или проверка зависимостей.
