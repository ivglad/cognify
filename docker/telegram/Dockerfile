FROM python:3.11-slim

WORKDIR /app

ARG APP_UID=1000
ARG APP_GID=1000

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY integrations/telegram/pyproject.toml ./

RUN uv sync --no-dev

COPY integrations/telegram/ .

RUN mkdir -p downloads audio && \
    groupadd -g ${APP_GID} app && \
    useradd -u ${APP_UID} -g app --create-home --shell /bin/bash app && \
    chown -R app:app /app

USER app

CMD ["uv", "run", "python", "bot.py"]
