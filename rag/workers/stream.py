from __future__ import annotations

import json
import logging
import os
import pickle
import shutil
import time
from abc import ABC, abstractmethod
import socket
import uuid
from pathlib import Path
from typing import Any, Mapping

from loguru import logger

from api import deps
from redis.exceptions import ResponseError
from api.services import jobs
from workers.chunker import ChunkerWorker
from core.types import Chunk, DocumentSource, EmbeddedChunk, NormalizedDocument
from workers.convertor import ConvertorWorker
from workers.embedder import EmbedderWorker
from workers.indexer import IndexerWorker
from core.logging import setup_logging

setup_logging()


# Хранилище файловых артефактов между стадиями пайплайна
_DATA_ROOT = Path(os.environ.get("RAG_DATA_DIR", "/app/data"))


def _ensure_job_dir(job_id: str) -> Path:
    """Создаёт директорию для артефактов задачи."""
    path = _DATA_ROOT / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def _artifact_path(job_id: str, name: str) -> Path:
    """Возвращает путь к файлу артефакта задачи."""
    job_dir = _ensure_job_dir(job_id)
    return job_dir / name


def _save_pickle(path: Path, value: Any) -> None:
    """Сохраняет объект в pickle-файл."""
    with path.open("wb") as f:
        pickle.dump(value, f)


def _load_pickle(path: Path) -> Any:
    """Загружает объект из pickle-файла."""
    with path.open("rb") as f:
        return pickle.load(f)


def _cleanup_job_dir(job_id: str) -> None:
    """Удаляет директорию с артефактами задачи."""
    job_dir = _DATA_ROOT / job_id
    if not job_dir.exists():
        return
    try:
        shutil.rmtree(job_dir)
        logger.info("Артефакты пайплайна удалены: job=%s", job_id)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Не удалось удалить артефакты job=%s: %s", job_id, exc)


class RedisStreamWorker(ABC):
    """Базовый класс для воркеров обрабатывающих Redis Streams."""
    def __init__(self, name: str, source_stream: str, target_stream: str | None) -> None:
        self._name = name
        self._settings = deps.get_settings()
        stream_settings = deps.get_stream_settings()
        self._redis = deps.get_redis()
        self._source_stream = source_stream
        self._target_stream = target_stream
        self._maxlen = int(stream_settings["maxlen"])
        self._max_attempts = int(stream_settings.get("max_attempts", 3))
        self._retry_delay = float(stream_settings.get("retry_delay", 5.0))
        self._dlq_stream = stream_settings.get("dlq")
        self._group = name
        self._consumer = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
        self._block_ms = 1_000
        self._sleep_on_error = 1.0
        self._logger = logging.getLogger(f"rag.worker.{name}")

    def _ensure_group(self) -> None:
        """Создаёт consumer group если она отсутствует."""
        try:
            self._redis.xgroup_create(self._source_stream, self._group, id="$", mkstream=True)
        except ResponseError as e:
            if "BUSYGROUP" in str(e):
                return
            if "NOGROUP" in str(e):
                return
            raise

    def run(self) -> None:
        """Запускает основной цикл обработки сообщений."""
        self._ensure_group()
        self._logger.info(
            "Запуск воркера для потока %s (group=%s consumer=%s)", self._source_stream, self._group, self._consumer
        )
        while True:
            try:
                response = self._redis.xreadgroup(
                    self._group,
                    self._consumer,
                    {self._source_stream: ">"},
                    block=self._block_ms,
                    count=10,
                )
            except Exception as exc:  # noqa: BLE001
                self._logger.exception("Ошибка чтения из потока %s: %s", self._source_stream, exc)
                time.sleep(self._sleep_on_error)
                continue

            if not response:
                continue

            for _stream_name, messages in response:
                for message_id, fields in messages:
                    job_id = fields.get("job_id", "")
                    attempt = int(fields.get("attempt", "0"))
                    try:
                        payload = self.process_message(message_id, fields)
                        if self._target_stream and payload:
                            payload = dict(payload)
                            payload["attempt"] = "0"
                            self._redis.xadd(
                                self._target_stream,
                                payload,
                                maxlen=self._maxlen,
                                approximate=True,
                            )
                        self._redis.xack(self._source_stream, self._group, message_id)
                    except Exception as exc:  # noqa: BLE001
                        self._handle_failure(message_id, fields, job_id, attempt, exc)

    @abstractmethod
    def process_message(self, message_id: str, fields: Mapping[str, str]) -> Mapping[str, str] | None:
        raise NotImplementedError

    def _handle_failure(
        self,
        message_id: str,
        fields: Mapping[str, str],
        job_id: str,
        attempt: int,
        exc: Exception,
    ) -> None:
        detail = f"Ошибка воркера {self._name} (попытка {attempt + 1}): {exc}"
        self._logger.exception("%s", detail)

        if attempt + 1 >= self._max_attempts:
            jobs.update_job(job_id, "error", detail=detail)
            if self._dlq_stream:
                payload = dict(fields)
                payload["attempt"] = str(attempt + 1)
                payload["error"] = str(exc)
                payload["worker"] = self._name
                self._redis.xadd(
                    self._dlq_stream,
                    payload,
                    maxlen=self._maxlen,
                    approximate=True,
                )
            try:
                self._redis.xack(self._source_stream, self._group, message_id)
            except Exception:  # noqa: BLE001
                pass
            return

        jobs.update_job(job_id, "retrying", detail=detail)
        time.sleep(self._retry_delay)
        retry_payload = dict(fields)
        retry_payload["attempt"] = str(attempt + 1)
        self._redis.xadd(
            self._source_stream,
            retry_payload,
            maxlen=self._maxlen,
            approximate=True,
        )
        try:
            self._redis.xack(self._source_stream, self._group, message_id)
        except Exception:  # noqa: BLE001
            pass


class ConvertorStreamWorker(RedisStreamWorker):
    """Воркер для конвертации документов."""
    def __init__(self) -> None:
        streams = deps.get_stream_settings()
        super().__init__("convertor", streams["ingest"], streams["converted"])
        config_path = self._settings.config_path
        self._worker = ConvertorWorker(config_path)

    def process_message(self, message_id: str, fields: Mapping[str, str]) -> Mapping[str, str]:
        """Обрабатывает сообщение о конвертации документа."""
        job_id = fields["job_id"]
        lock_key = f"lock:{self._name}:{fields['tenant_id']}:{fields['document_id']}"
        lock_val = message_id
        acquired = self._redis.set(lock_key, lock_val, nx=True, ex=120)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            metadata_str = fields.get("metadata", "{}")
            metadata = json.loads(metadata_str) if metadata_str else {}
            source = DocumentSource(
                document_id=fields["document_id"],
                tenant_id=fields["tenant_id"],
                uri=fields.get("uri", ""),
                content_hash=fields.get("content_hash", ""),
                metadata=metadata,
            )
            normalized: NormalizedDocument = self._worker.process(source)
            jobs.update_job(job_id, "converted")
            norm_path = _artifact_path(job_id, "normalized.pkl")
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
            tenant_id = fields.get("tenant_id", "")
            document_id = fields.get("document_id", "")
            uri = fields.get("uri", "")
            self._logger.info(
                "Конвертация завершена: tenant_id=%s document_id=%s job_id=%s uri=%s",
                tenant_id, document_id, job_id, uri
            )
            return payload
        finally:
            try:
                if self._redis.get(lock_key) == lock_val:
                    self._redis.delete(lock_key)
            except Exception:  # noqa: BLE001
                pass


class ChunkerStreamWorker(RedisStreamWorker):
    """Воркер для разбиения документа на чанки."""
    
    def __init__(self) -> None:
        streams = deps.get_stream_settings()
        super().__init__("chunker", streams["converted"], streams["chunked"])
        config_path = self._settings.config_path
        self._worker = ChunkerWorker(config_path)

    def _validate_chunks(self, chunks: list[Chunk], fields: Mapping[str, str]) -> None:
        """Валидирует результат чанкинга на наличие контента.
        
        Выбрасывает исключение если документ не содержит извлекаемого текста,
        что указывает на проблемы при конвертации (например, ошибка OCR).
        """
        if chunks:
            return
        
        tenant_id = fields.get("tenant_id", "")
        document_id = fields.get("document_id", "")
        uri = fields.get("uri", "")
        
        self._logger.error(
            "Документ не содержит текстового контента: tenant_id=%s document_id=%s uri=%s",
            tenant_id, document_id, uri
        )
        raise RuntimeError(
            f"Документ не содержит извлекаемого текста (возможно, ошибка OCR или повреждённый файл): "
            f"document_id={document_id}"
        )


    def process_message(self, message_id: str, fields: Mapping[str, str]) -> Mapping[str, str]:
        """Обрабатывает сообщение о чанкинге документа."""
        job_id = fields["job_id"]
        lock_key = f"lock:{self._name}:{fields['tenant_id']}:{fields['document_id']}"
        lock_val = message_id
        acquired = self._redis.set(lock_key, lock_val, nx=True, ex=120)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            norm_path = Path(fields["normalized_path"])  # путь к файлу артефакта
            normalized: NormalizedDocument = _load_pickle(norm_path)
            chunks = list(self._worker.process(normalized))
            
            # Валидация: документ должен содержать хотя бы один chunk с текстом
            self._validate_chunks(chunks, fields)
            
            jobs.update_job(job_id, "chunked", detail=f"chunks={len(chunks)}")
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
            tenant_id = fields.get("tenant_id", "")
            document_id = fields.get("document_id", "")
            uri = fields.get("uri", "")
            self._logger.info(
                "Чанкинг завершён: tenant_id=%s document_id=%s job_id=%s uri=%s chunks=%d",
                tenant_id, document_id, job_id, uri, len(chunks)
            )
            return payload
        finally:
            try:
                if self._redis.get(lock_key) == lock_val:
                    self._redis.delete(lock_key)
            except Exception:  # noqa: BLE001
                pass


class EmbedderStreamWorker(RedisStreamWorker):
    def __init__(self) -> None:
        streams = deps.get_stream_settings()
        super().__init__("embedder", streams["chunked"], streams["embedded"])
        config_path = self._settings.config_path
        self._worker = EmbedderWorker(config_path)

    def process_message(self, message_id: str, fields: Mapping[str, str]) -> Mapping[str, str]:
        job_id = fields["job_id"]
        lock_key = f"lock:{self._name}:{fields['tenant_id']}:{fields['document_id']}"
        lock_val = message_id
        acquired = self._redis.set(lock_key, lock_val, nx=True, ex=120)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            chunks_path = Path(fields["chunks_path"])  # путь к файлу артефакта
            chunks: list[Chunk] = _load_pickle(chunks_path)
            embedded = self._worker.process(chunks)
            jobs.update_job(job_id, "embedded", detail=f"vectors={len(embedded)}")
            embedded_path = _artifact_path(job_id, "embedded.pkl")
            _save_pickle(embedded_path, embedded)
            payload = {
                "job_id": job_id,
                "document_id": fields["document_id"],
                "tenant_id": fields["tenant_id"],
                "uri": fields.get("uri", ""),
                "content_hash": fields.get("content_hash", ""),
                "metadata": fields.get("metadata", "{}"),
                "embedded_path": str(embedded_path),
                "vector_count": str(len(embedded)),
                "attempt": "0",
            }
            tenant_id = fields.get("tenant_id", "")
            document_id = fields.get("document_id", "")
            uri = fields.get("uri", "")
            self._logger.info(
                "Эмбеддинг завершён: tenant_id=%s document_id=%s job_id=%s uri=%s vectors=%d",
                tenant_id, document_id, job_id, uri, len(embedded)
            )
            return payload
        finally:
            try:
                if self._redis.get(lock_key) == lock_val:
                    self._redis.delete(lock_key)
            except Exception:  # noqa: BLE001
                pass


class IndexerStreamWorker(RedisStreamWorker):
    def __init__(self) -> None:
        streams = deps.get_stream_settings()
        super().__init__("indexer", streams["embedded"], None)
        config_path = self._settings.config_path
        self._worker = IndexerWorker(config_path)

    def process_message(self, message_id: str, fields: Mapping[str, str]) -> None:
        job_id = fields["job_id"]
        lock_key = f"lock:{self._name}:{fields['tenant_id']}:{fields['document_id']}"
        lock_val = message_id
        acquired = self._redis.set(lock_key, lock_val, nx=True, ex=120)
        if not acquired:
            raise RuntimeError("stage_locked")
        try:
            embedded_path = Path(fields["embedded_path"])  # путь к файлу артефакта
            embedded: list[EmbeddedChunk] = _load_pickle(embedded_path)
            tenant_id = fields.get("tenant_id", "")
            document_id = fields.get("document_id", "")
            uri = fields.get("uri", "")
            self._worker.process(embedded)
            jobs.update_job(job_id, "indexed", detail=f"indexed={len(embedded)}")
            self._logger.info(
                "Индексация завершена: tenant_id=%s document_id=%s job_id=%s uri=%s vectors=%d",
                tenant_id, document_id, job_id, uri, len(embedded)
            )
            _cleanup_job_dir(job_id)
            return None
        finally:
            try:
                if self._redis.get(lock_key) == lock_val:
                    self._redis.delete(lock_key)
            except Exception:  # noqa: BLE001
                pass


__all__ = [
    "ConvertorStreamWorker",
    "ChunkerStreamWorker",
    "EmbedderStreamWorker",
    "IndexerStreamWorker",
]
