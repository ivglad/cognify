# 00. Общие принципы API (Overview)

## Введение
API административной панели предоставляет доступ к функциям управления системой Docwise.
Все запросы должны выполняться по протоколу HTTPS.
Базовый URL: `/api/admin`

## Аутентификация
Используется **Laravel Sanctum**.
Клиент (React SPA) должен отправлять cookie-based сессию или Bearer Token (для внешних интеграций).

1.  **SPA Auth**:
    *   Запрос к `/sanctum/csrf-cookie` для инициализации.
    *   POST `/api/admin/login` {email, password} -> установка HttpOnly cookie.
    *   Все последующие запросы включают заголовок `X-XSRF-TOKEN`.

2.  **Заголовки запроса**:
    ```http
    Accept: application/json
    Content-Type: application/json
    ```

## Авторизация (Проверка доступа)
Доступ к админ-панели имеют:
*   `is_super_admin = true` — полный доступ ко всем тенантам.
*   Пользователи с ролью `админ` в контексте своего `tenant_id`.

Backend использует `spatie/laravel-permission` с поддержкой `team_id` (= `tenant_id`).

## Формат ответов

### Успешный ответ (200 OK)
```json
{
  "success": true,
  "data": {
    // Основные данные ответа (объект или массив)
  },
  "meta": {
    // Метаданные (пагинация, доп. информация)
  }
}
```

### Пагинация (в поле meta)
```json
"meta": {
  "current_page": 1,
  "from": 1,
  "last_page": 5,
  "per_page": 15,
  "to": 15,
  "total": 75
}
```

### Ошибка (4xx, 5xx)
```json
{
  "success": false,
  "message": "Пользователь не найден",
  "errors": {
    "email": ["Поле email обязательно для заполнения"]
  },
  "code": "resource_not_found"
}
```

## Стандартные параметры запросов

### Фильтрация и Поиск
*   `search`: Строка глобального поиска.
*   `filter[column_name]`: Фильтрация по конкретному полю.
*   `sort`: Поле сортировки (`created_at` или `-created_at` для убывания).
*   `tenant_id`: ID организации (для Super Admin).

### Форматы данных
*   **Дата/Время**: ISO 8601 (`YYYY-MM-DDTHH:mm:ssZ`).
*   **Логические**: `true` / `false`.

## Коды состояния HTTP
| Код | Описание |
|-----|----------|
| `200 OK` | Успешный запрос |
| `201 Created` | Ресурс создан |
| `204 No Content` | Успешно, нет тела ответа (удаление) |
| `400 Bad Request` | Ошибка валидации или неверные параметры |
| `401 Unauthorized` | Не аутентифицирован |
| `403 Forbidden` | Нет прав доступа (Permissions) |
| `404 Not Found` | Ресурс не найден |
| `422 Unprocessable Entity` | Ошибка валидации полей |
| `429 Too Many Requests` | Лимит запросов исчерпан |
| `500 Internal Server Error` | Внутренняя ошибка сервера |
