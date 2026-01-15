"""Общий runner для воркеров пайплайна (Trio + Redis Streams)."""

from __future__ import annotations

import argparse
import json
import os
import pickle
import shutil
import socket
import uuid
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Any, Mapping

import trio
import redis
from loguru import logger
from redis.exceptions import ResponseError

from config import get_config
from workers.convertor import ConvertorWorker
from workers.chunker import ChunkerWorker
from workers.embedder import EmbedderWorker
from workers.indexer import IndexerWorker
from api import deps
from api.services import jobs
from core.logging import setup_logging

# Хранилище артефактов между стадиями
_DATA_ROOT = Path(os.environ.get("RAG_DATA_DIR", "/app/data"))

# ENV-переменные
_REDIS_URL = os.environ.get("RAG_REDIS_URL", "redis://redis:6379/0")
_REDIS_BLOCK_MS = int(os.environ.get("REDIS_STREAM_BLOCK_MS", "1000"))
_PEL_SWEEP_INTERVAL = int(os.environ.get("PEL_SWEEP_INTERVAL", "30"))

def _ensure_job_dir(job_id: str) -> Path:
    """Создаёт директорию для хранения артефактов задачи."""
    path = _DATA_ROOT / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def _artifact_path(job_id: str, name: str) -> Path:
    """Возвращает путь к артефакту задачи по его имени."""
    return _ensure_job_dir(job_id) / name


def _save_pickle(path: Path, value: Any) -> None:
    """Сохраняет объект в pickle-файл."""
    with path.open("wb") as f:
        pickle.dump(value, f)


def _load_pickle(path: Path) -> Any:
    """Загружает объект из pickle-файла."""
    with path.open("rb") as f:
        return pickle.load(f)


def _cleanup_job_dir(job_id: str) -> None:
    """Удаляет директорию с артефактами задачи после завершения обработки."""
    path = _DATA_ROOT / job_id
    if not path.exists():
        return
    try:
        shutil.rmtree(path)
        logger.info("Артефакты удалены", job_id=job_id)
    except Exception as exc:
        logger.warning("Не удалось удалить артефакты", job_id=job_id, error=exc)


def _elapsed_info(started_at: float) -> tuple[float, dict[str, float]]:
    """Возвращает длительность этапа и связанные поля для логов."""
    elapsed = perf_counter() - started_at
    return elapsed, {"duration_s": round(elapsed, 3)}


@dataclass(frozen=True)
class ProcessOutcome:
    payload: Mapping[str, str] | None
    ack: bool = True
    job_status: str | None = None
    job_detail: str | None = None


class RedisWorker:
    """Базовый воркер для Redis Streams с Trio."""

    def __init__(self, name: str, source_stream: str, target_stream: str | None) -> None:
        """Инициализирует воркер с настройками Redis и параметрами обработки."""
        self.name = name
        self.source_stream = source_stream
        self.target_stream = target_stream
        self.redis = redis.from_url(_REDIS_URL, decode_responses=True)
        self.maxlen = 10_000
        self.max_attempts = 3
        self.retry_delay = 5.0
        self.dlq_stream = "dw:streams:rag:dlq"
        self.group = name
        self.consumer = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
        self.block_ms = _REDIS_BLOCK_MS
        self.sleep_on_error = 1.0
        self.logger = logger.bind(worker=name)
        settings = None
        try:
            settings = deps.get_settings()
        except Exception:
            settings = None
        self.publish_ttl = int(getattr(settings, "redis_job_ttl_seconds", 0) or 0)
        # Настройки локов и ре-клеймера из конфига
        cfg = get_config()
        runtime_cfg = cfg.get("runtime", {})
        self.lock_ttl_seconds = int(runtime_cfg.get("lock_ttl_seconds", 300))
        self.reclaimer_min_idle_ms = int(runtime_cfg.get("reclaimer_min_idle_ms", 330000))
        self.reclaimer_interval_seconds = int(runtime_cfg.get("reclaimer_interval_seconds", 30))

    def _ensure_group(self) -> None:
        """Создаёт consumer group в Redis, если она не существует."""
        try:
            self.redis.xgroup_create(self.source_stream, self.group, id="$", mkstream=True)
        except ResponseError as e:
            if "BUSYGROUP" in str(e) or "NOGROUP" in str(e):
                return
            raise

    async def _xreadgroup(self) -> list[Any]:
        """Выполняет блокирующее чтение из Redis Streams в отдельном потоке."""
        return await trio.to_thread.run_sync(
            lambda: self.redis.xreadgroup(
                self.group,
                self.consumer,
                {self.source_stream: ">"},
                block=self.block_ms,
                count=10,
            )
        )

    async def _xautoclaim(self) -> Any:
        """Забирает просроченные сообщения из PEL в отдельном потоке."""
        return await trio.to_thread.run_sync(
            lambda: self.redis.xautoclaim(
                self.source_stream, self.group, self.consumer, min_idle_time=self.reclaimer_min_idle_ms, count=100
            )
        )

    async def run(self) -> None:
        """Запускает воркер и необходимые задачи обработки сообщений."""
        self._ensure_group()
        self.logger.info(
            f"Запуск {self.name}",
            worker=self.name,
            stream=self.source_stream,
            group=self.group,
            consumer=self.consumer,
        )
        async with trio.open_nursery() as nursery:
            nursery.start_soon(self._reclaimer_loop)
            # запускаем consumer-задачи в зависимости от concurrency
            concurrency = self._get_concurrency()
            for _ in range(concurrency):
                nursery.start_soon(self._consumer_loop)

    def _get_concurrency(self) -> int:
        """Возвращает количество параллельных consumer-задач для стадии."""
        cfg = get_config().get("workers", {})
        stage_cfg = cfg.get(self.name.replace("worker-", ""), {})
        return int(stage_cfg.get("concurrency", 1))

    async def _reclaimer_loop(self) -> None:
        """Периодически забирает просроченные сообщения из PEL."""
        while True:
            await trio.sleep(self.reclaimer_interval_seconds)
            try:
                reclaimed = await self._xautoclaim()
                if reclaimed and reclaimed[1]:
                    entries = reclaimed[1]
                    self.logger.info("Возвращено сообщений", count=len(entries))
                    for message_id, fields in entries:
                        attempt = int(fields.get("attempt", "0"))
                        job_id = fields.get("job_id", "")
                        try:
                            await self._handle_message(message_id, fields)
                        except RuntimeError as exc:
                            if "stage_locked" in str(exc):
                                self.logger.info("Пропуск reclaimed-сообщения", message_id=message_id)
                            else:
                                await self._handle_failure(message_id, fields, job_id, attempt, exc)
                        except Exception as exc:  # noqa: BLE001
                            await self._handle_failure(message_id, fields, job_id, attempt, exc)
            except Exception as exc:
                self.logger.exception("Ошибка reclaim-процесса", error=exc)

    async def _consumer_loop(self) -> None:
        """Читает сообщения из Redis Stream и передаёт их обработчику."""
        while True:
            try:
                response = await self._xreadgroup()
            except Exception as exc:
                self.logger.exception("Ошибка чтения из потока", stream=self.source_stream, error=exc)
                await trio.sleep(self.sleep_on_error)
                continue

            if not response:
                # Очередь пуста — освобождаем неиспользуемый GPU-кэш
                from core.memory import clear_cuda_cache
                clear_cuda_cache()
                continue

            for _stream_name, messages in response:
                for message_id, fields in messages:
                    attempt = int(fields.get("attempt", "0"))
                    try:
                        await self._handle_message(message_id, fields)
                    except Exception as exc:
                        job_id = fields.get("job_id", "")
                        await self._handle_failure(message_id, fields, job_id, attempt, exc)

    async def process_message(self, message_id: str, fields: Mapping[str, str]) -> ProcessOutcome:
        """Переопределяется наследниками для обработки сообщения стадии."""
        raise NotImplementedError

    def _publish_key(self, fields: Mapping[str, str]) -> str | None:
        """Формирует ключ идемпотентности публикации для следующего стрима."""
        if not self.target_stream:
            return None
        job_id = fields.get("job_id")
        tenant_id = fields.get("tenant_id")
        document_id = fields.get("document_id")
        if not job_id or not document_id or tenant_id is None:
            return None
        return f"pub:{self.name}:{self.target_stream}:{tenant_id}:{document_id}:{job_id}"

    def _is_already_published(self, key: str | None) -> bool:
        """Проверяет, публиковалось ли сообщение с данным ключом ранее."""
        if not key:
            return False
        try:
            return bool(self.redis.get(key))
        except Exception:
            return False

    def _save_publish_key(self, key: str | None, message_id: str) -> None:
        """Сохраняет ключ публикации, чтобы предотвратить дублирование."""
        if not key:
            return
        try:
            if self.publish_ttl > 0:
                self.redis.set(key, message_id, ex=self.publish_ttl)
            else:
                self.redis.set(key, message_id)
        except Exception as exc:
            self.logger.warning("Не удалось сохранить ключ публикации", key=key, error=exc)

    def _is_cancelled(self, fields: Mapping[str, str]) -> bool:
        """Проверяет, отменён ли документ."""
        tenant_id = fields.get("tenant_id")
        document_id = fields.get("document_id")
        if not tenant_id or not document_id:
            return False
        cancel_key = f"dw:t:{tenant_id}:rag:cancel:{document_id}"
        try:
            return bool(self.redis.get(cancel_key))
        except Exception:
            return False

    async def _handle_message(self, message_id: str, fields: Mapping[str, str]) -> None:
        """Вызывает stage-обработчик, публикует результат и обновляет статус задачи."""
        if self._is_cancelled(fields):
            job_id = fields.get("job_id", "")
            if job_id:
                _cleanup_job_dir(job_id)
            try:
                self.redis.xack(self.source_stream, self.group, message_id)
            except Exception:
                pass
            return
        job_id = fields.get("job_id", "")
        outcome = await self.process_message(message_id, fields)
        publish_key = self._publish_key(fields)
        published = False
        if outcome.payload:
            if self._is_already_published(publish_key):
                published = True
            else:
                payload = dict(outcome.payload)
                payload.setdefault("attempt", "0")
                pub_id = self.redis.xadd(
                    self.target_stream,
                    payload,
                    maxlen=self.maxlen,
                    approximate=True,
                ) if self.target_stream else None
                self._save_publish_key(publish_key, pub_id or "")
                published = True
        if outcome.job_status and job_id and (published or not outcome.payload):
            jobs.update_job(job_id, outcome.job_status, detail=outcome.job_detail)
        if outcome.ack:
            self.redis.xack(self.source_stream, self.group, message_id)

    async def _handle_failure(
        self,
        message_id: str,
        fields: Mapping[str, str],
        job_id: str,
        attempt: int,
        exc: Exception,
    ) -> None:
        """Обрабатывает ошибку стадии: DLQ, повторный запуск и обновление статуса."""
        if self._is_cancelled(fields):
            if job_id:
                _cleanup_job_dir(job_id)
            try:
                self.redis.xack(self.source_stream, self.group, message_id)
            except Exception:
                pass
            return
        detail = f"Ошибка воркера {self.name} (попытка {attempt + 1}): {exc}"
        self.logger.exception("Ошибка обработки сообщения", detail=detail)

        # Не повторяем попытки при таймауте, так как это занимает слишком много времени
        is_timeout = type(exc).__name__ == "ProcessingTimeoutError"
        should_retry = (attempt + 1 < self.max_attempts) and not is_timeout

        if not should_retry:
            jobs.update_job(job_id, "error", detail=detail)
            if self.dlq_stream:
                payload = dict(fields)
                payload["attempt"] = str(attempt + 1)
                payload["error"] = str(exc)
                payload["worker"] = self.name
                self.redis.xadd(self.dlq_stream, payload, maxlen=self.maxlen, approximate=True)
            try:
                self.redis.xack(self.source_stream, self.group, message_id)
            except Exception:
                pass
            return

        jobs.update_job(job_id, "retrying", detail=detail)
        await trio.sleep(self.retry_delay)
        retry_payload = dict(fields)
        retry_payload["attempt"] = str(attempt + 1)
        self.redis.xadd(self.source_stream, retry_payload, maxlen=self.maxlen, approximate=True)
        try:
            self.redis.xack(self.source_stream, self.group, message_id)
        except Exception:
            pass


class ConvertorWorkerWrapper(RedisWorker):
    def __init__(self) -> None:
        """Создаёт воркер конвертации и подготавливает зависимости."""
        super().__init__(
            "worker-convert",
            "dw:streams:rag:ingest",
            "dw:streams:rag:converted",
        )
        config_path = os.environ.get("RAG_CONFIG_PATH")
        self.worker = ConvertorWorker(config_path)

    async def process_message(self, message_id: str, fields: Mapping[str, str]) -> ProcessOutcome:
        """Обрабатывает сообщение стадии конвертации и публикует результат."""
        job_id = fields["job_id"]
        tenant_id = fields["tenant_id"]
        document_id = fields["document_id"]
        uri = fields.get("uri", "")
        started_at = perf_counter()
        # Ключ лока согласно multi-tenant плану: dw:t:<tenant_id>:rag:lock:<stage>:<document_id>
        lock_key = f"dw:t:{tenant_id}:rag:lock:{self.name}:{document_id}"
        lock_val = message_id
        acquired = self.redis.set(lock_key, lock_val, nx=True, ex=self.lock_ttl_seconds)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            norm_path = _artifact_path(job_id, "normalized.pkl")
            if norm_path.exists():
                try:
                    # Проверяем готовый артефакт, чтобы не гонять Docling повторно
                    _ = _load_pickle(norm_path)
                    elapsed_s, elapsed_fields = _elapsed_info(started_at)
                    self.logger.info(
                        "Обнаружен готовый артефакт, пропускаем повторную конвертацию",
                        tenant_id=tenant_id,
                        document_id=document_id,
                        job_id=job_id,
                        uri=uri,
                        **elapsed_fields,
                    )
                    payload = {
                        "job_id": job_id,
                        "document_id": document_id,
                        "tenant_id": tenant_id,
                        "uri": uri,
                        "content_hash": fields.get("content_hash", ""),
                        "metadata": fields.get("metadata", "{}"),
                        "normalized_path": str(norm_path),
                        "attempt": "0",
                    }
                    return ProcessOutcome(payload, ack=True, job_status="converted")
                except Exception:
                    # Артефакт испорчен или неполный — продолжаем обычную конвертацию
                    self.logger.warning(
                        "Готовый артефакт недоступен, выполняем конвертацию заново",
                        tenant_id=tenant_id,
                        document_id=document_id,
                        job_id=job_id,
                        uri=uri,
                    )
            metadata_str = fields.get("metadata", "{}")
            metadata = json.loads(metadata_str) if metadata_str else {}
            original_filename = metadata.get("original_filename", "")
            original_basename = metadata.get("original_basename", "")
            stored_name = Path(uri).name if uri else ""
            self.logger.info(
                "Начало конвертации",
                tenant_id=tenant_id,
                document_id=document_id,
                job_id=job_id,
                original_filename=original_filename,
                original_basename=original_basename,
                stored_name=stored_name,
                uri=uri,
            )
            from core.types import DocumentSource
            source = DocumentSource(
                document_id=document_id,
                tenant_id=tenant_id,
                uri=uri,
                content_hash=fields.get("content_hash", ""),
                metadata=metadata,
            )
            normalized = await trio.to_thread.run_sync(
                self.worker.process,
                source,
                lambda: self._is_cancelled(fields),
            )
            _save_pickle(norm_path, normalized)
            payload = {
                "job_id": job_id,
                "document_id": source.document_id,
                "tenant_id": source.tenant_id,
                "uri": source.uri,
                "content_hash": source.content_hash,
                "metadata": metadata_str,
                "normalized_path": str(norm_path),
                "attempt": "0",
            }
            elapsed_s, elapsed_fields = _elapsed_info(started_at)
            self.logger.info(
                f"Конвертация завершена за {elapsed_s:.3f} c",
                tenant_id=tenant_id,
                document_id=document_id,
                job_id=job_id,
                original_filename=original_filename,
                original_basename=original_basename,
                stored_name=stored_name,
                uri=uri,
                **elapsed_fields,
            )
            return ProcessOutcome(payload, ack=True, job_status="converted")
        finally:
            try:
                if self.redis.get(lock_key) == lock_val:
                    self.redis.delete(lock_key)
            except Exception:
                pass
            # Освобождаем GPU-память после конвертации документа
            from core.memory import clear_cuda_cache
            clear_cuda_cache()


class ChunkerWorkerWrapper(RedisWorker):
    def __init__(self) -> None:
        """Создаёт воркер чанкинга и настраивает зависимости Docling."""
        super().__init__(
            "worker-chunk",
            "dw:streams:rag:converted",
            "dw:streams:rag:chunked",
        )
        config_path = os.environ.get("RAG_CONFIG_PATH")
        self.worker = ChunkerWorker(config_path)

    async def process_message(self, message_id: str, fields: Mapping[str, str]) -> ProcessOutcome:
        """Обрабатывает сообщение стадии чанкинга и передаёт пути на следующую стадию."""
        job_id = fields["job_id"]
        tenant_id = fields["tenant_id"]
        document_id = fields["document_id"]
        uri = fields.get("uri", "")
        started_at = perf_counter()
        # Ключ лока согласно multi-tenant плану: dw:t:<tenant_id>:rag:lock:<stage>:<document_id>
        lock_key = f"dw:t:{tenant_id}:rag:lock:{self.name}:{document_id}"
        lock_val = message_id
        acquired = self.redis.set(lock_key, lock_val, nx=True, ex=self.lock_ttl_seconds)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            self.logger.info("Начало чанкинга", tenant_id=tenant_id, document_id=document_id, job_id=job_id, uri=uri)
            norm_path = Path(fields["normalized_path"])
            normalized = _load_pickle(norm_path)
            chunks_seq = await trio.to_thread.run_sync(self.worker.process, normalized)
            chunks = list(chunks_seq)
            chunks_path = _artifact_path(job_id, "chunks.pkl")
            _save_pickle(chunks_path, chunks)
            payload = {
                "job_id": job_id,
                "document_id": fields["document_id"],
                "tenant_id": fields["tenant_id"],
                "uri": fields.get("uri", ""),
                "content_hash": fields.get("content_hash", ""),
                "metadata": fields.get("metadata", "{}"),
                "chunks_path": str(chunks_path),
                "chunk_count": str(len(chunks)),
                "attempt": "0",
            }
            elapsed_s, elapsed_fields = _elapsed_info(started_at)
            self.logger.info(
                f"Чанкинг завершён за {elapsed_s:.3f} c",
                tenant_id=tenant_id,
                document_id=document_id,
                job_id=job_id,
                uri=uri,
                chunks=len(chunks),
                **elapsed_fields,
            )
            return ProcessOutcome(
                payload,
                ack=True,
                job_status="chunked",
                job_detail=f"chunks={len(chunks)}",
            )
        finally:
            try:
                if self.redis.get(lock_key) == lock_val:
                    self.redis.delete(lock_key)
            except Exception:
                pass


class EmbedderWorkerWrapper(RedisWorker):
    def __init__(self) -> None:
        """Создаёт воркер эмбеддинга и настраивает батчевые параметры."""
        super().__init__(
            "worker-embed",
            "dw:streams:rag:chunked",
            "dw:streams:rag:embedded",
        )
        config_path = os.environ.get("RAG_CONFIG_PATH")
        self.worker = EmbedderWorker(config_path)
        self.batch_queue: list[Mapping[str, str]] = []
        self.batch_max_latency_ms = self._get_batch_max_latency_ms()
        self.batch_size = self._get_batch_size()

    def _get_batch_max_latency_ms(self) -> int:
        """Возвращает максимально допустимую задержку перед сбросом батча."""
        cfg = get_config().get("workers", {})
        stage_cfg = cfg.get("embed", {})
        return int(stage_cfg.get("batch_max_latency_ms", 100))

    def _get_batch_size(self) -> int:
        """Возвращает лимит на количество сообщений в одном батче."""
        cfg = get_config().get("workers", {})
        stage_cfg = cfg.get("embed", {})
        return int(stage_cfg.get("batch_size", 16))

    async def run(self) -> None:
        """Запускает воркер эмбеддинга вместе с задачей регулярного сброса батчей."""
        self._ensure_group()
        self.logger.info(
            f"Запуск воркера {self.name}",
            worker=self.name,
            stream=self.source_stream,
            group=self.group,
            consumer=self.consumer,
        )
        async with trio.open_nursery() as nursery:
            nursery.start_soon(self._reclaimer_loop)
            concurrency = self._get_concurrency()
            for _ in range(concurrency):
                nursery.start_soon(self._consumer_loop)
            nursery.start_soon(self._batch_flush_loop)

    async def _batch_flush_loop(self) -> None:
        """Периодически сбрасывает накопленный батч."""
        while True:
            await trio.sleep(self.batch_max_latency_ms / 1000.0)
            if self.batch_queue:
                await self._flush_batch()

    async def _flush_batch(self) -> None:
        """Сбрасывает накопленный батч и отправляет его на обработку."""
        if not self.batch_queue:
            return
        batch = self.batch_queue[:]
        self.batch_queue.clear()
        try:
            await self._process_batch(batch)
        except Exception as exc:
            self.logger.exception("Ошибка обработки батча", error=exc)
            # возвращаем сообщения в очередь на retry
            for message in batch:
                self.redis.xadd(
                    self.source_stream,
                    dict(message, attempt=str(int(message.get("attempt", "0")) + 1)),
                    maxlen=self.maxlen,
                    approximate=True,
                )
                self.redis.xack(self.source_stream, self.group, message["message_id"])

    async def _process_batch(self, batch: list[Mapping[str, str]]) -> None:
        """Создаёт эмбеддинги для батча сообщений и публикует результаты."""
        batch_started_at = perf_counter()
        process_entries: list[tuple[Mapping[str, str], str | None]] = []
        skipped = 0
        for message in batch:
            publish_key = self._publish_key(message)
            if self._is_already_published(publish_key):
                self.redis.xack(self.source_stream, self.group, message["message_id"])
                skipped += 1
                continue
            process_entries.append((message, publish_key))

        if not process_entries:
            if skipped:
                self.logger.info(
                    "Пропущены сообщения для эмбеддинга",
                    skipped=skipped,
                )
            return

        messages = [entry[0] for entry in process_entries]
        # Логируем начало эмбеддинга для каждого документа в батче
        for msg in messages:
            self.logger.info(
                "Начало эмбеддинга",
                tenant_id=msg.get("tenant_id", ""),
                document_id=msg.get("document_id", ""),
                job_id=msg.get("job_id", ""),
                uri=msg.get("uri", ""),
            )
        chunks_paths = [Path(msg["chunks_path"]) for msg in messages]
        # Чтение с диска и эмбеддинг выполняем вне event loop
        chunks_lists = [await trio.to_thread.run_sync(_load_pickle, p) for p in chunks_paths]
        from itertools import chain
        all_chunks = list(chain.from_iterable(chunks_lists))
        embedded = await trio.to_thread.run_sync(self.worker.process, all_chunks)
        offset = 0
        total_vectors = 0
        for (message, publish_key), chunks in zip(process_entries, chunks_lists):
            n = len(chunks)
            embedded_subset = embedded[offset : offset + n]
            offset += n
            total_vectors += len(embedded_subset)
            embedded_path = _artifact_path(message["job_id"], "embedded.pkl")
            _save_pickle(embedded_path, embedded_subset)
            payload = {
                "job_id": message["job_id"],
                "document_id": message["document_id"],
                "tenant_id": message["tenant_id"],
                "uri": message.get("uri", ""),
                "content_hash": message.get("content_hash", ""),
                "metadata": message.get("metadata", "{}"),
                "embedded_path": str(embedded_path),
                "vector_count": str(len(embedded_subset)),
                "attempt": "0",
            }
            pub_id = self.redis.xadd(
                self.target_stream,
                payload,
                maxlen=self.maxlen,
                approximate=True,
            )
            self._save_publish_key(publish_key, pub_id)
            jobs.update_job(message["job_id"], "embedded", detail=f"vectors={len(embedded_subset)}")
            self.redis.xack(self.source_stream, self.group, message["message_id"])
            # Логируем завершение эмбеддинга для каждого документа
            self.logger.info(
                "Эмбеддинг завершён",
                tenant_id=message.get("tenant_id", ""),
                document_id=message.get("document_id", ""),
                job_id=message.get("job_id", ""),
                uri=message.get("uri", ""),
                vectors=len(embedded_subset),
            )
        elapsed_s, elapsed_fields = _elapsed_info(batch_started_at)
        self.logger.info(
            f"Эмбеддинг батча завершён за {elapsed_s:.3f} c",
            jobs=[msg["job_id"] for msg in messages],
            vectors=total_vectors,
            **elapsed_fields,
        )

    async def process_message(self, message_id: str, fields: Mapping[str, str]) -> ProcessOutcome:
        """Добавляет сообщение в батч и возвращает отложенное подтверждение."""
        fields = dict(fields, message_id=message_id)
        self.batch_queue.append(fields)
        if len(self.batch_queue) >= self.batch_size:
            await self._flush_batch()
        return ProcessOutcome(payload=None, ack=False)


class IndexerWorkerWrapper(RedisWorker):
    def __init__(self) -> None:
        """Создаёт воркер индексации и подключает адаптер векторной БД."""
        super().__init__(
            "worker-index",
            "dw:streams:rag:embedded",
            None,
        )
        config_path = os.environ.get("RAG_CONFIG_PATH")
        self.worker = IndexerWorker(config_path)

    async def process_message(self, message_id: str, fields: Mapping[str, str]) -> ProcessOutcome:
        job_id = fields["job_id"]
        tenant_id = fields["tenant_id"]
        document_id = fields["document_id"]
        uri = fields.get("uri", "")
        started_at = perf_counter()
        # Ключ лока согласно multi-tenant плану: dw:t:<tenant_id>:rag:lock:<stage>:<document_id>
        lock_key = f"dw:t:{tenant_id}:rag:lock:{self.name}:{document_id}"
        lock_val = message_id
        acquired = self.redis.set(lock_key, lock_val, nx=True, ex=self.lock_ttl_seconds)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            self.logger.info(
                "Начало индексации",
                tenant_id=tenant_id,
                document_id=document_id,
                job_id=job_id,
                uri=uri,
            )
            embedded_path = Path(fields["embedded_path"])
            embedded = await trio.to_thread.run_sync(_load_pickle, embedded_path)
            await trio.to_thread.run_sync(self.worker.process, embedded)
            elapsed_s, elapsed_fields = _elapsed_info(started_at)
            self.logger.info(
                f"Индексация завершена за {elapsed_s:.3f} c",
                tenant_id=tenant_id,
                document_id=document_id,
                job_id=job_id,
                uri=uri,
                vectors=len(embedded),
                **elapsed_fields,
            )
            _cleanup_job_dir(job_id)
            return ProcessOutcome(
                payload=None,
                ack=True,
                job_status="indexed",
                job_detail=f"indexed={len(embedded)}",
            )
        finally:
            try:
                if self.redis.get(lock_key) == lock_val:
                    self.redis.delete(lock_key)
            except Exception:
                pass


async def _run_stage(stage_name: str) -> None:
    """Запускает соответствующий воркер пайплайна по названию стадии."""
    mapping = {
        "convert": ConvertorWorkerWrapper,
        "chunk": ChunkerWorkerWrapper,
        "embed": EmbedderWorkerWrapper,
        "index": IndexerWorkerWrapper,
    }
    worker_cls = mapping.get(stage_name)
    if not worker_cls:
        raise ValueError(f"Неизвестная стадия: {stage_name}")
    worker = worker_cls()
    await worker.run()


def main() -> None:
    """Точка входа CLI для запуска выбранной стадии воркера."""
    parser = argparse.ArgumentParser(description="RAG worker runner")
    parser.add_argument("--stage", required=True, choices=["convert", "chunk", "embed", "index"])
    args = parser.parse_args()
    setup_logging()
    trio.run(_run_stage, args.stage)


if __name__ == "__main__":
    main()
