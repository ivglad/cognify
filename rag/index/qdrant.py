from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any, Iterable, Mapping, MutableMapping, Sequence
from loguru import logger

from qdrant_client import QdrantClient, models as qmodels

from core.interfaces import Normalizer, VectorDBAdapter
from core.types import Chunk, EmbeddedChunk, RetrievalResult


class QdrantVectorDBAdapter(VectorDBAdapter):
    """Адаптер для работы с векторной базой данных Qdrant.
    
    Поддерживает multi-tenant архитектуру с изолированными коллекциями per-tenant.
    Формат коллекции: tenant_<tenant_id>__chunks
    """
    
    # Префикс и суффикс для формирования имени коллекции
    COLLECTION_PREFIX = "tenant_"
    COLLECTION_SUFFIX = "__chunks"
    
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        opts = dict(options or {})
        self._dim = int(opts.get("dense_dim", 768))
        self._distance = qmodels.Distance.COSINE
        self._use_sparse = bool(opts.get("use_sparse", False))
        self._fusion_cfg_default: Mapping[str, Any] = opts.get("fusion", {"type": "rrf", "k": 60})
        self._client = QdrantClient(
            host=opts.get("host", "qdrant"),
            port=int(opts.get("port", 6333)),
            timeout=float(opts.get("timeout", 10.0)),
        )
        
        # Нормализатор для извлечения ключевых слов (инъектируется через set_normalizer)
        self._normalizer: Normalizer | None = None
        
        # Кэш существующих коллекций для избежания лишних запросов
        self._existing_collections: set[str] = set()

    def _get_collection_name(self, tenant_id: str) -> str:
        """Возвращает имя коллекции для конкретного тенанта.
        
        Формат: tenant_<tenant_id>__chunks
        """
        return f"{self.COLLECTION_PREFIX}{tenant_id}{self.COLLECTION_SUFFIX}"

    def _ensure_collection(self, tenant_id: str) -> str:
        """Создаёт коллекцию для тенанта если она отсутствует.
        
        Returns:
            Имя коллекции
        """
        collection_name = self._get_collection_name(tenant_id)
        
        # Проверяем кэш
        if collection_name in self._existing_collections:
            return collection_name
        
        # Проверяем существование в Qdrant
        collections = self._client.get_collections().collections
        if any(item.name == collection_name for item in collections):
            self._existing_collections.add(collection_name)
            return collection_name
        
        # Создаём новую коллекцию
        logger.info(f"Создание коллекции для tenant_id={tenant_id}: {collection_name}")
        if self._use_sparse:
            self._client.recreate_collection(
                collection_name=collection_name,
                vectors_config={
                    "dense": qmodels.VectorParams(size=self._dim, distance=self._distance),
                },
                sparse_vectors_config={
                    "sparse": qmodels.SparseVectorParams(),
                },
            )
        else:
            self._client.recreate_collection(
                collection_name=collection_name,
                vectors_config=qmodels.VectorParams(size=self._dim, distance=self._distance),
            )
        
        self._ensure_payload_indexes(collection_name)
        self._existing_collections.add(collection_name)
        return collection_name

    def _ensure_payload_indexes(self, collection_name: str) -> None:
        """Гарантирует наличие индексов по основным полям payload."""
        indexed_fields = (
            "document_id",
            "metadata.page_name",
        )
        # Создаем keyword индексы
        for field in indexed_fields:
            try:
                self._client.create_payload_index(
                    collection_name=collection_name,
                    field_name=field,
                    field_schema=qmodels.PayloadSchemaType.KEYWORD,
                )
            except Exception:
                continue
        
        # Создаем полнотекстовый индекс для поля text
        try:
            self._client.create_payload_index(
                collection_name=collection_name,
                field_name="text",
                field_schema=qmodels.PayloadSchemaType.TEXT,
            )
        except Exception:
            pass

    def set_normalizer(self, normalizer: Normalizer) -> None:
        """Устанавливает нормализатор для извлечения ключевых слов.
        
        Args:
            normalizer: Экземпляр нормализатора (например, SpacyNormalizer)
        """
        self._normalizer = normalizer

    def upsert(self, embeddings: Iterable[EmbeddedChunk]) -> None:
        """Добавляет или обновляет эмбеддинги в коллекцию тенанта."""
        # Группируем эмбеддинги по tenant_id для батчевого upsert в разные коллекции
        tenant_points: dict[str, list[qmodels.PointStruct]] = defaultdict(list)
        
        for embedded in embeddings:
            tenant_id = embedded.chunk.tenant_id
            metadata = self._normalize_metadata(embedded.chunk.metadata)
            payload: qmodels.Payload = {
                "document_id": embedded.chunk.document_id,
                "chunk_id": embedded.chunk.chunk_id,
                "text": embedded.chunk.text,
                "modality": embedded.chunk.modality,
                "metadata": metadata,
            }
            vectors: Mapping[str, Any]
            if self._use_sparse and embedded.sparse_vector:
                indices = sorted(embedded.sparse_vector.keys())
                values = [float(embedded.sparse_vector[i]) for i in indices]
                sparse_vector = qmodels.SparseVector(indices=indices, values=values)
                vectors = {
                    "dense": list(embedded.vector),
                    "sparse": sparse_vector,
                }
            else:
                vectors = list(embedded.vector)
            point_id = uuid.uuid5(uuid.NAMESPACE_URL, f"docwise:chunk:{embedded.chunk.chunk_id}")
            point = qmodels.PointStruct(
                id=str(point_id),
                vector=vectors,
                payload=payload,
            )
            tenant_points[tenant_id].append(point)

        # Upsert в коллекцию каждого тенанта
        for tenant_id, points in tenant_points.items():
            if points:
                collection_name = self._ensure_collection(tenant_id)
                self._client.upsert(collection_name=collection_name, points=points)

    def _normalize_metadata(self, metadata: Mapping[str, Any] | None) -> dict[str, Any]:
        """Возвращает копию метаданных, гарантируя словарь для безопасной сериализации."""
        if isinstance(metadata, Mapping):
            return dict(metadata)
        return {}

    def _as_clean_str(self, value: Any) -> str | None:
        """Приводит значение к очищенной строке или None."""
        if not isinstance(value, str):
            return None
        normalized = value.strip()
        return normalized or None

    def _build_filter(self, plan: MutableMapping[str, Any]) -> qmodels.Filter | None:
        """Строит фильтр для запросов (без tenant_id т.к. изоляция через коллекции)."""
        must: list[Mapping[str, Any]] = []
        
        # Если в плане передан список document_ids, добавляем фильтр match any
        document_ids = plan.get("document_ids") if isinstance(plan, MutableMapping) else None
        if isinstance(document_ids, list) and document_ids:
            must.append({"key": "document_id", "match": {"any": document_ids}})

        filters: Mapping[str, Any] | None = plan.get("filters") if isinstance(plan, MutableMapping) else None
        if filters:
            for key, value in filters.items():
                must.append({"key": key, "match": {"value": value}})
        
        return qmodels.Filter(must=must) if must else None

    def delete(
        self,
        tenant_id: str,
        document_id: str | list[str] | None = None,
    ) -> None:
        """Удаляет документы из коллекции тенанта.
        
        Если document_id не указан, удаляет всю коллекцию тенанта.
        """
        collection_name = self._get_collection_name(tenant_id)
        
        # Проверяем существование коллекции
        if collection_name not in self._existing_collections:
            collections = self._client.get_collections().collections
            if not any(item.name == collection_name for item in collections):
                return  # Коллекция не существует, нечего удалять
        
        if document_id is None:
            # Удаляем всю коллекцию тенанта
            logger.info(f"Удаление коллекции тенанта: {collection_name}")
            self._client.delete_collection(collection_name=collection_name)
            self._existing_collections.discard(collection_name)
            return
        
        # Удаляем конкретные документы
        must: list[qmodels.Condition] = []
        if isinstance(document_id, list):
            must.append(
                qmodels.FieldCondition(
                    key="document_id",
                    match=qmodels.MatchAny(any=document_id),
                )
            )
        else:
            must.append(
                qmodels.FieldCondition(
                    key="document_id",
                    match=qmodels.MatchValue(value=document_id),
                )
            )

        self._client.delete(
            collection_name=collection_name,
            points_selector=qmodels.FilterSelector(
                filter=qmodels.Filter(must=must)
            ),
        )

    def hybrid_search(
        self,
        query: str,
        tenant_id: str,
        limit: int,
        plan: MutableMapping[str, Any],
    ) -> Sequence[RetrievalResult]:
        """Выполняет гибридный поиск через Query API с prefetch и RRF.
        
        Поиск выполняется в коллекции конкретного тенанта.
        """
        collection_name = self._get_collection_name(tenant_id)
        
        # Проверяем существование коллекции
        if collection_name not in self._existing_collections:
            collections = self._client.get_collections().collections
            if not any(item.name == collection_name for item in collections):
                return []  # Коллекция не существует, возвращаем пустой результат
            self._existing_collections.add(collection_name)
        
        filter_ = self._build_filter(plan)
        dense_prefetch = self._build_dense_prefetch(plan, filter_, limit)
        sparse_prefetch = self._build_sparse_prefetch(plan, filter_, limit)

        prefetches = [entry for entry in (dense_prefetch, sparse_prefetch) if entry is not None]
        if not prefetches:
            return []

        fusion_cfg = plan.get("fusion") if isinstance(plan, MutableMapping) else None
        query_body = self._build_query_body(fusion_cfg, plan, query)

        response = self._client.query_points(
            collection_name=collection_name,
            prefetch=list(prefetches),
            query=query_body,
            limit=limit,
            with_payload=True,
        )
        return self._extract_query_results(response, tenant_id, limit)

    def _build_dense_prefetch(
        self,
        plan: MutableMapping[str, Any],
        query_filter: qmodels.Filter | None,
        limit: int,
    ) -> qmodels.Prefetch | None:
        """Готовит prefetch по dense-вектору."""
        dense_plan = plan.get("dense") if isinstance(plan, MutableMapping) else None
        if not isinstance(dense_plan, MutableMapping):
            return None
        vector = dense_plan.get("vector")
        if vector is None:
            return None
        
        # Применяем вес к вектору (для DotProduct метрики это влияет на score, для Cosine - нет)
        weight = float(dense_plan.get("weight", 1.0))
        if weight != 1.0 and isinstance(vector, list):
            # Создаем копию вектора с примененным весом
            vector = [v * weight for v in vector]
            
        k = int(dense_plan.get("k", limit))
        return qmodels.Prefetch(
            query=vector,
            using="dense",
            limit=max(k, limit),
            filter=query_filter,
            score_threshold=dense_plan.get("score_threshold"),
        )

    def _build_sparse_prefetch(
        self,
        plan: MutableMapping[str, Any],
        query_filter: qmodels.Filter | None,
        limit: int,
    ) -> qmodels.Prefetch | None:
        """Готовит prefetch по sparse-вектору."""
        if not self._use_sparse:
            return None
        sparse_plan = plan.get("sparse") if isinstance(plan, MutableMapping) else None
        if not isinstance(sparse_plan, MutableMapping):
            return None
        vector_map = sparse_plan.get("vector")
        if not isinstance(vector_map, Mapping):
            return None
        indices = sorted(vector_map.keys())
        if not indices:
            return None
        
        # Применяем вес к sparse вектору (это работает для DotProduct, который обычно используется для sparse)
        weight = float(sparse_plan.get("weight", 1.0))
        values = [float(vector_map[i]) * weight for i in indices]
        
        sparse_vector = qmodels.SparseVector(indices=indices, values=values)
        k = int(sparse_plan.get("k", limit))
        return qmodels.Prefetch(
            query=sparse_vector,
            using="sparse",
            limit=max(k, limit),
            filter=query_filter,
        )

    def _build_query_body(
        self,
        fusion_cfg: Mapping[str, Any] | None,
        plan: MutableMapping[str, Any],
        query_text: str,
    ) -> qmodels.RrfQuery | qmodels.FormulaQuery:
        """Строит тело запроса (RRF или Formula)."""
        fusion = fusion_cfg or self._fusion_cfg_default
        fusion_type = str(fusion.get("type", "rrf")).lower()
        rrf_k = int(fusion.get("k", 60))
        if fusion_type != "rrf":
            fusion_type = "rrf"

        query_formula_cfg = plan.get("formula") if isinstance(plan, MutableMapping) else None
        if query_formula_cfg:
            return qmodels.FormulaQuery(formula=self._build_formula(query_formula_cfg, query_text))
        
        return qmodels.RrfQuery(rrf=qmodels.Rrf(k=rrf_k))

    def _build_formula(self, formula_cfg: Mapping[str, Any], query_text: str) -> dict[str, Any]:
        """Формирует Expression для FormulaQuery, совместимое с актуальным API.
        
        Для бустов с match: text создаются отдельные термы для каждого
        значимого токена запроса (OR-подобная логика через сумму).
        """
        sum_terms: list[Any] = ["$score"]
        boosts = formula_cfg.get("boosts") if isinstance(formula_cfg, Mapping) else None
        if isinstance(boosts, list):
            for boost in boosts:
                terms = self._build_formula_terms(boost, query_text)
                sum_terms.extend(terms)
        formula = {"sum": sum_terms}
        logger.debug(f"FormulaQuery построена: terms_count={len(sum_terms)}")
        return formula

    def _build_formula_terms(
        self,
        boost_cfg: Mapping[str, Any] | Any,
        query_text: str,
    ) -> list[Mapping[str, Any]]:
        """Создаёт выражения множителей для FormulaQuery.
        
        Для match: text извлекает ключевые слова через normalizer (или fallback)
        и возвращает список термов (по одному на токен).
        Для других типов возвращает список из одного терма.
        """
        if not isinstance(boost_cfg, Mapping):
            return []
        weight = float(boost_cfg.get("weight", 0.0))
        if weight == 0.0:
            return []
        key = boost_cfg.get("key")
        if not isinstance(key, str):
            return []
        
        match_mode = boost_cfg.get("match")
        if isinstance(match_mode, str) and match_mode.strip().lower() == "text" and query_text:
            # Извлекаем ключевые слова через normalizer или fallback
            if self._normalizer:
                tokens = self._normalizer.extract_keywords(query_text)
            else:
                tokens = self._fallback_extract_tokens(query_text)
            
            if not tokens:
                return []
            
            # Создаём отдельный буст для каждого значимого токена (OR-подобная логика)
            return [
                {"mult": [weight, {"key": key, "match": qmodels.MatchText(text=token)}]}
                for token in tokens
            ]
        
        # Для остальных типов match — один терм
        term = self._build_formula_term(boost_cfg, query_text)
        return [term] if term else []

    def _fallback_extract_tokens(self, query: str) -> list[str]:
        """Fallback-метод извлечения токенов без spaCy.
        
        Извлекает все слова длиной >= 2 символов.
        Используется когда normalizer не установлен.
        """
        import re
        return re.findall(r'\b\w{2,}\b', query)

    def _build_formula_term(
        self,
        boost_cfg: Mapping[str, Any] | Any,
        query_text: str,
    ) -> Mapping[str, Any] | None:
        """Создаёт выражение множителя для FormulaQuery.
        
        Обрабатывает match: any и match_text.
        match: text обрабатывается в _build_formula_terms.
        """
        if not isinstance(boost_cfg, Mapping):
            return None
        weight = float(boost_cfg.get("weight", 0.0))
        if weight == 0.0:
            return None
        key = boost_cfg.get("key")
        if not isinstance(key, str):
            return None
        matcher: Mapping[str, Any] | None = None
        match_mode = boost_cfg.get("match")
        if isinstance(match_mode, str):
            mode = match_mode.strip().lower()
            if mode == "any":
                values = boost_cfg.get("values") or boost_cfg.get("match_any")
                if isinstance(values, list) and values:
                    matcher = {"match": qmodels.MatchAny(any=[str(value) for value in values])}
        if matcher is None:
            match_value = boost_cfg.get("match_any")
            if isinstance(match_value, list) and match_value:
                matcher = {"match": qmodels.MatchAny(any=[str(value) for value in match_value])}
        if matcher is None:
            match_text = boost_cfg.get("match_text")
            if isinstance(match_text, str) and match_text.strip():
                matcher = {"match": qmodels.MatchText(text=match_text.strip())}
        if matcher is None:
            return None
        return {
            "mult": [
                weight,
                {"key": key, **matcher},
            ]
        }

    def _extract_query_results(
        self,
        query_response,
        tenant_id: str,
        limit: int,
    ) -> list[RetrievalResult]:
        """Преобразует ответ Query API в RetrievalResult."""
        items: list[RetrievalResult] = []
        for point in getattr(query_response, "points", []) or []:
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
            items.append(RetrievalResult(chunk=chunk, score=float(point.score)))
            if len(items) >= limit:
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
