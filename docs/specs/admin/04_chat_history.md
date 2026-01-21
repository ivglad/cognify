# 04. История чатов (Chat History)

## Обзор

Модуль для просмотра истории взаимодействия пользователей с AI.
Поддерживает мультимедиа сообщения (голосовые).
Только чтение (View) + удаление чатов.

**Архитектура**: Двухуровневая структура — Чаты (сессии) содержат Сообщения.

---

## Сущности

### Chat (Сессия чата)

Логическая группировка сообщений пользователя. Чат создаётся автоматически при первом сообщении или после очистки истории.

```json
{
  "id": 1,
  "user_id": 10,
  "tenant_id": 1,
  "user": { "id": 10, "name": "Ivan Petrov", "email": "ivan@example.com" },
  "title": "Вопросы по RAG",
  "messages_count": 5,
  "last_message_at": "2024-01-20T12:00:00Z",
  "created_at": "2024-01-20T10:00:00Z"
}
```

**Поля**:
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | int | ID чата |
| `user_id` | int | ID пользователя |
| `tenant_id` | int | ID организации |
| `user` | object | Владелец чата |
| `title` | string | Заголовок (автогенерируется из первого сообщения, max 100 chars) |
| `messages_count` | int | Количество сообщений в чате |
| `last_message_at` | datetime | Время последнего сообщения |
| `created_at` | datetime | Время создания чата |

### ChatMessage (Сообщение)

Отдельное сообщение в чате (пара user_message + bot_response).

```json
{
  "id": 100,
  "chat_id": 1,
  "user_message": "Как работает RAG?",
  "bot_response": "RAG (Retrieval-Augmented Generation) работает следующим образом...",
  "message_type": "text",
  "metadata": {
    "contexts": [
      { "document_id": 5, "document_name": "RAG Guide.pdf", "chunk_text": "..." }
    ],
    "duration": null,
    "audio_path": null,
    "transcription": null
  },
  "created_at": "2024-01-20T10:00:00Z"
}
```

**Поля**:
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | int | ID сообщения |
| `chat_id` | int | ID родительского чата |
| `user_message` | text | Сообщение пользователя |
| `bot_response` | text | Ответ бота |
| `message_type` | enum | Тип сообщения |
| `metadata` | json | Дополнительные данные |
| `created_at` | datetime | Время создания |

### Enum: `message_type`

| Значение | Описание | Badge Color |
|----------|----------|-------------|
| `text` | Текстовое сообщение | default (gray) |
| `voice` | Голосовое сообщение | info (blue) |
| `rag` | Запрос к базе знаний | success (green) |
| `error` | Ошибка обработки | error (red) |

### Metadata структура

**Для text/rag**:
```json
{
  "contexts": [
    {
      "document_id": 5,
      "document_name": "Инструкция.pdf",
      "chunk_text": "Релевантный фрагмент текста..."
    }
  ]
}
```

**Для voice**:
```json
{
  "duration": 5,
  "audio_path": "1/audio/123456789/uuid.ogg",
  "transcription": "Текст голосового сообщения",
  "transcription_success": true,
  "contexts": []
}
```

---

## API Endpoints

### 1. Список чатов

**Endpoint**: `GET /api/admin/chats`

**Параметры**:
| Параметр | Тип | Описание |
|----------|-----|----------|
| `search` | string | Поиск по имени пользователя или заголовку чата |
| `user_id` | int | Фильтр по пользователю |
| `tenant_id` | int | Фильтр по организации (Super Admin) |
| `sort` | string | Сортировка: `last_message_at`, `-last_message_at` (default), `created_at` |
| `page` | int | Номер страницы |
| `per_page` | int | Элементов на странице (default: 15) |

**Ответ**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "user": { "id": 10, "name": "Ivan Petrov", "email": "ivan@example.com" },
      "title": "Вопросы по RAG",
      "messages_count": 5,
      "last_message_at": "2024-01-20T12:00:00Z",
      "created_at": "2024-01-20T10:00:00Z"
    }
  ],
  "meta": {
    "current_page": 1,
    "last_page": 5,
    "per_page": 15,
    "total": 75
  }
}
```

**Колонки таблицы Admin UI**:
| Поле | Тип | Описание |
|------|-----|----------|
| `user.name` | string | Имя пользователя (searchable, link to user) |
| `title` | string | Заголовок чата (searchable, truncate 50 chars) |
| `messages_count` | int | Количество сообщений |
| `last_message_at` | datetime | Последняя активность (sortable) |

### 2. Просмотр чата (сообщения)

**Endpoint**: `GET /api/admin/chats/{id}`

**Ответ**:
```json
{
  "success": true,
  "data": {
    "id": 1,
    "user": { "id": 10, "name": "Ivan Petrov", "email": "ivan@example.com" },
    "title": "Вопросы по RAG",
    "messages_count": 5,
    "last_message_at": "2024-01-20T12:00:00Z",
    "created_at": "2024-01-20T10:00:00Z",
    "messages": [
      {
        "id": 100,
        "user_message": "Как работает RAG?",
        "bot_response": "RAG работает следующим образом...",
        "message_type": "text",
        "metadata": { "contexts": [] },
        "created_at": "2024-01-20T10:00:00Z"
      },
      {
        "id": 101,
        "user_message": "А как настроить индексацию?",
        "bot_response": "Для настройки индексации...",
        "message_type": "rag",
        "metadata": {
          "contexts": [
            { "document_id": 5, "document_name": "RAG Guide.pdf", "chunk_text": "..." }
          ]
        },
        "created_at": "2024-01-20T10:05:00Z"
      }
    ]
  }
}
```

### 3. Удаление чата

**Endpoint**: `DELETE /api/admin/chats/{id}`

**Действие**: Удаляет чат и все связанные сообщения, аудиофайлы.

**Ответ**: `204 No Content`

### 4. Массовое удаление чатов

**Endpoint**: `DELETE /api/admin/chats`

**Тело запроса**:
```json
{
  "ids": [1, 2, 3]
}
```

**Действие**: Удаляет указанные чаты и все связанные данные.

**Ответ**: `204 No Content`

---

## UI Компоненты (Admin Panel)

### ChatHistoryPage (Список чатов)

**Функционал**:
- Таблица чатов с пагинацией
- Поиск по имени пользователя / заголовку
- Фильтр по организации (Super Admin)
- Клик по строке → открытие ChatViewSheet
- Массовое удаление выбранных чатов

### ChatViewSheet (Просмотр чата)

**Функционал**:
- Отображение в стиле LLM-интерфейса (ChatGPT/Claude)
- Сообщения пользователя справа (bubble)
- Ответы бота слева (bubble)
- Для voice: аудиоплеер + транскрипция
- Отображение использованных документов (contexts)
- Scroll to bottom при открытии
- Кнопка удаления чата

### Особенности для Voice сообщений

- `audio_url`: Computed URL для воспроизведения (`/api/audio/{audio_path}`)
- `metadata.duration`: Длительность в секундах
- `metadata.transcription`: Расшифровка голосового сообщения
- Клиент отображает аудиоплеер с waveform

---

## Миграция данных

**Текущая структура БД** (`chat_history` таблица):
- Плоская структура без `chat_id`
- Каждая запись = пара user_message + bot_response

**Требуется**:
1. Создать таблицу `chats` (id, user_id, tenant_id, title, created_at, updated_at)
2. Добавить `chat_id` в `chat_history`
3. Миграция: группировка существующих записей по user_id + временным интервалам

**Альтернатива (без миграции БД)**:
- Виртуальная группировка на уровне API
- Группировка сообщений по user_id + дате (сессия = сообщения за день или с перерывом < 30 мин)
- `chat_id` = computed на основе первого сообщения в группе

---

## Примечания

1. **Заголовок чата**: Автогенерируется из первого `user_message` (первые 100 символов)
2. **Группировка сессий**: Новый чат создаётся если прошло > 30 минут с последнего сообщения
3. **Права доступа**: Admin видит чаты своего tenant, Super Admin — все чаты
4. **Аудио файлы**: Хранятся в `storage/app/audio/{tenant_id}/{user_id}/`
