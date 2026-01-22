# 06. Интеграции (Integrations)

## Обзор
Модуль управления внешними соединениями: Telegram боты и LLM модели.

---

## 1. Telegram Bots

### Сущность TelegramBot
```json
{
  "id": 1,
  "tenant_id": 1,
  "tenant": { "id": 1, "name": "Acme Corp" },
  "bot_token": null,           // Hidden, не возвращается в API
  "bot_username": "my_bot",
  "webhook_secret": null,      // Hidden
  "is_active": true,
  "is_configured": true,       // Computed: !empty(bot_token)
  "last_error_at": null,
  "last_error_message": null,
  "updated_at": "2024-01-20T10:00:00Z"
}
```

### 1.1. Список ботов

**Endpoint**: `GET /api/admin/integrations/telegram`

**Параметры**: `tenant_id` (для Super Admin).

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `tenant.name` | string | Организация (visible for Super Admin) |
| `bot_username` | string | Username с префиксом @ |
| `is_configured` | bool | Токен настроен (computed) |
| `is_active` | bool | Активен |
| `last_error_at` | datetime | Последняя ошибка |
| `updated_at` | datetime | Дата обновления |

### 1.2. Обновление бота

**Endpoint**: `PUT /api/admin/integrations/telegram/{id}`

**Тело запроса**:
```json
{
  "bot_token": "123:ABC...",
  "bot_username": "my_bot",
  "is_active": true
}
```

**Особенности**:
*   `bot_token`: При сохранении backend устанавливает Webhook.
*   `is_active`: Можно включить только если `is_configured = true`.
*   При ошибках `last_error_at` и `last_error_message` заполняются автоматически.

**Методы модели**:
*   `activate()`: Активирует бота, сбрасывает ошибки.
*   `deactivateWithError(message)`: Деактивирует с сообщением об ошибке.

---

## 2. LLM Routing (AI Models)

### Сущность LlmRoutingProfile
```json
{
  "id": 1,
  "model_name": "yandexgpt",
  "provider_type": "default",    // 'default' | 'proxy'
  "provider": "yandex",          // 'yandex' | 'proxy'
  "base_url": "https://llm.api.cloud.yandex.net/v1",
  "priority": 0,
  "is_enabled": true,
  "is_system": true,             // Системные нельзя удалить
  "proxy_model": {               // Computed для proxy
    "status": "available",
    "metadata": { "owned_by": "openai" },
    "last_seen_at": "2024-01-20T10:00:00Z"
  },
  "requests_count": 150,         // Computed из ai_usage_events
  "tokens_count": 45000          // Computed из ai_usage_events
}
```

### Константы
*   **YANDEX_MODELS**: `['gpt-oss-120b', 'yandexgpt']`
*   **YANDEX_BASE_URL**: `https://llm.api.cloud.yandex.net/v1`

### 2.1. Список профилей

**Endpoint**: `GET /api/admin/integrations/llm`

**Сортировка по умолчанию**: `priority` (ASC).

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `model_name` | string | Модель (searchable) |
| `proxyModel.metadata.owned_by` | string | Провайдер (для Yandex = 'yandex') |
| `proxyModel.status` | enum | Статус: 'available', 'unavailable', 'unknown' |
| `priority` | int | Приоритет |
| `is_enabled` | bool | Активна (toggle, disabled для system) |
| `requests_count` | int | Кол-во запросов (computed) |
| `tokens_count` | int | Кол-во токенов (computed) |
| `proxyModel.last_seen_at` | datetime | Последняя синхронизация |

### 2.2. Создание профиля

**Endpoint**: `POST /api/admin/integrations/llm`

**Тело запроса**:
```json
{
  "model_name": "gpt-4o",
  "priority": 10
}
```

**Логика сохранения**:
*   Для `is_system = false`: `provider_type = 'proxy'`, `provider = 'proxy'`, `base_url = null`.
*   Для `is_system = true`: `provider_type = 'default'`, `provider = 'yandex'`, `model_name` валидируется по `YANDEX_MODELS`.

### 2.3. Обновление профиля

**Endpoint**: `PUT /api/admin/integrations/llm/{id}`

**Тело запроса**:
```json
{
  "model_name": "yandexgpt",  // Для system: только из YANDEX_MODELS
  "priority": 5,
  "is_enabled": false         // Disabled для system
}
```

### 2.4. Удаление профиля

**Endpoint**: `DELETE /api/admin/integrations/llm/{id}`

**Ограничение**: Нельзя удалить `is_system = true`.
