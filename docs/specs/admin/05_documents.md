# 05. Документы (Documents / RAG)

## Обзор
Модуль управления базой знаний. Загруженные документы обрабатываются RAG-пайплайном.
Доступ может быть ограничен ролями (RLS на уровне приложения).

## Сущность Document
```json
{
  "id": 5,
  "name": "Инструкция.pdf",
  "user_id": 10,
  "user": { "id": 10, "name": "Admin" },
  "tenant_id": 1,
  "content_hash": "sha256...",
  "rag_document_id": "uuid",
  "rag_job_id": "uuid",
  "rag_status": "indexed",
  "rag_error": null,
  "rag_indexed_at": "2024-01-20T12:00:00Z",
  "roles": [{ "id": 1, "name": "admin" }],
  "permissions": [],
  "file_url": "https://...",
  "created_at": "2024-01-20T10:00:00Z"
}
```

## Enum: `rag_status`
| Значение | Описание | Badge Color |
|----------|----------|-------------|
| `queued` | В очереди | gray |
| `converted` | Конвертирован | gray |
| `chunked` | Разбит на чанки | gray |
| `embedded` | Эмбеддинг готов | gray |
| `indexed` | Полностью обработан | success (green) |
| `retrying` | Повторная попытка | gray |
| `error` | Ошибка обработки | danger (red) |

**UI отображение**: Показывать "Ожидание" для статусов `queued`, `converted`, `chunked`, `embedded`, `retrying`.

## 1. Список документов

**Endpoint**: `GET /api/admin/documents`

**Параметры**:
*   `search`: Поиск по названию.
*   `tenant_id`.
*   `sort`: `name`, `created_at`, `-created_at`.

**Колонки таблицы**:
| Поле | Тип | Описание |
|------|-----|----------|
| `name` | string | Название (searchable, sortable) |
| `user.name` | string | Владелец (searchable) |
| `rag_status` | enum | Статус обработки (badge) |
| `created_at` | datetime | Дата создания |
| `rag_indexed_at` | datetime | Дата индексации (toggleable, hidden by default) |

## 2. Загрузка документа (Upload)

**Endpoint**: `POST /api/admin/documents`

**Тип запроса**: `multipart/form-data`

**Параметры**:
*   `file`: Binary. Поддерживаемые форматы: PDF, DOCX, PPTX, XLSX, HTML, MD, AsciiDoc, CSV, PNG, JPEG, TIFF, BMP, WEBP, VTT, XML. Макс: 30 МБ (настраивается через `UPLOAD_MAX_SIZE_MB`).
*   `name`: String (optional). Если пусто — берется из имени файла.
*   `tenant_id`: Int (обязательно для Super Admin).
*   `roles`: Array<Int> — ID ролей для ограничения доступа.
*   `permissions`: Array<Int>.

**Процесс**:
1.  Файл сохраняется через Spatie Media Library (диск `documents`).
2.  Создается запись `Document` с `rag_status = queued`.
3.  Триггерится Job для отправки в RAG (Redis Stream).
4.  `user_id` устанавливается автоматически (`auth()->id()`).

## 3. Обновление метаданных

**Endpoint**: `PUT /api/admin/documents/{id}`

**Параметры**:
*   `name`: Новое имя.
*   `roles`: Обновление привязки ролей.
*   `permissions`: Обновление привязки разрешений.

**Важно**: Роли/пермиссии сохраняются с `pivot.tenant_id`.

## 4. Удаление документа

**Endpoint**: `DELETE /api/admin/documents/{id}`

**Действие**: Удаляет запись, медиафайл, и векторы из Qdrant (через RAG API).
