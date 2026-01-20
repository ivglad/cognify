FROM python:3.11-slim

ARG APP_UID=1000
ARG APP_GID=1000

WORKDIR /app

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY integrations/code-executor/pyproject.toml ./

RUN uv sync --no-dev

COPY integrations/code-executor/app ./app

RUN mkdir -p /app/data && \
    groupadd -g ${APP_GID} app && \
    useradd -u ${APP_UID} -g app --create-home --shell /bin/bash app && \
    chown -R app:app /app

# Не переключаемся на пользователя app, т.к. нужен доступ к docker.sock
# USER app

EXPOSE 8100

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8100"]
