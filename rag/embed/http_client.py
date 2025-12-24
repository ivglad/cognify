"""HTTP-клиент для получения эмбеддингов от API сервиса."""

from __future__ import annotations

import os
import time
from typing import Any, Mapping, Sequence

import httpx
from loguru import logger

from core.interfaces import EmbeddingProvider


_DEFAULT_TIMEOUT = 60.0
_DEFAULT_BATCH_SIZE = 32
_RETRY_ATTEMPTS = 3
_RETRY_DELAY_SECONDS = 1.0


class EmbedHTTPClient(EmbeddingProvider):
    """
    HTTP-клиент для получения эмбеддингов от API сервиса.

    Используется воркерами для получения эмбеддингов без загрузки модели в память.
    Все запросы направляются к API, где модель уже загружена.
    """

    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        """
        Инициализирует HTTP-клиент.

        Args:
            options: Параметры конфигурации:
                - base_url: базовый URL API (по умолчанию http://localhost:8000)
                - endpoint: путь к endpoint (по умолчанию /embed)
                - timeout: таймаут запроса в секундах (по умолчанию 60)
                - batch_size: размер батча для обработки (по умолчанию 32)
                - api_key: ключ API для аутентификации (по умолчанию None)
        """
        opts = dict(options or {})

        self._base_url = str(opts.get("base_url", "http://localhost:8000")).rstrip("/")
        self._endpoint = str(opts.get("endpoint", "/embed"))
        self._timeout = float(opts.get("timeout", _DEFAULT_TIMEOUT))
        self._batch_size = int(opts.get("batch_size", _DEFAULT_BATCH_SIZE))
        self._api_key = str(opts.get("api_key") or os.environ.get("RAG_API_KEY", "")).strip()

        headers: dict[str, str] = {}
        if self._api_key:
            headers["X-API-Key"] = self._api_key

        # HTTP клиент с настройками соединений
        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=self._timeout,
            headers=headers,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=10),
        )

        logger.info(
            "HTTP-клиент эмбеддингов инициализирован",
            base_url=self._base_url,
            endpoint=self._endpoint,
        )

    def embed_dense(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт dense эмбеддинги через HTTP API."""
        return self._embed(texts, mode="dense", include_sparse=False)["embeddings"]

    def embed_query(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для поисковых запросов через HTTP API."""
        return self._embed(texts, mode="query", include_sparse=False)["embeddings"]

    def embed_document(
        self,
        texts: Sequence[str],
        titles: Sequence[str | None] | None = None,
    ) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для документов через HTTP API."""
        return self._embed(
            texts,
            mode="document",
            titles=list(titles) if titles else None,
            include_sparse=False,
        )["embeddings"]

    def embed_sparse(self, texts: Sequence[str]) -> Sequence[dict[int, float]] | None:
        """Создаёт sparse эмбеддинги через HTTP API."""
        result = self._embed(texts, mode="dense", include_sparse=True)
        return result.get("sparse")

    def close(self) -> None:
        """Закрывает HTTP-клиент."""
        self._client.close()

    def _embed(
        self,
        texts: Sequence[str],
        *,
        mode: str = "dense",
        titles: list[str] | None = None,
        include_sparse: bool = True,
    ) -> dict[str, Any]:
        """
        Внутренний метод для отправки запроса на эмбеддинги.

        Обрабатывает тексты батчами и объединяет результаты.
        """
        if not texts:
            return {"embeddings": [], "sparse": [] if include_sparse else None}

        texts_list = list(texts)
        all_embeddings: list[list[float]] = []
        all_sparse: list[dict[int, float]] = [] if include_sparse else []

        # Обработка батчами
        for start in range(0, len(texts_list), self._batch_size):
            batch = texts_list[start : start + self._batch_size]
            batch_titles = titles[start : start + self._batch_size] if titles else None

            payload = {
                "inputs": batch,
                "mode": mode,
                "include_sparse": include_sparse,
            }
            if batch_titles:
                payload["titles"] = batch_titles

            response_data = self._post_with_retry(payload)

            all_embeddings.extend(response_data.get("embeddings", []))
            if include_sparse and response_data.get("sparse"):
                # Преобразуем ключи из строк в int (JSON сериализует ключи как строки)
                sparse_batch = [
                    {int(k): v for k, v in item.items()}
                    for item in response_data["sparse"]
                ]
                all_sparse.extend(sparse_batch)

        result: dict[str, Any] = {"embeddings": all_embeddings}
        if include_sparse:
            result["sparse"] = all_sparse if all_sparse else None

        return result

    def _post_with_retry(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Отправляет POST запрос с повторными попытками при ошибках."""
        last_error: Exception | None = None

        for attempt in range(1, _RETRY_ATTEMPTS + 1):
            try:
                response = self._client.post(self._endpoint, json=payload)
                response.raise_for_status()
                return response.json()

            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "Ошибка HTTP запроса к API эмбеддингов, повтор",
                    endpoint=self._endpoint,
                    attempt=attempt,
                    max_attempts=_RETRY_ATTEMPTS,
                    error=str(exc),
                )

                if attempt < _RETRY_ATTEMPTS:
                    delay = _RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
                    time.sleep(delay)

        logger.error(
            "API эмбеддингов недоступен после всех попыток",
            endpoint=self._endpoint,
            attempts=_RETRY_ATTEMPTS,
            error=str(last_error) if last_error else None,
        )
        raise RuntimeError("API эмбеддингов недоступен") from last_error

    def __enter__(self) -> "EmbedHTTPClient":
        """Поддержка контекстного менеджера."""
        return self

    def __exit__(self, *args: Any) -> None:
        """Закрытие клиента при выходе из контекста."""
        self.close()
