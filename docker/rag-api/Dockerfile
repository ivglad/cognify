# syntax=docker/dockerfile:1.7

FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VENV_PATH=/opt/venv

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

FROM base AS builder

RUN python -m venv "$VENV_PATH"
ENV PATH="$VENV_PATH/bin:$PATH"

WORKDIR /build

COPY pyproject.toml README.md ./

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install --no-cache-dir "setuptools>=75.2,<76" "numpy<2" hatchling

RUN --mount=type=cache,target=/root/.cache/pip \
    (pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu130 torch torchvision torchaudio -U || \
     pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu124 torch torchvision torchaudio -U || \
     pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchvision torchaudio -U)

COPY libs ./libs
COPY rag ./rag

RUN python -m hatchling build

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir dist/*.whl && \
    rm -rf dist

RUN --mount=type=cache,target=/root/.cache/pip \
    if [ -d "./libs/docling" ]; then \
      pip install --no-cache-dir ./libs/docling; \
    fi

FROM base AS runtime

COPY --from=builder $VENV_PATH $VENV_PATH
ENV PATH="$VENV_PATH/bin:$PATH"

WORKDIR /app

COPY docker/rag-api/entrypoint.sh /usr/local/bin/docwise-rag-entrypoint
RUN chmod +x /usr/local/bin/docwise-rag-entrypoint

COPY rag/config ./rag/config

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/docwise-rag-entrypoint"]
CMD ["uvicorn", "rag.api.__init__:app", "--host", "0.0.0.0", "--port", "8000"]
