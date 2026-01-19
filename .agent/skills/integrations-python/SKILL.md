---
name: integrations-python
description: Разработка интеграционных сервисов (Telegram Bot, Yandex SpeechKit). Стек - aiogram 3.x, FastAPI microservices, uv. Используйте, когда задача относится к `integrations/`, Telegram-боту (aiogram), обработчикам сообщений, STT/TTS через SpeechKit, или Python-микросервисам.
---

# Integrations Development (Python)

## 1. Telegram Bot (`integrations/telegram`)

Сервис для взаимодействия пользователей через Telegram.

### Стек

- **Framework**: `aiogram` 3.x (Асинхронный).
- **Dependency Manager**: `uv` (используйте `uv sync`, `uv add`).
- **Config**: `.env` + `pydantic-settings`.

### Архитектура

- **Bot Manager**: Класс `bot_manager` управляет запуском. Поддерживает мульти-тенантность (если бот обслуживает несколько организаций).
- **Handlers**: Обработчики команд и сообщений в папке `handlers/`.
- **Services**: Бизнес-логика взаимодействия с Backend API и SpeechKit вынесена в `services/`.

### Правила

- Все хендлеры должны быть асинхронными.
- Не храните состояние в глобальных переменных (используйте FSM aiogram или Redis).
- Логирование через стандартный `logging`.

---

## 2. Speech Service (`integrations/speech/yandex`)

Микросервис-обертка над Yandex SpeechKit API (STT/TTS).

### Стек

- **Framework**: FastAPI.
- **Dependency Manager**: `uv`.

### Архитектура

- **Endpoints**:
  - `POST /transcribe`: Принимает путь к файлу (в shared volume), отправляет в Yandex, возвращает текст.
- **Shared Volumes**: Аудиофайлы доступны через volume, сервис читает их с диска (не передавайте байты через JSON, если файлы большие).

### Правила

- Используйте Pydantic модели для Request/Response (`TranscribeRequest`, `TranscribeResponse`).
- Обрабатывайте ошибки сети/API и возвращайте корректные HTTP статусы или поле `success: false`.

---

## 3. LLM Proxy (`integrations/llm-proxy`)

`llm-proxy` — отдельный сервис прокси LLM с OpenAI-совместимым API.

### Конфигурация

- Файл конфигурации: `integrations/llm-proxy/config.yaml`.
- Шаблон: `integrations/llm-proxy/config.example.yaml`.

### Доступ

- Через nginx: `/api/llm/` (проксирование на `llm-proxy`).
- Внутри docker-сети: `http://llm-proxy:8317/`.
