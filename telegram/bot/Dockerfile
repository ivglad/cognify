FROM python:3.13-slim

WORKDIR /app

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем uv
RUN pip install uv

# Копируем файлы проекта
COPY pyproject.toml uv.lock* ./
COPY . .

# Устанавливаем зависимости
RUN uv sync --frozen

# Создаем директорию для загрузок
RUN mkdir -p downloads

# Запускаем бота
CMD ["uv", "run", "bot"]