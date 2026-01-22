# 01. Инфопанель (Dashboard)

## Обзор
Модуль предоставляет статистическую информацию для главной страницы админ-панели.
Все эндпоинты поддерживают фильтрацию по `?tenant_id=` (доступно только Супер-админу).

## 1. Статистика (Counters)
Получение сводных счетчиков для верхних виджетов.

**Endpoint**: `GET /api/admin/dashboard/stats`

**Параметры**:
*   `tenant_id` (optional, int): ID организации.

**Ответ**:
```json
{
  "success": true,
  "data": {
    "today_messages": 150,      // Сообщений за сегодня
    "total_messages": 12500,    // Всего сообщений
    "documents_count": 45,      // Загружено документов
    "users_count": 12           // Пользователей (в тенанте или всего)
  }
}
```

## 2. График сообщений (Messages Chart)
Динамика сообщений по дням с разбивкой по типам (Text, Voice, RAG).

**Endpoint**: `GET /api/admin/dashboard/charts/messages`

**Параметры**:
*   `period` (optional, string): Период выборки (`7`, `14`, `30`). Default: `7`.
*   `tenant_id` (optional, int).

**Ответ**:
```json
{
  "success": true,
  "data": {
    "labels": ["01.01", "02.01", "03.01", ...],
    "datasets": [
      {
        "label": "Текст",
        "data": [10, 12, 15, ...],
        "color": "success" // или hex код
      },
      {
        "label": "Голос",
        "data": [2, 5, 1, ...],
        "color": "info"
      },
      {
        "label": "RAG",
        "data": [5, 8, 12, ...],
        "color": "warning"
      }
    ]
  }
}
```

## 3. График ресурсов AI (AI Resources Chart)
Статистика потребления токенов и запросов к LLM.

**Endpoint**: `GET /api/admin/dashboard/charts/resources`

**Параметры**:
*   `period` (optional, string): Период выборки (`7`, `14`, `30`). Default: `7`.
*   `tenant_id` (optional, int).

**Ответ**:
```json
{
  "success": true,
  "data": {
    "labels": ["01.01", "02.01", "03.01", ...],
    "datasets": [
      {
        "label": "Токены",
        "data": [1500, 3200, 5000, ...], // Количество токенов
        "color": "primary"
      }
    ]
  }
}
```
