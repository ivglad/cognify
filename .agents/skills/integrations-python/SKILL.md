---
name: integrations-python
description: Разработка интеграционных Python-сервисов в `integrations/`: Telegram Bot (aiogram), SpeechKit (FastAPI), LLM Proxy конфигурация, Code Executor sandbox. Используйте, когда задача связана с внешними интеграциями, ботами, STT, проксированием LLM или безопасным выполнением кода.
---

# Integrations Development (Python)

## 1. Telegram Bot (`integrations/telegram`)

### Стек

- `aiogram 3.x`
- `httpx`
- `pydantic-settings`
- пакетный менеджер: `uv`

### Архитектура

- Менеджер: `services/bot_manager.py`.
- Поддержка нескольких tenant-ботов (динамическая загрузка из backend API).
- Handlers: `handlers/commands.py`, `handlers/messages.py`, `handlers/voice.py`.
- Middleware approval: `middlewares/approval.py`.

### Правила

- Все handler-ы асинхронные.
- Не храните состояние в глобальных mutable объектах.
- Учитывайте tenant-контекст в каждом потоке обработки.

## 2. Speech Service (`integrations/speech/yandex`)

### Стек

- FastAPI
- `httpx`
- `pydantic`
- `uv`

### API

- `GET /health`
- `POST /transcribe` (`file_path`, `language`)

### Правила

- `file_path` должен быть безопасным относительным путём внутри ожидаемого volume.
- Ошибки внешнего API возвращайте контролируемо, без утечки чувствительных деталей.

## 3. LLM Proxy (`integrations/llm-proxy`)

- Конфиг: `integrations/llm-proxy/config.yaml`.
- Шаблон: `integrations/llm-proxy/config.example.yaml`.
- Внутренний адрес: `http://llm-proxy:8317/`.
- Внешний доступ через nginx: `/api/llm/`.

Изменения маршрутизации моделей должны быть совместимы с backend (`LlmProxyService`, admin endpoints) и RAG-клиентом.

## 4. Code Executor (`integrations/code-executor`)

### Назначение

Безопасное выполнение Python-кода (LLM-generated) в sandbox-контейнере.

### API

- `GET /health`
- `POST /execute`

### Безопасность (обязательно)

- AST-валидация кода.
- Изоляция контейнера (без сети, read-only, лимиты ресурсов).
- Таймаут выполнения.

### Интеграционный контекст

- Сервис используется RAG (`rag/api/services/code_executor.py`).
- При изменении payload/response обязательно проверьте обратную совместимость.

## 5. Общие правила для integrations

- Конфигурация через `.env` + `pydantic-settings`.
- Любой внешний вызов (backend, Yandex, LLM) должен иметь timeout и обработку ошибок.
- Логируйте событийно: действие, tenant/context, результат.
- Не коммитьте токены/ключи/секреты.

## 6. Проверка перед завершением

Для изменённого сервиса:

```bash
# пример
cd integrations/telegram
uv run python -m compileall .
```

Либо эквивалентный smoke-check запуска контейнера через `make up` и логи соответствующего сервиса.
