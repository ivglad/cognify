from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

import httpx
import time
from loguru import logger

from core.interfaces import EmbeddingProvider
from collections import OrderedDict
from threading import Lock

try:
    from transformers import AutoTokenizer
except ImportError:  # pragma: no cover
    AutoTokenizer = None

_DEFAULT_TIMEOUT = 30.0
_RETRY_ATTEMPTS = 3
_RETRY_DELAY_SECONDS = 0.5
_DEFAULT_MAX_REQUEST_TOKENS = 2048
_DEFAULT_TOKEN_MARGIN = 32
_DEFAULT_PROMPT_OVERHEAD_TOKENS: Mapping[str, int] = {"query": 32}




class _TokenizerService:
    """Локальный сервис подсчёта токенов с LRU-кэшем."""

    def __init__(self, model_id: str, cache_size: int = 2048) -> None:
        self._model_id = model_id
        self._cache_size = max(1, cache_size)
        self._cache: "OrderedDict[str, int]" = OrderedDict()
        self._lock = Lock()
        self._tokenizer: Any | None = None

    def count_tokens(self, text: str) -> int:
        """Возвращает количество токенов в тексте с учётом кэша."""
        cached = self._cache.get(text)
        if cached is not None:
            self._cache.move_to_end(text)
            return cached

        tokenizer = self._ensure_tokenizer()
        if tokenizer is None:
            count = len(text.split())
        else:
            count = len(tokenizer.encode(text, add_special_tokens=False))

        self._cache[text] = count
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return count

    def count_tokens_many(self, texts: Sequence[str]) -> list[int]:
        """Считает токены для последовательности строк, переиспользуя кэш."""
        return [self.count_tokens(text) for text in texts]

    def truncate_text(self, text: str, max_tokens: int) -> tuple[str, int]:
        """Усекает текст по лимиту токенов и возвращает пару (строка, количество токенов)."""
        if max_tokens <= 0:
            return "", 0
        tokenizer = self._ensure_tokenizer()
        if tokenizer is None:
            words = text.split()
            if len(words) <= max_tokens:
                count = len(words)
                self._cache[text] = count
                return text, count
            truncated_words = words[:max_tokens]
            truncated_text = " ".join(truncated_words)
            truncated_count = len(truncated_words)
            self._cache[truncated_text] = truncated_count
            return truncated_text, truncated_count

        tokens = tokenizer.encode(text, add_special_tokens=False)
        if len(tokens) <= max_tokens:
            count = len(tokens)
            self._cache[text] = count
            return text, count

        truncated_tokens = tokens[:max_tokens]
        truncated_text = tokenizer.decode(truncated_tokens, skip_special_tokens=True)
        truncated_count = len(truncated_tokens)
        self._cache[truncated_text] = truncated_count
        return truncated_text, truncated_count

    def _ensure_tokenizer(self) -> Any | None:
        """Лениво инициализирует токенайзер и возвращает его экземпляр."""
        if AutoTokenizer is None:
            return None
        if self._tokenizer is not None:
            return self._tokenizer
        with self._lock:
            if self._tokenizer is None:
                self._tokenizer = AutoTokenizer.from_pretrained(self._model_id, trust_remote_code=True)
        return self._tokenizer


@dataclass(slots=True)
class _RequestOptions:
    base_url: str
    endpoint: str
    model_id: str | None
    batch_size: int
    timeout: float
    verify_ssl: bool
    dimensions: int | None
    normalize: bool
    query_prompt_name: str
    document_prompt_name: str
    document_prompt_template: str
    document_default_title: str
    max_request_tokens: int


class TEIEmbeddingProvider(EmbeddingProvider):
    """Провайдер эмбеддингов, использующий Text Embeddings Inference."""

    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        opts = dict(options or {})
        base_url = str(opts.get("base_url") or "http://tei:80").rstrip("/")
        batch_size = int(opts.get("batch_size", 16))
        timeout = float(opts.get("timeout", _DEFAULT_TIMEOUT))
        verify_ssl = bool(opts.get("verify_ssl", True))
        dimensions = opts.get("dimensions", 768)
        normalize = bool(opts.get("normalize", True))
        query_prompt_name = str(opts.get("query_prompt_name", "query"))
        document_prompt_name = str(opts.get("document_prompt_name", "document"))
        document_prompt_template = str(
            opts.get("document_prompt_template", "title: {title} | text: ")
        )
        document_default_title = str(opts.get("document_default_title", "none"))
        endpoint = str(opts.get("endpoint", "/embed")) or "/embed"
        model_id = opts.get("model_id")
        max_request_tokens = int(opts.get("max_request_tokens", _DEFAULT_MAX_REQUEST_TOKENS))
        token_margin = int(opts.get("token_margin", _DEFAULT_TOKEN_MARGIN))
        prompt_overhead = opts.get("prompt_overhead_tokens", _DEFAULT_PROMPT_OVERHEAD_TOKENS)

        self._request_opts = _RequestOptions(
            base_url=base_url,
            endpoint=endpoint,
            model_id=str(model_id) if model_id else None,
            batch_size=max(1, batch_size),
            timeout=timeout,
            verify_ssl=verify_ssl,
            dimensions=int(dimensions) if dimensions is not None else None,
            normalize=normalize,
            query_prompt_name=query_prompt_name,
            document_prompt_name=document_prompt_name,
            document_prompt_template=document_prompt_template,
            document_default_title=document_default_title,
            max_request_tokens=max_request_tokens,
        )
        self._client = httpx.Client(
            base_url=self._request_opts.base_url,
            timeout=timeout,
            verify=verify_ssl,
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        )

        self._use_sparse = bool(opts.get("use_sparse", False))
        self._sparse_model_name = str(opts.get("sparse_model", "Qdrant/bm25"))
        self._sparse_batch_size = int(opts.get("sparse_batch_size", 64))
        self._sparse_model: Any = None
        tokenizer_model = self._request_opts.model_id or "google/embeddinggemma-300m"
        self._tokenizer = _TokenizerService(tokenizer_model)
        self._token_margin = max(0, token_margin)
        self._prompt_overhead_tokens = {
            str(key): int(value)
            for key, value in (prompt_overhead or {}).items()
        }

    def embed_dense(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт dense-эмбеддинги для текстов."""
        return self._embed(texts, prompt_name=None)

    def embed_query(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для поисковых запросов."""
        return self._embed(texts, prompt_name=self._request_opts.query_prompt_name)

    def embed_document(
        self,
        texts: Sequence[str],
        titles: Iterable[str | None] | None = None,
    ) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для документов с заголовками."""
        prepared_titles = (
            [self._resolve_title(title) for title in titles]
            if titles is not None
            else [self._request_opts.document_default_title] * len(texts)
        )
        inputs = [
            self._compose_document_input(text, title)
            for text, title in zip(texts, prepared_titles, strict=True)
        ]
        use_manual_prompt = bool(self._request_opts.document_prompt_template)
        if use_manual_prompt:
            return self._embed(inputs, prompt_name=None)
        return self._embed(list(texts), prompt_name=self._request_opts.document_prompt_name)

    def embed_sparse(self, texts: Sequence[str]) -> Sequence[dict[int, float]] | None:
        """Создаёт sparse-эмбеддинги для текстов."""
        if not self._use_sparse:
            return None
        model = self._get_sparse_model()
        if model is None:
            return None
        embeddings = list(model.embed(list(texts), batch_size=self._sparse_batch_size))
        mappings: list[dict[int, float]] = []
        for embedding in embeddings:
            vector: dict[int, float] = {}
            for index, value in zip(embedding.indices, embedding.values, strict=True):
                vector[int(index)] = float(value)
            mappings.append(vector)
        return mappings

    def close(self) -> None:
        """Закрывает HTTP-клиент."""
        self._client.close()

    def _embed(
        self,
        texts: Sequence[str],
        *,
        prompt_name: str | None,
    ) -> list[list[float]]:
        if not texts:
            return []

        opts = self._request_opts
        embeddings: list[list[float]] = []
        batches = self._build_batches(texts, prompt_name)
        for batch in batches:
            payload = self._build_payload(batch, prompt_name)
            response = self._post_with_retry(opts.endpoint, payload)
            data = response.json()
            vectors = self._extract_vectors(data)
            if len(vectors) != len(batch):
                raise ValueError("Количество эмбеддингов от TEI не совпало с размером батча")
            embeddings.extend(vectors)
        return embeddings

    def _build_batches(self, texts: Sequence[str], prompt_name: str | None) -> list[list[str]]:
        """Формирует батчи, укладывающиеся в лимит токенов TEI и заявленный batch_size."""
        opts = self._request_opts
        max_tokens = opts.max_request_tokens
        batch_limit = opts.batch_size
        safety_margin = self._token_margin
        overhead = self._prompt_overhead_tokens.get(prompt_name or "", 0)

        # Фиксируем исходные тексты, чтобы синхронно обрабатывать и переиспользовать токены.
        texts_list = list(texts)
        token_counts = self._tokenizer.count_tokens_many(texts_list)
        per_item_limit = max_tokens - safety_margin - overhead
        if per_item_limit <= 0:
            raise ValueError("Лимит токенов TEI слишком мал для заданных overhead и margin")

        prepared_texts: list[str] = []
        prepared_counts: list[int] = []

        for idx, (text, token_count) in enumerate(zip(texts_list, token_counts, strict=True)):
            current_text = text
            current_tokens = token_count
            if current_tokens > per_item_limit:
                # Усечение каждого текста до гарантированного лимита TEI.
                truncated_text, truncated_tokens = self._tokenizer.truncate_text(text, per_item_limit)
                logger.warning(
                    "Чанк был усечён до лимита токенов перед отправкой в TEI: index={idx} raw_tokens={token_count} "
                    "truncated_tokens={truncated_tokens} limit={per_item_limit} len_before={len_before} len_after={len_after} prompt={prompt_name}",
                    idx=idx,
                    token_count=token_count,
                    truncated_tokens=truncated_tokens,
                    per_item_limit=per_item_limit,
                    len_before=len(text),
                    len_after=len(truncated_text),
                    prompt_name=prompt_name or "",
                )
                current_text = truncated_text
                current_tokens = truncated_tokens
            if current_tokens > per_item_limit:
                logger.error(
                    "Чанк превышает лимит токенов после усечения: index={idx} truncated_tokens={current_tokens} "
                    "limit={per_item_limit} prompt={prompt_name} snippet={snippet}",
                    idx=idx,
                    current_tokens=current_tokens,
                    per_item_limit=per_item_limit,
                    prompt_name=prompt_name or "",
                    snippet=repr(current_text[:80]),
                )
                raise ValueError(
                    (
                        "Чанк #{} превышает лимит токенов модели TEI даже после усечения"
                    ).format(idx)
                )

            prepared_texts.append(current_text)
            prepared_counts.append(current_tokens)

        batches: list[list[str]] = []
        current: list[str] = []
        current_tokens = 0

        for idx, (text, token_count) in enumerate(zip(prepared_texts, prepared_counts, strict=True)):
            item_tokens = token_count + overhead
            if item_tokens + safety_margin > max_tokens:
                logger.error(
                    "Чанк превышает лимит токенов: index={idx} raw_tokens={token_count} overhead={overhead} "
                    "margin={safety_margin} total_with_margin={total_with_margin} max_tokens={max_tokens} len={len} prompt={prompt_name} snippet={snippet}",
                    idx=idx,
                    token_count=token_count,
                    overhead=overhead,
                    safety_margin=safety_margin,
                    total_with_margin=item_tokens + safety_margin,
                    max_tokens=max_tokens,
                    len=len(text),
                    prompt_name=prompt_name or "",
                    snippet=repr(text[:80]),
                )
                raise ValueError(
                    f"Чанк #{idx} превышает лимит токенов модели TEI (tokens={item_tokens}, len={len(text)})"
                )

            need_new_by_size = len(current) + 1 > batch_limit
            need_new_by_tokens = current_tokens + item_tokens + safety_margin > max_tokens
            if current and (need_new_by_size or need_new_by_tokens):
                batches.append(current)
                current = []
                current_tokens = 0

            current.append(text)
            current_tokens += item_tokens  # накапливаем фактическую длину батча

        if current:
            batches.append(current)

        return batches

    def _post_with_retry(self, endpoint: str, payload: Mapping[str, Any]) -> httpx.Response:
        """Повторяет запрос к TEI при временной недоступности."""
        last_error: Exception | None = None
        for attempt in range(1, _RETRY_ATTEMPTS + 1):
            try:
                response = self._client.post(endpoint, json=payload)
                response.raise_for_status()
                return response
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "TEI недоступен, повтор запроса",
                    endpoint=endpoint,
                    attempt=attempt,
                    max_attempts=_RETRY_ATTEMPTS,
                    error=str(exc),
                )
                if attempt == _RETRY_ATTEMPTS:
                    break
                delay = _RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
                time.sleep(delay)
        logger.error(
            "TEI недоступен после повторов",
            endpoint=endpoint,
            attempts=_RETRY_ATTEMPTS,
            error=str(last_error) if last_error else None,
        )
        raise RuntimeError("TEI недоступен для обработки запроса") from last_error

    def _build_payload(self, batch: list[str], prompt_name: str | None) -> dict[str, Any]:
        """Формирует тело запроса в зависимости от целевого endpoint."""
        opts = self._request_opts
        if opts.endpoint.endswith("/embed"):
            payload: dict[str, Any] = {
                "inputs": batch,
                "normalize": opts.normalize,
            }
            if prompt_name:
                payload["prompt_name"] = prompt_name
            if opts.dimensions is not None:
                payload["dimensions"] = opts.dimensions
            return payload

        if opts.endpoint.endswith("/v1/embeddings"):
            model_id = opts.model_id
            if not model_id:
                raise ValueError("model_id обязателен для использования endpoint /v1/embeddings")
            if prompt_name is not None:
                raise ValueError("prompt_name не поддерживается endpoint /v1/embeddings")
            payload = {
                "model": model_id,
                "input": batch,
                "encoding_format": "float",
            }
            if opts.dimensions is not None:
                payload["dimensions"] = opts.dimensions
            return payload

        raise ValueError("Неизвестный endpoint для TEI провайдера")

    def _extract_vectors(self, payload: Any) -> list[list[float]]:
        """Извлекает эмбеддинги из JSON-ответа TEI."""
        if isinstance(payload, Mapping):
            if "embeddings" in payload:
                raw_embeddings = payload["embeddings"]
            elif "data" in payload:
                raw_embeddings = [item.get("embedding") for item in payload["data"]]
            else:
                raise ValueError("TEI ответ не содержит эмбеддингов")
        elif isinstance(payload, Sequence) and not isinstance(payload, (str, bytes)):
            raw_embeddings = payload
        else:
            raise TypeError("Некорректный формат ответа TEI")

        vectors: list[list[float]] = []
        for vector in raw_embeddings or []:
            if not isinstance(vector, Sequence) or isinstance(vector, (str, bytes)):
                raise TypeError("Некорректный формат эмбеддинга в ответе TEI")
            vectors.append([float(value) for value in vector])
        if not vectors:
            raise ValueError("TEI ответ не содержит эмбеддингов")
        return vectors

    def _resolve_title(self, title: str | None) -> str:
        """Возвращает нормализованный заголовок или значение по умолчанию."""
        normalized = (title or "").strip()
        return normalized if normalized else self._request_opts.document_default_title

    def _compose_document_input(self, text: str, title: str) -> str:
        """Формирует строку документа с учётом шаблона заголовка."""
        prefix = self._request_opts.document_prompt_template.format(title=title)
        return f"{prefix}{text}" if prefix else text

    def _get_sparse_model(self):
        """Лениво инициализирует sparse-модель fastembed (если включена)."""
        if not self._use_sparse:
            return None
        if self._sparse_model is None:
            from fastembed import SparseTextEmbedding

            self._sparse_model = SparseTextEmbedding(
                model_name=self._sparse_model_name,
                batch_size=self._sparse_batch_size,
            )
        return self._sparse_model


def create_embedding_provider(options: Mapping[str, Any] | None = None) -> TEIEmbeddingProvider:
    """Создаёт TEI-провайдер с указанными опциями."""
    return TEIEmbeddingProvider(options)
