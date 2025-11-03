FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VENV_PATH=/opt/venv
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1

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

WORKDIR /app

FROM base AS builder

RUN python -m venv "$VENV_PATH"
ENV PATH="$VENV_PATH/bin:$PATH"

WORKDIR /build

COPY pyproject.toml README.md ./

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install --no-cache-dir --no-compile "setuptools>=75.2,<76" "numpy<2" hatchling

COPY libs ./libs
COPY rag ./rag

RUN python -m hatchling build

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir --no-compile dist/*.whl && \
    rm -rf dist

RUN --mount=type=cache,target=/root/.cache/pip \
    if [ -d "./libs/docling" ]; then \
      pip install --no-cache-dir --no-compile ./libs/docling; \
    fi

FROM base AS runtime-base

COPY --from=builder $VENV_PATH $VENV_PATH
ENV PATH="$VENV_PATH/bin:$PATH"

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
ARG TORCH_VERSION=2.9.0
ARG ONNXRUNTIME_VERSION=1.23.2

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir --no-compile --index-url "${TORCH_CPU_INDEX_URL}" "torch==${TORCH_VERSION}" && \
    pip install --no-cache-dir --no-compile "onnxruntime==${ONNXRUNTIME_VERSION}"

COPY rag/config ./rag/config

FROM runtime-base AS runtime-gpu

ARG TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu124
ARG TORCH_VERSION=2.9.0
ARG ONNXRUNTIME_GPU_VERSION=1.23.2

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir --no-compile --index-url "${TORCH_CUDA_INDEX_URL}" "torch==${TORCH_VERSION}" && \
    pip install --no-cache-dir --no-compile "onnxruntime-gpu==${ONNXRUNTIME_GPU_VERSION}"

COPY rag/config ./rag/config
