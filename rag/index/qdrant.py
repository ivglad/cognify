from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any, Iterable, Mapping, MutableMapping, Sequence

from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    Filter,
    NamedSparseVector,
    Payload,
    PointStruct,
    SparseVector,
    SparseVectorParams,
    VectorParams,
)

from rag.core.interfaces import VectorDBAdapter
from rag.core.types import Chunk, EmbeddedChunk, RetrievalResult


class QdrantVectorDBAdapter(VectorDBAdapter):
    """Адаптер для работы с векторной базой данных Qdrant."""
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        opts = dict(options or {})
        self._collection = str(opts.get("collection", "dw_chunks"))
        self._dim = int(opts.get("dense_dim", 768))
        self._distance = Distance.COSINE
        self._use_sparse = bool(opts.get("use_sparse", False))
        self._dense_weight = float(opts.get("dense_weight", 1.0))
        self._sparse_weight = float(opts.get("sparse_weight", 1.0))
        self._fusion_cfg_default: Mapping[str, Any] = opts.get("fusion", {"type": "rrf", "k": 60})
        self._client = QdrantClient(
            host=opts.get("host", "qdrant"),
            port=int(opts.get("port", 6333)),
            timeout=float(opts.get("timeout", 10.0)),
        )

        self._ensure_collection()

    def _ensure_collection(self) -> None:
        """Создаёт коллекцию если она отсутствует."""
        collections = self._client.get_collections().collections
        if any(item.name == self._collection for item in collections):
            return
        if self._use_sparse:
            self._client.recreate_collection(
                collection_name=self._collection,
                vectors_config={
                    "dense": VectorParams(size=self._dim, distance=self._distance),
                },
                sparse_vectors_config={
                    "sparse": SparseVectorParams(),
                },
            )
        else:
            self._client.recreate_collection(
                collection_name=self._collection,
                vectors_config=VectorParams(size=self._dim, distance=self._distance),
            )

    def upsert(self, embeddings: Iterable[EmbeddedChunk]) -> None:
        """Добавляет или обновляет эмбеддинги в коллекции."""
        points: list[PointStruct] = []
        for embedded in embeddings:
            payload: Payload = {
                "tenant_id": embedded.chunk.tenant_id,
                "document_id": embedded.chunk.document_id,
                "chunk_id": embedded.chunk.chunk_id,
                "text": embedded.chunk.text,
                "modality": embedded.chunk.modality,
                "metadata": dict(embedded.chunk.metadata),
            }
            vectors: Mapping[str, Any]
            if self._use_sparse and embedded.sparse_vector:
                indices = sorted(embedded.sparse_vector.keys())
                values = [float(embedded.sparse_vector[i]) for i in indices]
                sparse_vector = SparseVector(indices=indices, values=values)
                vectors = {
                    "dense": list(embedded.vector),
                    "sparse": sparse_vector,
                }
            else:
                vectors = list(embedded.vector)
            point_id = uuid.uuid5(uuid.NAMESPACE_URL, f"docwise:chunk:{embedded.chunk.chunk_id}")
            point = PointStruct(
                id=str(point_id),
                vector=vectors,
                payload=payload,
            )
            points.append(point)

        if points:
            self._client.upsert(collection_name=self._collection, points=points)

    def _build_filter(self, tenant_id: str, plan: MutableMapping[str, Any]) -> Filter | None:
        """Строит фильтр для запросов с tenant_id и дополнительными фильтрами."""
        must: list[Mapping[str, Any]] = [{"key": "tenant_id", "match": {"value": tenant_id}}]
        filters: Mapping[str, Any] | None = plan.get("filters") if isinstance(plan, MutableMapping) else None
        if filters:
            for key, value in filters.items():
                must.append({"key": key, "match": {"value": value}})
        return Filter(must=must)

    def hybrid_search(
        self,
        query: str,
        tenant_id: str,
        limit: int,
        plan: MutableMapping[str, Any],
    ) -> Sequence[RetrievalResult]:
        """Выполняет гибридный поиск по dense и sparse векторам."""
        filter_ = self._build_filter(tenant_id, plan)

        dense_plan = plan.get("dense", {}) if isinstance(plan, MutableMapping) else {}
        sparse_plan = plan.get("sparse", {}) if isinstance(plan, MutableMapping) else {}
        fusion_plan = plan.get("fusion", {}) if isinstance(plan, MutableMapping) else {}

        results: list[list[tuple[Chunk, float]]] = []
        weights: list[float] = []

        dense_vector = dense_plan.get("vector")
        if dense_vector is not None:
            dense_results = self._search_dense(
                dense_plan,
                list(dense_vector),
                tenant_id,
                limit,
                filter_,
            )
            if dense_results:
                results.append(dense_results)
                weights.append(float(dense_plan.get("weight", self._dense_weight)))

        sparse_vector = sparse_plan.get("vector") if self._use_sparse else None
        if sparse_vector:
            sparse_results = self._search_sparse(
                sparse_plan,
                sparse_vector,
                tenant_id,
                limit,
                filter_,
            )
            if sparse_results:
                results.append(sparse_results)
                weights.append(float(sparse_plan.get("weight", self._sparse_weight)))

        if not results:
            return []

        if len(results) == 1:
            single = results[0][:limit]
            return [RetrievalResult(chunk=chunk, score=score) for chunk, score in single]

        fused = self._fuse_results(results, weights, fusion_plan or self._fusion_cfg_default, limit)
        return [RetrievalResult(chunk=chunk, score=score) for chunk, score in fused]

    def _search_dense(
        self,
        cfg: Mapping[str, Any],
        vector: Sequence[float],
        tenant_id: str,
        limit: int,
        filter_: Filter | None,
    ) -> list[tuple[Chunk, float]]:
        """Выполняет поиск по dense-векторам."""
        top_k = int(cfg.get("k", limit))
        response = self._client.search(
            collection_name=self._collection,
            query_vector=("dense", list(vector)),
            query_filter=filter_,
            limit=max(top_k, limit),
            with_payload=True,
        )
        return self._extract_results(response, tenant_id, limit)

    def _search_sparse(
        self,
        cfg: Mapping[str, Any],
        vector_map: Mapping[int, float],
        tenant_id: str,
        limit: int,
        filter_: Filter | None,
    ) -> list[tuple[Chunk, float]]:
        """Выполняет поиск по sparse-векторам."""
        top_k = int(cfg.get("k", limit))
        indices = sorted(vector_map.keys())
        if not indices:
            return []
        values = [float(vector_map[i]) for i in indices]
        sparse_vector = SparseVector(indices=indices, values=values)
        named_sparse_vector = NamedSparseVector(name="sparse", vector=sparse_vector)
        response = self._client.search(
            collection_name=self._collection,
            query_vector=named_sparse_vector,
            query_filter=filter_,
            limit=max(top_k, limit),
            with_payload=True,
        )
        return self._extract_results(response, tenant_id, limit)

    def _extract_results(self, response, tenant_id: str, limit: int) -> list[tuple[Chunk, float]]:
        """Извлекает результаты из ответа Qdrant и преобразует в объекты Chunk."""
        items: list[tuple[Chunk, float]] = []
        for point in response:
            payload = point.payload or {}
            chunk_payload = payload.get("metadata", {})
            chunk = Chunk(
                chunk_id=payload.get("chunk_id", str(point.id)),
                document_id=payload.get("document_id", ""),
                tenant_id=payload.get("tenant_id", tenant_id),
                text=payload.get("text", ""),
                modality=payload.get("modality", "text"),
                metadata=chunk_payload,
            )
            items.append((chunk, float(point.score)))
            if len(items) >= max(limit * 3, limit):
                break
        return items

    def _fuse_results(
        self,
        result_lists: Sequence[list[tuple[Chunk, float]]],
        weights: Sequence[float],
        fusion_cfg: Mapping[str, Any],
        limit: int,
    ) -> list[tuple[Chunk, float]]:
        """Объединяет результаты поиска с использованием RRF (Reciprocal Rank Fusion)."""
        fusion_type = str(fusion_cfg.get("type", "rrf")).lower()
        if fusion_type != "rrf":
            fusion_type = "rrf"
        rrf_k = int(fusion_cfg.get("k", 60))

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
