FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY integrations/telegram/pyproject.toml integrations/telegram/uv.lock* ./

RUN uv sync --frozen --no-dev

COPY integrations/telegram/ .

RUN mkdir -p downloads && \
    useradd --create-home --shell /bin/bash app && \
    chown -R app:app /app

USER app

CMD ["uv", "run", "python", "bot.py"]
