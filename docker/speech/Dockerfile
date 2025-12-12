FROM python:3.11-slim

ARG APP_UID=1000
ARG APP_GID=1000

WORKDIR /app

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY integrations/speech/yandex/pyproject.toml ./

RUN uv sync --no-dev

COPY integrations/speech/yandex/app ./app

RUN mkdir -p /app && \
    groupadd -g ${APP_GID} app && \
    useradd -u ${APP_UID} -g app --create-home --shell /bin/bash app && \
    chown -R app:app /app

USER app

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
