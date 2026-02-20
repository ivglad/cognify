---
name: integrations-python
description: "Разработка интеграционных Python-сервисов в `integrations/`: Telegram Bot (aiogram), SpeechKit (FastAPI), LLM Proxy конфигурация и Code Executor sandbox. Используйте, когда задача связана с внешними API, ботами, STT, LLM-маршрутизацией или безопасным выполнением кода."
---

# Integrations Development (Python)

## 1. Доменные зоны

- `integrations/telegram` — aiogram-бот и tenant-aware маршрутизация.
- `integrations/speech/yandex` — STT-сервис FastAPI (`app/main.py`).
- `integrations/llm-proxy` — конфиг OpenAI-совместимого прокси (`config.yaml`, `config.example.yaml`).
- `integrations/code-executor` — sandbox выполнения Python-кода (`app/main.py`).

## 2. Reuse-First workflow

1. Найди существующий сервис/handler/конфиг в целевой интеграции.
2. Расширяй текущую структуру модулей (`handlers`, `services`, `app/*`), не создавай альтернативные слои без необходимости.
3. Используй текущие модели конфигурации (`pydantic-settings`, `.env`, `config.example.yaml`).
4. Проверяй совместимость с backend и RAG до изменения контракта.

## 3. Telegram Bot

- Сохраняй асинхронный стиль и tenant-контекст во всех handler-цепочках.
- Не храни состояние в глобальных mutable объектах.
- Изменения в approval/middleware делай обратно совместимо с текущими сценариями модерации.
- Учитывай текущий runtime-паттерн multi-bot manager (`services/bot_manager.py`) и контракты backend API-клиента (`services/api_client.py`).

## 4. Speech Service

- Валидируй `file_path` как безопасный относительный путь внутри ожидаемого volume.
- Контролируй ошибки внешнего STT API без утечки чувствительных данных.
- Не убирай health-check (`GET /health`) и стабильный контракт `POST /transcribe`.
- Не ломай совместимость с backend/telegram, где `file_path` формируется относительно tenant storage.

## 5. LLM Proxy

- Изменения в `integrations/llm-proxy/config.yaml` синхронизируй с `config.example.yaml`.
- Учитывай, что прокси используется backend (`LlmProxyService`) и RAG.
- Не вводи конфликтующие алиасы/маршруты моделей без проверки клиентов.
- Учитывай публикацию прокси через nginx по префиксу `/api/llm/` при внешнем доступе.

## 6. Code Executor (безопасность обязательна)

- Сохраняй AST-валидацию и ограничения sandbox.
- Не ослабляй network/resource/time limits без явного запроса и анализа риска.
- Любые изменения `POST /execute` делай обратно совместимо с RAG-клиентом.
- Учитывай, что сервис работает через Docker socket и читает данные из `rag_data` в режиме read-only.

## 7. Общие правила

- Любой внешний вызов выполняй с timeout и обработкой ошибок.
- Логируй событийно с контекстом tenant/request/job, где применимо.
- Не коммить секреты; обновляй `.env.example`/пример-конфиги при изменении обязательных переменных.

## 8. Анти-паттерны

- Дублирование HTTP-клиент логики по разным файлам вместо общего сервиса.
- Прямое изменение runtime-конфига без обновления шаблонов.
- Ослабление ограничений sandbox для «быстрого фикса».
- Ломающие контракт изменения без синхронной правки потребителей.

## 9. Проверка перед завершением

Для затронутого сервиса выполни минимум compile/smoke-check:

```bash
# telegram
cd integrations/telegram
uv run python -m compileall .
```

```bash
# speech
cd integrations/speech/yandex
uv run python -m compileall .
```

```bash
# code-executor
cd integrations/code-executor
uv run python -m compileall .
```

При изменении docker/run-поведения дополнительно проверь запуск через `make up` и логи нужного сервиса.
