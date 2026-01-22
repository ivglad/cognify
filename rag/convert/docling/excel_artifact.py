"""Модуль для сохранения Excel-таблиц как Arrow-артефактов для code-executor."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from loguru import logger

# Используем polars для чтения Excel и сохранения в Arrow IPC
try:
    import polars as pl
    POLARS_AVAILABLE = True
except ImportError:
    POLARS_AVAILABLE = False
    pl = None  # type: ignore

# Для определения скрытых листов
try:
    from openpyxl import load_workbook
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    load_workbook = None  # type: ignore


# Директория для хранения артефактов
_ARTIFACTS_ROOT = Path(os.environ.get("RAG_DATA_DIR", "/app/data")) / "artifacts"

# Имя файла с метаданными артефактов
_METADATA_FILENAME = "metadata.json"


def _resolve_local_path(uri: str) -> Path | None:
    """Преобразует URI источника в локальный путь, если это возможно."""
    parsed = urlparse(uri)
    if parsed.scheme in ("", "file"):
        raw_path = parsed.path if parsed.scheme == "file" else uri
        path = Path(unquote(raw_path))
        return path if path.exists() else None
    return None


def _ensure_artifacts_dir(tenant_id: str, document_id: str) -> Path:
    """Создаёт директорию для артефактов документа."""
    path = _ARTIFACTS_ROOT / tenant_id / document_id / "tables"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _sanitize_sheet_name(name: str) -> str:
    """Очищает имя листа для использования в файловой системе."""
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in name)


def _get_unique_filename(base_name: str, existing_names: set[str]) -> str:
    """Генерирует уникальное имя файла, добавляя суффикс при дубликатах."""
    if base_name not in existing_names:
        return base_name
    
    counter = 2
    while f"{base_name}_{counter}" in existing_names:
        counter += 1
    return f"{base_name}_{counter}"


def _get_hidden_sheets(source_path: Path) -> set[str]:
    """Определяет скрытые листы Excel через openpyxl."""
    if not OPENPYXL_AVAILABLE:
        return set()
    
    try:
        workbook = load_workbook(source_path, read_only=True, data_only=True)
        hidden_sheets = set()
        
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            # sheet_state: 'visible', 'hidden', 'veryHidden'
            if sheet.sheet_state != 'visible':
                hidden_sheets.add(sheet_name)
        
        workbook.close()
        return hidden_sheets
        
    except Exception as e:
        logger.debug(f"Не удалось определить скрытые листы: {e}")
        return set()


def _save_metadata(artifacts_dir: Path, metadata: dict[str, Any]) -> None:
    """Сохраняет метаданные артефактов в JSON файл."""
    metadata_path = artifacts_dir / _METADATA_FILENAME
    try:
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"Не удалось сохранить метаданные: {e}")


def _load_metadata(artifacts_dir: Path) -> dict[str, Any]:
    """Загружает метаданные артефактов из JSON файла."""
    metadata_path = artifacts_dir / _METADATA_FILENAME
    if not metadata_path.exists():
        return {}
    
    try:
        with open(metadata_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.debug(f"Не удалось загрузить метаданные: {e}")
        return {}


def save_excel_as_arrow(
    source_uri: str,
    tenant_id: str,
    document_id: str,
) -> dict[str, Any]:
    """Сохраняет все листы Excel как Arrow IPC файлы.
    
    Скрытые листы также сохраняются, но помечаются в метаданных.
    При дубликатах имён листов добавляется числовой суффикс.
    
    Args:
        source_uri: URI исходного Excel-файла
        tenant_id: ID тенанта
        document_id: ID документа
        
    Returns:
        Словарь с информацией об артефактах
    """
    if not POLARS_AVAILABLE:
        logger.warning("Polars недоступен, Arrow-артефакты не будут созданы")
        return {}
    
    source_path = _resolve_local_path(source_uri)
    if source_path is None or source_path.suffix.lower() not in (".xlsx", ".xls"):
        return {}
    
    artifacts_dir = _ensure_artifacts_dir(tenant_id, document_id)
    
    # Определяем скрытые листы
    hidden_sheets = _get_hidden_sheets(source_path)
    
    result: dict[str, Any] = {
        "artifacts_dir": str(artifacts_dir),
        "sheets": [],
    }
    
    try:
        # Читаем все листы Excel
        excel_data = pl.read_excel(source_path, sheet_id=0)
        
        if isinstance(excel_data, dict):
            sheets_dict = excel_data
        else:
            sheets_dict = {"Sheet1": excel_data}
        
        # Для генерации уникальных имён файлов
        used_filenames: set[str] = set()
        
        for sheet_name, df in sheets_dict.items():
            if df.is_empty():
                logger.debug(f"Лист '{sheet_name}' пустой, пропускаем")
                continue
            
            # Генерируем уникальное имя файла
            base_name = _sanitize_sheet_name(sheet_name)
            unique_name = _get_unique_filename(base_name, used_filenames)
            used_filenames.add(unique_name)
            
            arrow_path = artifacts_dir / f"{unique_name}.arrow"
            
            # Сохраняем как Arrow IPC
            df.write_ipc(arrow_path)
            
            is_hidden = sheet_name in hidden_sheets
            
            sheet_info = {
                "name": sheet_name,
                "filename": unique_name,
                "path": str(arrow_path),
                "rows": df.height,
                "cols": df.width,
                "hidden": is_hidden,
            }
            result["sheets"].append(sheet_info)
            
            visibility = "скрыт" if is_hidden else "видим"
            logger.info(
                f"Сохранён Arrow-артефакт: sheet={sheet_name} ({visibility}) "
                f"rows={df.height} cols={df.width}"
            )
        
        # Сохраняем метаданные
        if result["sheets"]:
            _save_metadata(artifacts_dir, {
                "sheets": result["sheets"],
                "source_file": source_path.name,
            })
            
            visible_count = sum(1 for s in result["sheets"] if not s["hidden"])
            hidden_count = len(result["sheets"]) - visible_count
            
            logger.info(
                f"Excel сохранён как Arrow: tenant_id={tenant_id} "
                f"document_id={document_id} visible={visible_count} hidden={hidden_count}"
            )
        
        return result
        
    except Exception as e:
        logger.warning(f"Не удалось сохранить Excel как Arrow: {e}", exc_info=True)
        return {}


def get_artifact_path(tenant_id: str, document_id: str, sheet_name: str | None = None) -> Path | None:
    """Возвращает путь к Arrow-артефакту.
    
    Args:
        tenant_id: ID тенанта
        document_id: ID документа
        sheet_name: Имя листа (опционально, если None - вернёт директорию)
        
    Returns:
        Path к артефакту или None если не существует
    """
    artifacts_dir = _ARTIFACTS_ROOT / tenant_id / document_id / "tables"
    
    if not artifacts_dir.exists():
        return None
    
    if sheet_name is None:
        return artifacts_dir
    
    safe_name = _sanitize_sheet_name(sheet_name)
    arrow_path = artifacts_dir / f"{safe_name}.arrow"
    
    return arrow_path if arrow_path.exists() else None


def list_artifacts(
    tenant_id: str,
    document_id: str,
    include_hidden: bool = False,
) -> list[dict[str, Any]]:
    """Возвращает список Arrow-артефактов для документа.
    
    Args:
        tenant_id: ID тенанта
        document_id: ID документа
        include_hidden: Включать ли скрытые листы (по умолчанию False)
    
    Returns:
        Список словарей с информацией об артефактах
    """
    artifacts_dir = _ARTIFACTS_ROOT / tenant_id / document_id / "tables"
    
    if not artifacts_dir.exists():
        return []
    
    # Загружаем метаданные для получения информации о видимости
    metadata = _load_metadata(artifacts_dir)
    sheets_meta = {s["filename"]: s for s in metadata.get("sheets", [])}
    
    result = []
    for arrow_file in artifacts_dir.glob("*.arrow"):
        filename = arrow_file.stem
        sheet_meta = sheets_meta.get(filename, {})
        
        is_hidden = sheet_meta.get("hidden", False)
        
        # Пропускаем скрытые листы если не запрошено их включение
        if is_hidden and not include_hidden:
            continue
        
        result.append({
            "name": sheet_meta.get("name", filename),
            "filename": filename,
            "path": str(arrow_file),
            "size_bytes": arrow_file.stat().st_size,
            "hidden": is_hidden,
            "rows": sheet_meta.get("rows"),
            "cols": sheet_meta.get("cols"),
        })
    
    return result


def delete_artifacts(tenant_id: str, document_id: str) -> None:
    """Удаляет все артефакты документа (директорию с таблицами).
    
    Args:
        tenant_id: ID тенанта
        document_id: ID документа
    """
    import shutil
    
    # Путь к директории документа внутри артефактов: .../artifacts/{tenant_id}/{document_id}
    # Обратите внимание: артефакты лежат в подпапке 'tables', но мы можем удалить
    # всю папку документа, если в ней ничего кроме artifacts нет.
    # В текущей реализации _ensure_artifacts_dir создаёт .../{document_id}/tables
    
    doc_artifacts_dir = _ARTIFACTS_ROOT / tenant_id / document_id
    
    if doc_artifacts_dir.exists() and doc_artifacts_dir.is_dir():
        try:
            shutil.rmtree(doc_artifacts_dir)
            logger.info(f"Удалены артефакты документа: {doc_artifacts_dir}")
        except Exception as e:
            logger.warning(f"Не удалось удалить артефакты {doc_artifacts_dir}: {e}")


