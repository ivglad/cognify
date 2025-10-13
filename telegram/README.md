# Telegram Service с транскрибацией аудио

Комплексный сервис для Telegram бота с возможностью транскрибации аудио сообщений через Yandex SpeechKit.

## Структура

```
services/telegram/
├── bot/                    # Telegram бот
│   ├── main.py            # Основной код бота
│   ├── test_integration.py # Тест интеграции
│   └── pyproject.toml     # Зависимости
├── docker-compose.yml     # Запуск всех сервисов
└── README.md             # Этот файл
```

## Быстрый старт

### 1. Настройка окружения

```bash
# Скопируйте пример конфигурации
cp .env.example .env

# Отредактируйте .env файл с вашими токенами
```

### 2. Запуск через Docker

```bash
# Запуск всех сервисов
docker-compose up --build

# Запуск в фоне
docker-compose up -d --build
```

### 3. Запуск для разработки

```bash
# Запустите SpeechKit сервис
cd ../yandex/speechkit
python run_server.py

# В другом терминале запустите бота
cd bot
uv sync
uv run test-integration  # Проверка интеграции
uv run bot              # Запуск бота
```

## Конфигурация

### Переменные окружения

```env
# Обязательные
TELEGRAM_BOT_TOKEN=         # Токен от @BotFather
YANDEX_CLOUD_IAM_TOKEN=     # IAM токен Yandex Cloud
YANDEX_FOLDER_ID=           # ID папки в Yandex Cloud

# Опциональные
EXTERNAL_API_URL=           # URL внешнего API
```

### Получение токенов

**Telegram Bot Token:**
1. Найдите [@BotFather](https://t.me/botfather)
2. Создайте нового бота: `/newbot`
3. Скопируйте токен

**Yandex Cloud токены:**
1. Установите [Yandex Cloud CLI](https://cloud.yandex.ru/docs/cli/quickstart)
2. Получите OAuth токен: https://oauth.yandex.ru/authorize?response_type=token&client_id=1a6990aa636648e9b2ef855fa7bec2fb
3. Инициализируйте CLI: `yc init`
4. Получите IAM токен: `yc iam create-token`
5. Получите Folder ID: `yc resource-manager folder list`

## Использование

1. **Запустите сервисы** (см. "Быстрый старт")
2. **Найдите бота** в Telegram по имени
3. **Отправьте `/start`** для начала работы
4. **Отправьте аудио** - голосовое сообщение или файл
5. **Получите текст** - бот вернет транскрипцию

## Поддерживаемые форматы

- 🎤 **Голосовые сообщения** (OGG)
- 🎵 **Аудио файлы** (MP3, WAV, M4A, OGG)
- 🌍 **Языки**: русский, английский

## Архитектура

```mermaid
graph LR
    A[Пользователь] --> B[Telegram Bot]
    B --> C[SpeechKit API]
    C --> D[Yandex Cloud]
    D --> C
    C --> B
    B --> A
```

## Мониторинг

### Логи

```bash
# Docker логи
docker-compose logs -f telegram-bot
docker-compose logs -f speechkit

# Локальные логи
# Выводятся в консоль при запуске
```

### Health Check

```bash
# Проверка SpeechKit API
curl http://localhost:8002/health

# Тест интеграции
cd bot && uv run test-integration
```

## Разработка

### Структура бота

- `main.py` - основная логика бота
- `handle_voice()` - обработка голосовых сообщений
- `handle_audio()` - обработка аудио файлов
- `transcribe_audio_file()` - интеграция с SpeechKit

### Добавление новых функций

1. Добавьте обработчик в `main.py`
2. Зарегистрируйте в `app.add_handler()`
3. Протестируйте локально
4. Обновите Docker образ

### Отладка

```bash
# Проверка подключения к API
cd bot && uv run test-integration

# Просмотр логов в реальном времени
docker-compose logs -f

# Перезапуск отдельного сервиса
docker-compose restart telegram-bot
```

## Производительность

- **Время обработки**: 2-10 секунд на аудио
- **Максимальный размер файла**: настраивается в SpeechKit
- **Concurrent пользователи**: ограничено Yandex Cloud квотами

## Безопасность

- Токены хранятся в переменных окружения
- Временные файлы автоматически удаляются
- Логи не содержат чувствительных данных
- Docker контейнеры изолированы

## Troubleshooting

### Бот не отвечает
- Проверьте токен бота
- Убедитесь что бот запущен
- Проверьте логи: `docker-compose logs telegram-bot`

### Ошибки транскрибации
- Проверьте SpeechKit сервис: `curl http://localhost:8002/health`
- Проверьте Yandex Cloud токены
- Убедитесь что файл в поддерживаемом формате

### Медленная обработка
- Проверьте интернет соединение
- Убедитесь что Yandex Cloud доступен
- Попробуйте меньший аудио файл