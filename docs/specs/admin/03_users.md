# 03. Пользователи (Users)

## Обзор
Управление пользователями системы.
Для обычных администраторов список автоматически фильтруется по `tenant_id`.
Супер-администраторы видят всех и могут фильтровать по `tenant_id`.

## Сущность User
```json
{
  "id": 10,
  "name": "John Doe",
  "email": "john@example.com",
  "tenant_id": 1,
  "tenant": { "id": 1, "name": "Acme Corp" },
  "is_super_admin": false,
  "is_approved": true,
  "telegram_id": "123456789",     // Nullable, Telegram User ID
  "telegram_data": {              // Nullable, JSON данные из Telegram
    "username": "johndoe",
    "first_name": "John",
    "language_code": "ru"
  },
  "roles": [
    { "id": 1, "name": "admin" }
  ],
  "permissions": [],
  "email_verified_at": "2024-01-20T10:00:00Z",
  "created_at": "2024-01-15T08:00:00Z"
}
```

## 1. Список пользователей

**Endpoint**: `GET /api/admin/users`

**Параметры**:
*   `page`, `per_page`, `search`.
*   `tenant_id` (optional): Только для Super Admin.
*   `sort`: `name`, `email`, `created_at`, `-created_at`.

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `name` | string | Имя (searchable) |
| `email` | string | Email (searchable) |
| `is_approved` | bool | Одобрен (toggle) |
| `email_verified_at` | datetime | Дата верификации email |
| `created_at` | datetime | Дата регистрации |

**Действия в строке**:
*   `edit`: Редактирование.
*   `chat_history`: Переход к истории чата пользователя.

## 2. Создание пользователя

**Endpoint**: `POST /api/admin/users`

**Тело запроса**:
```json
{
  "name": "Иван Иванов",
  "email": "ivan@example.com",
  "password": "secret_password",
  "tenant_id": 1,
  "roles": [1, 2],
  "permissions": [5],
  "is_approved": true,
  "is_super_admin": false   // Только Super Admin может установить
}
```

**Валидация**:
*   `email`: unique:users,email.
*   `password`: required (при создании), min:8.
*   `tenant_id`: exists:tenants,id (для Super Admin обязательно, для остальных игнорируется).

**Логика tenant_id**:
*   Обычный админ: принудительно устанавливается его `tenant_id`.
*   Super Admin: указывает явно.

**Логика ролей/пермиссий**:
*   Роли фильтруются по `tenant_id` выбранного пользователя + глобальные (`tenant_id IS NULL`).

## 3. Обновление пользователя

**Endpoint**: `PUT /api/admin/users/{id}`

*   `password`: optional (если пустой — не меняется).
*   `is_approved`: Недоступен для изменения, если пользователь `is_super_admin` или имеет роль `admin`/`админ`.

## 4. Удаление пользователя

**Endpoint**: `DELETE /api/admin/users/{id}`

## 5. Вспомогательные методы

### Получение ролей для назначения
**Endpoint**: `GET /api/admin/users/roles`

**Параметры**: `tenant_id` (optional).

**Ответ**: Роли, доступные для назначения (тенанта + глобальные).

### Получение разрешений для назначения
**Endpoint**: `GET /api/admin/users/permissions`

**Параметры**: `tenant_id` (optional).
