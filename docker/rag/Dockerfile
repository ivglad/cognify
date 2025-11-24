FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    VENV_PATH=/app/.venv \
    PATH="/app/.venv/bin:$PATH" \
    UV_HTTP_TIMEOUT=6400

WORKDIR /app

RUN --mount=type=cache,target=/var/cache/apt --mount=type=cache,target=/var/lib/apt/lists \
    apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

FROM base AS builder

WORKDIR /app

# Create virtual environment
RUN uv venv $VENV_PATH

# Copy dependency files
COPY rag/pyproject.toml ./
# COPY rag/uv.lock ./

# Install dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-cache -r pyproject.toml

# Copy libs if needed
COPY libs ./libs
RUN --mount=type=cache,target=/root/.cache/uv \
    if [ -d "./libs/docling" ]; then \
      uv pip install --no-cache ./libs/docling; \
    fi

# Copy source code
COPY rag ./

# Install the project
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-cache .

FROM base AS runtime-base

# Copy virtual environment
COPY --from=builder $VENV_PATH $VENV_PATH

ENV HF_HOME=/cache/hf_cache \
    HF_HUB_ENABLE_HF_TRANSFER=1

RUN --mount=type=cache,target=/var/cache/apt --mount=type=cache,target=/var/lib/apt/lists \
    apt-get update \
    && apt-get install -y --no-install-recommends supervisor \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY docker/rag/entrypoint.sh /usr/local/bin/docwise-rag-entrypoint
RUN chmod +x /usr/local/bin/docwise-rag-entrypoint
COPY docker/rag/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

RUN mkdir -p /app/data /app/uploads

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/docwise-rag-entrypoint"]
CMD ["supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]

FROM runtime-base AS runtime-cpu

ARG TORCH_CPU_INDEX_URL=https://download.pytorch.org/whl/cpu
ARG TORCH_VERSION=2.9.1
ARG ONNXRUNTIME_VERSION=1.23.2

RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-cache --index-url "${TORCH_CPU_INDEX_URL}" "torch==${TORCH_VERSION}" && \
    uv pip install --no-cache "onnxruntime==${ONNXRUNTIME_VERSION}"

COPY rag/config ./rag/config

FROM runtime-base AS runtime-gpu

ARG TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu130
ARG TORCH_VERSION=2.9.1
ARG ONNXRUNTIME_GPU_VERSION=1.23.2

RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-cache --index-url "${TORCH_CUDA_INDEX_URL}" "torch==${TORCH_VERSION}" && \
    uv pip install --no-cache "onnxruntime-gpu==${ONNXRUNTIME_GPU_VERSION}"

COPY rag/config ./rag/config
