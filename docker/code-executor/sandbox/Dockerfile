# Минимальный образ Python для выполнения LLM-сгенерированного кода
# Только безопасные библиотеки для обработки данных

FROM python:3.11-slim

# Устанавливаем только необходимые библиотеки
RUN pip install --no-cache-dir \
    polars>=1.1 \
    "numpy>=1.26,<2"

# Создаём непривилегированного пользователя
RUN useradd -m -s /bin/bash -u 1000 sandbox

# Переключаемся на пользователя sandbox
USER sandbox
WORKDIR /home/sandbox

# Точка входа — Python интерпретатор
ENTRYPOINT ["python"]
