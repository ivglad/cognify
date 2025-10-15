from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, unquote

from rag.workers.common import DocumentSource
from rag.workers.convertor import ConvertorWorker
from rag.workers.chunker import ChunkerWorker
from rag.workers.embedder import EmbedderWorker


def _compute_content_hash(uri: str) -> str:
    """Пытаемся посчитать sha256 для локального файла. Иначе возвращаем пустой хеш."""
    try:
        parsed = urlparse(uri)
        if parsed.scheme == "file":
            path = Path(unquote(parsed.path))
        elif parsed.scheme in ("http", "https"):
            return ""  # Не скачиваем здесь HTTP
        else:
            path = Path(uri)
        if not Path(path).exists():
            return ""
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def _print_title(title: str) -> None:
    print(f"\n=== {title} ===")


def _print_json_block(title: str, obj: Any, max_chars: int | None = 1200) -> None:
    _print_title(title)
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if max_chars and len(text) > max_chars:
        print(text[:max_chars] + "...\n<trimmed>")
    else:
        print(text)


def run(
    uri: str,
    tenant_id: str,
    document_id: str,
    preview: int,
    config_path: str | None,
) -> int:
    # 1) Convert
    convertor = ConvertorWorker(config_path=config_path)
    content_hash = _compute_content_hash(uri)
    source = DocumentSource(
        document_id=document_id,
        tenant_id=tenant_id,
        uri=uri,
        content_hash=content_hash,
        metadata={"title": Path(urlparse(uri).path).name},
    )
    normalized = convertor.process(source)

    # Вывод по convert
    conv_summary = {
        "document_id": normalized.document_id,
        "tenant_id": normalized.tenant_id,
        "assets_count": len(normalized.assets or []),
        "metadata_keys": list((normalized.metadata or {}).keys()),
    }
    _print_json_block("CONVERT: summary", conv_summary)

    # 2) Chunk
    chunker = ChunkerWorker(config_path=config_path)
    chunks = list(chunker.process(normalized))

    mod_counts = Counter(ch.modality for ch in chunks)
    chunk_summary = {
        "chunks_total": len(chunks),
        "modalities": mod_counts,
    }
    _print_json_block("CHUNK: summary", chunk_summary)

    def _chunk_preview(ch) -> dict[str, Any]:
        return {
            "chunk_id": ch.chunk_id,
            "modality": ch.modality,
            "text_len": len(ch.text or ""),
            "text_head": (ch.text or "")[:160],
            "metadata_keys": list((ch.metadata or {}).keys()),
        }

    _print_json_block(
        f"CHUNK: preview first {min(preview, len(chunks))}",
        [_chunk_preview(ch) for ch in chunks[:preview]],
    )

    # 3) Embed
    embedder = EmbedderWorker(config_path=config_path)
    embedded = embedder.process(chunks)

    # Вывод по embed
    if embedded:
        dim = len(embedded[0].vector)
    else:
        dim = 0
    sparse_non_empty = sum(1 for e in embedded if e.sparse_vector)
    emb_summary = {
        "embedded_total": len(embedded),
        "dense_dim": dim,
        "sparse_non_empty": sparse_non_empty,
    }
    _print_json_block("EMBED: summary", emb_summary)

    def _emb_preview(e) -> dict[str, Any]:
        return {
            "chunk_id": e.chunk.chunk_id,
            "vector_head": [float(x) for x in (e.vector[:8] if e.vector else [])],
            "sparse_size": (len(e.sparse_vector) if e.sparse_vector else 0),
        }

    _print_json_block(
        f"EMBED: preview first {min(preview, len(embedded))}",
        [_emb_preview(e) for e in embedded[:preview]],
    )

    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Инспектор пайплайна: convert → chunk → embed")
    parser.add_argument("--uri", required=True, help="URI документа (file:///app/..., http(s)://..., локальный путь)")
    parser.add_argument("--tenant", default="tenant-1", help="tenant_id")
    parser.add_argument("--doc", default="doc-local", help="document_id")
    parser.add_argument("--preview", type=int, default=5, help="Количество элементов предпросмотра")
    parser.add_argument(
        "--config",
        help="Путь к app.yaml. По умолчанию берётся из переменной окружения RAG_CONFIG_PATH",
    )
    args = parser.parse_args(argv)
    config_path = args.config or os.getenv("RAG_CONFIG_PATH")
    return run(args.uri, args.tenant, args.doc, args.preview, config_path)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
