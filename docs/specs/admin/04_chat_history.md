# 04. История чатов (Chat History)

## Обзор
Модуль для просмотра истории взаимодействия пользователей с AI.
Поддерживает мультимедиа сообщения (голосовые).
Только чтение (View) + массовое удаление.

## Сущность ChatHistory
```json
{
  "id": 100,
  "user_id": 10,
  "tenant_id": 1,
  "user": { "id": 10, "name": "Ivan" },
  "user_message": "Как работает RAG?",
  "bot_response": "RAG работает следующим образом...",
  "message_type": "text",
  "metadata": {
    "duration": 5,
    "audio_path": "1/audio/123456789/uuid.ogg",
    "transcription": "Текст голосового сообщения"
  },
  "created_at": "2024-01-20T10:00:00Z"
}
```

## Enum: `message_type`
| Значение | Описание | Badge Color |
|----------|----------|-------------|
| `text` | Текстовое сообщение | success (green) |
| `voice` | Голосовое сообщение | info (blue) |
| `rag` | Запрос к базе знаний | success (green) |
| `error` | Ошибка обработки | danger (red) |

## 1. Список сообщений

**Endpoint**: `GET /api/admin/chat-histories`

**Параметры**:
*   `user_id` (optional): Фильтр по пользователю.
*   `message_type` (optional): Фильтр по типу (`text`, `voice`, `rag`).
*   `tenant_id` (optional): Для Super Admin.
*   `sort`: `-created_at` (default).

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `user.name` | string | Имя пользователя (searchable) |
| `user_message` | string | Сообщение (limit 50 chars). Для voice: "🎤 {transcription}" |
| `bot_response` | string | Ответ бота (limit 50) |
| `message_type` | enum | Тип сообщения (badge) |
| `created_at` | datetime | Дата |

## 2. Просмотр сообщения

**Endpoint**: `GET /api/admin/chat-histories/{id}`

### Особенности для Voice:
*   `audio_url`: Computed URL для воспроизведения (`/api/audio/{audio_path}`).
*   `metadata.duration`: Длительность в секундах.
*   `metadata.transcription` или `user_message`: Расшифровка.

Клиент должен отображать аудиоплеер.

## 3. Массовое удаление

**Endpoint**: `DELETE /api/admin/chat-histories`

**Тело запроса**:
```json
{
  "ids": [100, 101, 102]
}
```

**Действие**: Удаляет записи и связанные аудиофайлы.
