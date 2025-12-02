from __future__ import annotations

import json
from collections import defaultdict
from typing import Any, Iterable, Mapping, MutableMapping, Sequence

import infinity
import polars as pl
from infinity.common import ConflictType, NetworkAddress

from core.interfaces import VectorDBAdapter
from core.types import Chunk, EmbeddedChunk, RetrievalResult


class InfinityVectorDBAdapter(VectorDBAdapter):
    """Адаптер для работы с векторной базой данных Infinity."""
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        self._options = dict(options or {})
        self._host = self._options.get("host", "infinity")
        self._port = int(self._options.get("port", 23817))
        self._path = self._options.get("path")
        self._database = self._options.get("database", "default_db")
        self._table_name = self._options.get("table", "rag_chunks")
        self._vector_field = self._options.get("vector_field", "vector")
        self._text_field = self._options.get("text_field", "text")
        self._metadata_field = self._options.get("metadata_field", "metadata")
        self._dense_dim = int(self._options.get("dense_dim", 768))
        self._metric = self._options.get("metric", "cosine")
        self._batch_size = int(self._options.get("batch_size", 64))
        self._rrf_k = int(self._options.get("rrf_k", 60))

        self._client = self._connect()
        self._database_handle = self._ensure_database()
        self._table = self._ensure_table()

    def __del__(self) -> None:
        """Корректно закрывает соединение с базой данных."""
        try:
            if hasattr(self, "_client") and self._client is not None:
                self._client.disconnect()
        except Exception:  # noqa: BLE001 - best-effort cleanup
            pass

    def _connect(self):
        """Устанавливает соединение с Infinity по пути или сетевому адресу."""
        if self._path:
            return infinity.connect(self._path)
        return infinity.connect(NetworkAddress(self._host, self._port))

    def _ensure_database(self):
        """Создаёт базу данных если она отсутствует и возвращает её хэндл."""
        try:
            return self._client.get_database(self._database)
        except Exception:
            self._client.create_database(self._database, ConflictType.Ignore)
            return self._client.get_database(self._database)

    def _ensure_table(self):
        """Создаёт таблицу для хранения векторов если она отсутствует."""
        schema = {
            "tenant_id": {"type": "varchar"},
            "document_id": {"type": "varchar"},
            "chunk_id": {"type": "varchar"},
            self._text_field: {"type": "varchar"},
            "modality": {"type": "varchar"},
            self._metadata_field: {"type": "varchar"},
            self._vector_field: {"type": f"vector, {self._dense_dim}, float"},
        }
        try:
            self._database_handle.create_table(
                self._table_name,
                schema,
                ConflictType.Ignore,
            )
        except Exception:
            pass
        return self._database_handle.get_table(self._table_name)

    def _escape(self, value: str) -> str:
        """Экранирует одинарные кавычки для SQL-запросов."""
        return value.replace("'", "''")

    def upsert(self, embeddings: Iterable[EmbeddedChunk]) -> None:
        """Добавляет или обновляет эмбеддинги в таблице."""
        rows: list[dict[str, Any]] = []
        chunk_ids: list[str] = []
        for embedded in embeddings:
            chunk_ids.append(embedded.chunk.chunk_id)
            metadata_json = json.dumps(embedded.chunk.metadata, ensure_ascii=False)
            rows.append(
                {
                    "tenant_id": embedded.chunk.tenant_id,
                    "document_id": embedded.chunk.document_id,
                    "chunk_id": embedded.chunk.chunk_id,
                    self._text_field: embedded.chunk.text,
                    "modality": embedded.chunk.modality,
                    self._metadata_field: metadata_json,
                    self._vector_field: list(map(float, embedded.vector)),
                }
            )

        if not rows:
            return

        # Удаляем существующие записи перед вставкой новых
        for chunk_id in chunk_ids:
            condition = f"chunk_id = '{self._escape(chunk_id)}'"
            self._table.delete(condition)

        # Вставляем данные пакетами
        for start in range(0, len(rows), self._batch_size):
            batch = rows[start : start + self._batch_size]
            self._table.insert(batch)

    def delete(
        self,
        tenant_id: str,
        document_id: str | list[str] | None = None,
    ) -> None:
        """Удаляет документы или весь тенант из векторной базы данных."""
        condition = f"tenant_id = '{self._escape(tenant_id)}'"

        if document_id:
            if isinstance(document_id, list):
                escaped_ids = [f"'{self._escape(did)}'" for did in document_id]
                condition += f" AND document_id IN ({', '.join(escaped_ids)})"
            else:
                condition += f" AND document_id = '{self._escape(document_id)}'"

        self._table.delete(condition)

    def hybrid_search(
        self,
        query: str,
        tenant_id: str,
        limit: int,
        plan: MutableMapping[str, Any],
    ) -> Sequence[RetrievalResult]:
        """Выполняет гибридный поиск с использованием векторов и текста."""
        dense_cfg = plan.get("dense") or {}
        text_cfg = plan.get("text") or {}
        fusion_cfg = plan.get("fusion") or {"type": "rrf", "k": self._rrf_k}

        # Строим дополнительный фильтр по document_ids
        extra_filter: str | None = None
        document_ids = plan.get("document_ids") if isinstance(plan, MutableMapping) else None
        if isinstance(document_ids, list) and document_ids:
            escaped_ids = [f"'{self._escape(did)}'" for did in document_ids]
            extra_filter = f"document_id IN ({', '.join(escaped_ids)})"

        results: list[list[tuple[Chunk, float]]] = []
        weights: list[float] = []

        dense_vector = dense_cfg.get("vector") or plan.get("query_vector")
        if dense_vector is not None:
            dense_results = self._search_dense(dense_cfg, dense_vector, tenant_id, limit, extra_filter)
            results.append(dense_results)
            weights.append(float(dense_cfg.get("weight", 1.0)))

        text_query = text_cfg.get("query") or plan.get("text_query") or query
        if text_query:
            text_results = self._search_text(text_cfg, text_query, tenant_id, limit, extra_filter)
            results.append(text_results)
            weights.append(float(text_cfg.get("weight", 1.0)))

        if not results:
            return []

        if len(results) == 1:
            single = results[0][:limit]
            return [RetrievalResult(chunk=chunk, score=score) for chunk, score in single]

        fused = self._fuse_results(results, weights, fusion_cfg, limit)
        return [RetrievalResult(chunk=chunk, score=score) for chunk, score in fused]

    def _search_dense(
        self,
        cfg: Mapping[str, Any],
        vector: Sequence[float],
        tenant_id: str,
        limit: int,
        extra_filter: str | None = None,
    ) -> list[tuple[Chunk, float]]:
        """Выполняет поиск по векторному представлению."""
        top_k = int(cfg.get("k", limit))
        metric = cfg.get("metric", self._metric)
        dtype = cfg.get("dtype", "float")
        vector_field = cfg.get("field", self._vector_field)

        filter_expr = f"tenant_id = '{self._escape(tenant_id)}'"
        if extra_filter:
            filter_expr += f" AND {extra_filter}"

        query = (
            self._table
            .output(self._output_columns(include_similarity=True))
            .filter(filter_expr)
            .match_dense(vector_field, list(map(float, vector)), dtype, metric, max(top_k, limit))
            .option({"total_hits_count": False})
        )

        df = self._execute(query)
        return self._extract_results(df, limit)

    def _search_text(
        self,
        cfg: Mapping[str, Any],
        text_query: str,
        tenant_id: str,
        limit: int,
        extra_filter: str | None = None,
    ) -> list[tuple[Chunk, float]]:
        """Выполняет полнотекстовый поиск."""
        top_k = int(cfg.get("k", limit))
        text_field = cfg.get("field", self._text_field)
        options = cfg.get("options", {})

        filter_expr = f"tenant_id = '{self._escape(tenant_id)}'"
        if extra_filter:
            filter_expr += f" AND {extra_filter}"

        query = (
            self._table
            .output(self._output_columns(include_similarity=False))
            .filter(filter_expr)
            .match_text(text_field, text_query, max(top_k, limit), options)
            .option({"total_hits_count": False})
        )

        df = self._execute(query)
        return self._extract_results(df, limit)

    def _execute(self, query) -> pl.DataFrame:
        """Выполняет запрос и возвращает результат в виде DataFrame."""
        result = query.to_pl()
        if isinstance(result, tuple):
            df, _ = result
        else:
            df = result
        if df is None:
            return pl.DataFrame()
        return df

    def _output_columns(self, include_similarity: bool) -> list[str]:
        """Формирует список колонок для вывода в результатах."""
        columns = [
            "chunk_id",
            "tenant_id",
            "document_id",
            self._text_field,
            "modality",
            self._metadata_field,
        ]
        if include_similarity:
            columns.append("_similarity")
        else:
            columns.append("_score")
        return columns

    def _extract_results(self, df: pl.DataFrame, limit: int) -> list[tuple[Chunk, float]]:
        """Извлекает результаты из DataFrame и преобразует их в объекты Chunk."""
        if df.is_empty():
            return []
        results: list[tuple[Chunk, float]] = []
        for row in df.iter_rows(named=True):
            metadata_raw = row.get(self._metadata_field)
            metadata = json.loads(metadata_raw) if metadata_raw else {}
            score = row.get("_similarity")
            if score is None:
                score = row.get("_score")
            if score is None:
                score = 0.0
            chunk = Chunk(
                chunk_id=row.get("chunk_id", ""),
                document_id=row.get("document_id", ""),
                tenant_id=row.get("tenant_id", ""),
                text=row.get(self._text_field, ""),
                modality=row.get("modality", "text"),
                metadata=metadata,
            )
            results.append((chunk, float(score)))
            if len(results) >= max(limit * 3, limit):
                break
        return results

    def _fuse_results(
        self,
        result_lists: Sequence[list[tuple[Chunk, float]]],
        weights: Sequence[float],
        fusion_cfg: Mapping[str, Any],
        limit: int,
    ) -> list[tuple[Chunk, float]]:
        """Объединяет результаты из нескольких источников с помощью RRF."""
        fusion_type = fusion_cfg.get("type", "rrf").lower()
        if fusion_type != "rrf":
            fusion_type = "rrf"
        rrf_k = int(fusion_cfg.get("k", self._rrf_k))

        scores: dict[str, float] = defaultdict(float)
        chunks: dict[str, Chunk] = {}

        for results, weight in zip(result_lists, weights, strict=True):
            if weight <= 0:
                continue
            for rank, (chunk, _base_score) in enumerate(results, start=1):
                contribution = weight / (rrf_k + rank)
                scores[chunk.chunk_id] += contribution
                chunks.setdefault(chunk.chunk_id, chunk)

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        fused: list[tuple[Chunk, float]] = []
        for chunk_id, score in ranked:
            fused.append((chunks[chunk_id], float(score)))
            if len(fused) >= limit:
                break
        return fused
