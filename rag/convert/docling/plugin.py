from __future__ import annotations

from loguru import logger
from pathlib import Path
from typing import Any, Mapping

from urllib.parse import unquote, urlparse

from docling.document_converter import (
    DocumentConverter,
    HTMLFormatOption,
    WordFormatOption,
)
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import ConversionResult
from docling.datamodel.accelerator_options import AcceleratorOptions
from docling.datamodel.pipeline_options import (
    OcrOptions,
    PdfPipelineOptions,
    RapidOcrOptions,
)
from docling_core.types.doc import PictureItem, TableItem

from .excel_enhancer import enhance_excel_tables
from .excel_artifact import save_excel_as_arrow
from .progress_pipeline import (
    ProgressLogOptions,
    ProgressPdfFormatOption,
    ProgressThreadedPdfPipelineOptions,
)
from core.interfaces import Converter
from utils.page_size import extract_page_size
from utils.file_size import mb_to_bytes, BYTES_IN_MB
from core.types import DocumentSource, NormalizedDocument




_GRADE_ORDER: list[str] = [
    "VERY_POOR",
    "POOR",
    "FAIR",
    "GOOD",
    "VERY_GOOD",
    "EXCELLENT",
]


_BYTES_IN_GB = 1024**3


class DoclingConverterPlugin(Converter):
    """Конвертер документов на основе Docling с поддержкой OCR и извлечения ассетов."""
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        """Сохраняет переданные опции, рассчитывает лимиты и создаёт Docling-конвертер."""
        self._options = dict(options or {})
        self._max_pages = int(self._options.get("max_pages", 10_000))
        self._max_file_size = self._resolve_max_file_size()
        self._min_mean_grade = (str(self._options.get("min_mean_grade") or "").strip() or None)
        self._min_low_grade = (str(self._options.get("min_low_grade") or "").strip() or None)

        self._converter = self._build_converter()

    def _resolve_max_file_size(self) -> int:
        """Вычисляет максимальный размер файла в байтах из max_file_size_mb."""
        default_size = 30 * BYTES_IN_MB
        return mb_to_bytes(self._options.get("max_file_size_mb"), default=default_size)

    def _build_converter(self) -> DocumentConverter:
        """Создает Docling-конвертер и привязывает набор настроек форматов."""
        return DocumentConverter(format_options=self._build_format_options())

    def _build_format_options(self) -> dict[InputFormat, Any]:
        """Возвращает карту входных форматов к их опциям преобразования."""
        return {
            InputFormat.PDF: ProgressPdfFormatOption(
                pipeline_options=self._build_pdf_options()
            ),
            InputFormat.DOCX: WordFormatOption(),
            InputFormat.HTML: HTMLFormatOption(),
        }

    def _build_pdf_options(self) -> PdfPipelineOptions:
        """Конфигурирует PDF-пайплайн Docling: ускоритель, OCR, изображения и таблицы."""
        # Используем threaded-опции, т.к. PdfFormatOption в Docling работает со StandardPdfPipeline.
        # Это гарантирует корректное применение batch/queue параметров.
        pdf_options = ProgressThreadedPdfPipelineOptions()
        self._apply_accelerator_options(pdf_options.accelerator_options)
        images_scale = self._options.get("images_scale")
        if images_scale is not None:
            try:
                pdf_options.images_scale = float(images_scale)
            except (TypeError, ValueError):  # noqa: PERF203
                pass
        pdf_options.do_ocr = bool(self._options.get("do_ocr", True))
        ocr_config = self._options.get("ocr")
        if isinstance(ocr_config, Mapping) and "enabled" in ocr_config:
            pdf_options.do_ocr = bool(ocr_config.get("enabled"))
        pdf_options.ocr_options = self._build_ocr_options()
        # Таблицы могут быть дорогими по памяти/времени; оставляем дефолт Docling (True),
        # но даём возможность отключить из конфига.
        pdf_options.do_table_structure = bool(self._options.get("do_table_structure", True))
        pdf_options.generate_page_images = bool(self._options.get("generate_page_images", False))
        pdf_options.generate_picture_images = bool(self._options.get("generate_picture_images", False))
        if bool(self._options.get("generate_table_images", False)):
            pdf_options.generate_page_images = True
        
        # Настройки batch_size для контроля потребления VRAM
        if (ocr_batch := self._options.get("ocr_batch_size")) is not None:
            pdf_options.ocr_batch_size = int(ocr_batch)
        if (layout_batch := self._options.get("layout_batch_size")) is not None:
            pdf_options.layout_batch_size = int(layout_batch)
        if (table_batch := self._options.get("table_batch_size")) is not None:
            pdf_options.table_batch_size = int(table_batch)

        # Ограничиваем внутренние очереди threaded pipeline Docling.
        # Это один из ключевых параметров для удержания VRAM-пиков на больших PDF.
        if (queue_max_size := self._options.get("queue_max_size")) is not None:
            try:
                pdf_options.queue_max_size = int(queue_max_size)
            except (TypeError, ValueError):  # noqa: PERF203
                pass

        # Настройка частоты опроса батча (компромисс latency/throughput).
        if (polling := self._options.get("batch_polling_interval_seconds")) is not None:
            try:
                pdf_options.batch_polling_interval_seconds = float(polling)
            except (TypeError, ValueError):  # noqa: PERF203
                pass

        progress_log = self._options.get("progress_log")
        if isinstance(progress_log, Mapping):
            try:
                pdf_options.progress_log = ProgressLogOptions(**dict(progress_log))
            except Exception:  # noqa: BLE001
                logger.warning("Некорректная конфигурация progress_log", exc_info=True)

        # Диагностика: фиксируем реально применённые параметры.
        logger.info(
            "Docling PDF options: images_scale={images_scale}, page_images={page_images}, ocr_batch={ocr_batch}, layout_batch={layout_batch}, table_batch={table_batch}, queue_max_size={queue_max_size}",
            images_scale=pdf_options.images_scale,
            page_images=pdf_options.generate_page_images,
            ocr_batch=pdf_options.ocr_batch_size,
            layout_batch=pdf_options.layout_batch_size,
            table_batch=pdf_options.table_batch_size,
            queue_max_size=pdf_options.queue_max_size,
        )
            
        return pdf_options

    def _build_ocr_options(self) -> OcrOptions:
        """Проверяет конфигурацию OCR и подготавливает RapidOCR-опции."""
        ocr_config = self._options.get("ocr")
        if not isinstance(ocr_config, Mapping):
            raise ValueError("Не задана конфигурация OCR RapidOCR")
        engine = str(ocr_config.get("engine") or "rapidocr").lower()
        if engine != "rapidocr":
            raise ValueError(f"Поддерживается только RapidOCR, получено: {engine}")
        return self._build_rapidocr_options(ocr_config)

    def _apply_accelerator_options(self, accelerator: AcceleratorOptions) -> None:
        """Применяет настройки ускорителя: устройство, потоки и флаги CUDA."""
        config = self._options.get("accelerator")
        if not isinstance(config, Mapping):
            accelerator.device = "auto"
            return

        device = config.get("device")
        if device is not None:
            accelerator.device = str(device)

        num_threads = config.get("num_threads")
        if num_threads is not None:
            try:
                accelerator.num_threads = int(num_threads)
            except (TypeError, ValueError):
                pass

        flash = config.get("cuda_use_flash_attention2")
        if flash is not None:
            accelerator.cuda_use_flash_attention2 = bool(flash)

    def _build_rapidocr_options(self, config: Mapping[str, Any]) -> RapidOcrOptions:
        """Собирает RapidOCR-параметры, резолвит пути моделей и синхронизирует флаги."""
        backend = str(config.get("backend") or "onnxruntime").lower()

        det_path = self._resolve_model_path(config.get("det_model_path"))
        rec_path = self._resolve_model_path(config.get("rec_model_path"))
        keys_path = self._resolve_model_path(config.get("rec_keys_path"))

        options = RapidOcrOptions()
        options.backend = backend  # type: ignore[assignment]
        options.text_score = float(config.get("text_score", options.text_score))
        # По умолчанию снижаем шум RapidOCR (INFO о CUDA в CPU-профиле)
        options.print_verbose = False
        if det_path is not None:
            options.det_model_path = det_path
        if rec_path is not None:
            options.rec_model_path = rec_path
        if keys_path is not None:
            options.rec_keys_path = keys_path

        cls_path = self._resolve_model_path(config.get("cls_model_path"))
        if cls_path is None:
            cls_path = self._get_packaged_cls_model_path()
        if cls_path is not None:
            options.cls_model_path = cls_path

        if "bitmap_area_threshold" in config:
            try:
                options.bitmap_area_threshold = float(config.get("bitmap_area_threshold"))
            except (TypeError, ValueError):  # noqa: PERF203
                pass

        if "force_full_page_ocr" in config:
            options.force_full_page_ocr = bool(config.get("force_full_page_ocr"))

        extra_params = config.get("rapidocr_params")
        if isinstance(extra_params, Mapping):
            options.rapidocr_params.update(dict(extra_params))

        gpu_mem_limit_bytes = config.get("gpu_mem_limit_bytes")
        gpu_mem_limit_gb = config.get("gpu_mem_limit_gb")
        if gpu_mem_limit_bytes is None and gpu_mem_limit_gb is not None:
            try:
                gpu_mem_limit_bytes = int(float(gpu_mem_limit_gb) * _BYTES_IN_GB)
            except (TypeError, ValueError):  # noqa: PERF203
                gpu_mem_limit_bytes = None

        if gpu_mem_limit_bytes is not None:
            try:
                gpu_mem_limit_bytes_int = int(gpu_mem_limit_bytes)
            except (TypeError, ValueError):  # noqa: PERF203
                gpu_mem_limit_bytes_int = None
            if gpu_mem_limit_bytes_int is not None and gpu_mem_limit_bytes_int > 0:
                for key in (
                    "EngineConfig.onnxruntime.cuda_ep_cfg.gpu_mem_limit",
                    "EngineConfig.onnxruntime.gpu_mem_limit",
                ):
                    options.rapidocr_params.setdefault(key, gpu_mem_limit_bytes_int)

        flag_params: dict[str, bool] = {}
        for flag_name in ("use_det", "use_cls", "use_rec"):
            if flag_name in config:
                value = config.get(flag_name)
                if value is None:
                    continue
                bool_value = bool(value)
                setattr(options, flag_name, bool_value)
                flag_params[f"Global.{flag_name}"] = bool_value

        forced_params: dict[str, Any] = {}
        if keys_path is not None:
            forced_params["Rec.rec_keys_path"] = keys_path
        forced_params.update(flag_params)

        forced_params.setdefault("EngineConfig.onnxruntime.use_cuda", True)
        forced_params.setdefault("EngineConfig.onnxruntime.cuda_ep_cfg.device_id", 0)

        log_level = str(config.get("log_level") or "error").upper()
        forced_params.setdefault("Global.log_level", log_level)

        if forced_params:
            options.rapidocr_params.update(forced_params)

        logger.info(
            "RapidOCR options: bitmap_area_threshold={bitmap_area_threshold}, force_full_page_ocr={force_full_page_ocr}, gpu_mem_limit_bytes={gpu_mem_limit_bytes}",
            bitmap_area_threshold=options.bitmap_area_threshold,
            force_full_page_ocr=options.force_full_page_ocr,
            gpu_mem_limit_bytes=options.rapidocr_params.get("EngineConfig.onnxruntime.cuda_ep_cfg.gpu_mem_limit")
            or options.rapidocr_params.get("EngineConfig.onnxruntime.gpu_mem_limit"),
        )

        return options

    def _resolve_model_path(self, raw: Any) -> str | None:
        """Возвращает абсолютный путь до модели либо None, если значение отсутствует."""
        if raw is None:
            return None
        return str(Path(str(raw)).expanduser())

    @staticmethod
    def _get_packaged_cls_model_path() -> str | None:
        """Ищет штатный CLS-файл внутри пакета rapidocr и возвращает его путь."""
        try:
            import rapidocr  # type: ignore
        except ImportError:
            return None

        candidate = Path(rapidocr.__file__).parent / "models" / "ch_ppocr_mobile_v2.0_cls_infer.onnx"
        if candidate.exists():
            return str(candidate)
        return None

    def _convert(self, uri: str) -> ConversionResult:
        """Определяет тип URI, проверяет наличие файла и запускает Docling-конвертацию."""
        parsed_uri = urlparse(uri)
        if parsed_uri.scheme in ("http", "https"):
            return self._converter.convert(
                uri,
                max_num_pages=self._max_pages,
                max_file_size=self._max_file_size,
            )

        if parsed_uri.scheme == "file":
            path = Path(unquote(parsed_uri.path))
        else:
            path = Path(uri)
        if not path.exists():
            raise FileNotFoundError(f"Не удалось найти документ по пути: {uri}")
        return self._converter.convert(
            path,
            max_num_pages=self._max_pages,
            max_file_size=self._max_file_size,
        )

    def _evaluate_quality(self, confidence: Mapping[str, Any]) -> dict[str, Any] | None:
        """Сравнивает метрики качества с порогами и формирует краткий отчёт."""
        thresholds: dict[str, str] = {}
        if self._min_mean_grade:
            thresholds["min_mean_grade"] = self._min_mean_grade
        if self._min_low_grade:
            thresholds["min_low_grade"] = self._min_low_grade
        if not thresholds:
            return None

        mean_grade = str(confidence.get("mean_grade") or "").upper()
        lowest_grade = str(confidence.get("lowest_grade") or "").upper()

        mean_ok = self._grade_meets_threshold(mean_grade, self._min_mean_grade)
        lowest_ok = self._grade_meets_threshold(lowest_grade, self._min_low_grade)

        details: dict[str, Any] = {
            "mean_grade": mean_grade or None,
            "lowest_grade": lowest_grade or None,
        }
        passed = bool(mean_ok and lowest_ok)
        return {"passed": passed, "thresholds": thresholds, "details": details}

    def _grade_meets_threshold(self, actual: str, required: str | None) -> bool:
        """Возвращает True, если оценка >= запрошенного порога качества."""
        if required is None or required not in _GRADE_ORDER:
            return True
        if actual not in _GRADE_ORDER:
            return False
        return _GRADE_ORDER.index(actual) >= _GRADE_ORDER.index(required)

    def _extract_origin(self, result: ConversionResult) -> dict[str, Any] | None:
        """Достаёт из Docling-результата сведения об исходном файле (тип, имя, URI)."""
        origin = getattr(result.document, "origin", None)
        if origin is None:
            return None
        origin_dict: dict[str, Any] = {}
        for field_name in ("mimetype", "filename", "uri"):
            value = getattr(origin, field_name, None)
            if value is not None:
                origin_dict[field_name] = value
        return origin_dict or None

    def _collect_assets(self, result: ConversionResult) -> tuple[int, list[dict[str, Any]]]:
        """Проходит по элементам документа и возвращает счётчик + метаданные ассетов."""
        document = getattr(result, "document", None)
        if document is None or not hasattr(document, "iterate_items"):
            return 0, []

        page_sizes = self._build_page_size_index(result)
        total_items = 0
        assets: list[dict[str, Any]] = []
        for element, _level in document.iterate_items():
            total_items += 1
            if isinstance(element, (PictureItem, TableItem)):
                asset = self._build_asset_entry(element, document, page_sizes)
                if asset:
                    assets.append(asset)
        return total_items, assets

    def _build_asset_entry(
        self,
        element: Any,
        document: Any,
        page_sizes: dict[int, tuple[float, float]],
    ) -> dict[str, Any] | None:
        """Формирует описание ассета: тип, ссылки, позиционирование и спец. детали."""
        asset: dict[str, Any] = {"type": element.__class__.__name__}
        resource_uri = getattr(element, "resource_uri", None)
        if resource_uri:
            asset["uri"] = resource_uri

        page_num, bbox, coord_origin = self._first_provenance(element)
        if page_num is not None:
            asset["page"] = page_num
        if bbox is not None:
            asset["bbox"] = bbox
            normalized_bbox = self._normalize_bbox(bbox, page_num, coord_origin, page_sizes)
            if normalized_bbox is not None:
                asset["bbox_norm"] = normalized_bbox
            if coord_origin:
                asset["bbox_origin"] = coord_origin
        caption = self._safe_caption(element, document)
        if caption:
            asset["caption"] = caption

        if isinstance(element, TableItem):
            headers = self._extract_table_headers(element)
            if headers:
                asset["headers"] = headers
            table_context = self._extract_table_context_meta(element)
            if table_context:
                asset["table_context"] = table_context

        return asset

    def _extract_table_context_meta(self, table: TableItem) -> dict[str, Any] | None:
        """Возвращает дополнительные метаданные таблицы из FloatingMeta.* с префиксом table_ctx__.*"""

        meta = getattr(table, "meta", None)
        if meta is None:
            return None

        # FloatingMeta — pydantic-модель, поэтому предпочтительно использовать model_dump,
        # но на всякий случай поддерживаем и __dict__.
        if hasattr(meta, "model_dump"):
            try:
                raw: Any = meta.model_dump()
            except Exception:  # noqa: BLE001
                raw = getattr(meta, "__dict__", {})
        else:
            raw = getattr(meta, "__dict__", {})

        if not isinstance(raw, dict):
            return None

        # Извлекаем только поля с префиксом document_ctx__
        prefix = "document_ctx__"
        table_context: dict[str, Any] = {}
        for key, value in raw.items():
            if not isinstance(key, str) or not key.startswith(prefix):
                continue
            short_key = key[len(prefix) :]
            table_context[short_key] = value

        return table_context or None

    def _post_process_excel(self, source_uri: str, result: ConversionResult) -> dict[str, dict[str, Any]]:
        """Обогащает Excel-документы метаданными после конвертации."""
        document = getattr(result, "document", None)
        if document is None:
            return {}
        
        # Проверяем, что это Excel-документ
        if not self._looks_like_excel(source_uri, document):
            return {}
        
        try:
            return enhance_excel_tables(document, source_uri)
        except Exception:  # noqa: BLE001
            logger.warning("Не удалось обогатить Excel-таблицы", exc_info=True)
        return {}

    def _looks_like_excel(self, source_uri: str, document: Any) -> bool:
        """Определяет, относится ли исходный документ к Excel по mime/расширению."""
        origin = getattr(document, "origin", None)
        mimetype = getattr(origin, "mimetype", None)
        if isinstance(mimetype, str) and mimetype.endswith("sheet"):
            return True
        
        parsed = urlparse(source_uri)
        if parsed.scheme in ("", "file"):
            path = Path(unquote(parsed.path if parsed.scheme == "file" else source_uri))
            return path.suffix.lower() == ".xlsx"
        return False

    def _first_provenance(self, element: Any) -> tuple[int | None, list[float] | None, str | None]:
        """Извлекает первую провенанс-запись с номером страницы, рамкой и системой координат."""
        provenance = getattr(element, "prov", None)
        if not isinstance(provenance, list) or not provenance:
            return None, None, None
        prov_entry = provenance[0]
        if not isinstance(prov_entry, dict):
            return None, None, None
        page = prov_entry.get("page") or prov_entry.get("page_no")
        page_num = int(page) if isinstance(page, int) else None
        bbox = self._to_xyxy(prov_entry.get("bbox"))
        coord_origin = prov_entry.get("coord_origin")
        if isinstance(coord_origin, str):
            coord_origin = coord_origin.upper()
        else:
            coord_origin = None
        return page_num, bbox, coord_origin

    def _safe_caption(self, element: Any, document: Any) -> str | None:
        """Безопасно пытается получить подпись элемента и возвращает очищенный текст."""
        if not hasattr(element, "caption_text"):
            return None
        try:
            caption = element.caption_text(document)  # type: ignore[attr-defined]
        except Exception:
            return None
        if isinstance(caption, str):
            stripped = caption.strip()
            if stripped:
                return stripped
        return None

    def _extract_table_headers(self, table: TableItem) -> list[str] | None:
        """Возвращает список заголовков таблицы по первой строке, исключая пустые ячейки."""
        data = getattr(table, "data", None)
        if data is None:
            return None
        grid = getattr(data, "grid", None)
        if not grid or not isinstance(grid, list) or not grid[0]:
            return None
        headers = [getattr(cell, "text", "").strip() for cell in grid[0]]
        filtered = [header for header in headers if header]
        return filtered or None

    def _to_xyxy(self, box: Any) -> list[float] | None:
        """Конвертирует разные варианты описания прямоугольника в [x0, y0, x1, y1]."""
        if isinstance(box, dict):
            keys = set(box.keys())
            if {"xmin", "ymin", "xmax", "ymax"}.issubset(keys):
                return [float(box[key]) for key in ("xmin", "ymin", "xmax", "ymax")]
            if {"x", "y", "w", "h"}.issubset(keys):
                x0 = float(box["x"])
                y0 = float(box["y"])
                x1 = x0 + float(box["w"])
                y1 = y0 + float(box["h"])
                return [x0, y0, x1, y1]
            if {"l", "t", "r", "b"}.issubset(keys):
                return [float(box["l"]), float(box["t"]), float(box["r"]), float(box["b"])]
            nested = box.get("bbox")
            if isinstance(nested, (list, tuple)) and len(nested) == 4:
                return [float(value) for value in nested]
        if isinstance(box, (list, tuple)) and len(box) == 4:
            return [float(value) for value in box]
        return None

    def _normalize_bbox(
        self,
        bbox: list[float],
        page_num: int | None,
        coord_origin: str | None,
        page_sizes: dict[int, tuple[float, float]],
    ) -> list[float] | None:
        """Переводит рамку в относительные координаты страницы с учётом ориентации."""
        if page_num is None:
            return None
        dimensions = page_sizes.get(page_num)
        if not dimensions:
            return None
        width, height = dimensions
        if width <= 0 or height <= 0:
            return None

        x0, y0, x1, y1 = bbox
        if coord_origin == "BOTTOMLEFT":
            y0, y1 = height - y1, height - y0

        x0_norm = x0 / width
        y0_norm = y0 / height
        x1_norm = x1 / width
        y1_norm = y1 / height

        normalized = [
            max(0.0, min(1.0, value))
            for value in (x0_norm, y0_norm, x1_norm, y1_norm)
        ]
        if normalized[2] <= normalized[0] or normalized[3] <= normalized[1]:
            return None
        return normalized

    def _build_page_size_index(
        self,
        result: ConversionResult,
    ) -> dict[int, tuple[float, float]]:
        """Строит словарь {номер страницы: (ширина, высота)} для дальнейшей нормализации."""
        doc = getattr(result, "document", None)
        pages = getattr(doc, "pages", None)
        if not pages:
            return {}

        sizes: dict[int, tuple[float, float]] = {}
        if isinstance(pages, dict):
            iterator = pages.items()
        elif isinstance(pages, (list, tuple)):
            iterator = enumerate(pages, start=1)
        else:
            return {}

        for key, page in iterator:
            page_no = getattr(page, "page_no", None)
            if not isinstance(page_no, int):
                candidate = key if isinstance(key, int) else None
                if candidate is None:
                    try:
                        candidate = int(key)
                    except (TypeError, ValueError):
                        candidate = None
                page_no = candidate
            if not isinstance(page_no, int):
                continue
            size = getattr(page, "size", None)
            dimensions = self._extract_size(size)
            if dimensions:
                sizes[page_no] = dimensions
        return sizes

    def _extract_size(self, size: Any) -> tuple[float, float] | None:
        """Извлекает размер из объекта."""
        return extract_page_size(size)

    # Паттерны критических ошибок, при которых конвертация должна быть прервана
    _CRITICAL_ERROR_PATTERNS: tuple[str, ...] = (
        "Failed to allocate memory",  # Нехватка памяти ONNX/CUDA
        "ONNXRuntimeError",  # Критические ошибки инференса моделей
        "RUNTIME_EXCEPTION",  # Runtime исключения ONNX
        "out of memory",  # Общие ошибки памяти
        "CUDA error",  # Ошибки CUDA
    )

    def _extract_critical_errors(self, result: ConversionResult) -> list[str]:
        """Извлекает критические ошибки из результата конвертации.
        
        Проверяет массив ошибок Docling на наличие критических паттернов,
        которые указывают на невозможность корректной обработки документа.
        """
        if not result.errors:
            return []

        critical_errors: list[str] = []
        for error in result.errors:
            message = getattr(error, "error_message", str(error))
            # Проверяем наличие критических паттернов в сообщении об ошибке
            for pattern in self._CRITICAL_ERROR_PATTERNS:
                if pattern.lower() in message.lower():
                    critical_errors.append(message)
                    break
        
        return critical_errors

    def _dump_markdown(self, result: ConversionResult, source: DocumentSource) -> None:
        """Сохраняет Markdown-дамп результата конвертации в tmp с именем исходного файла."""
        document = getattr(result, "document", None)
        if document is None or not hasattr(document, "export_to_markdown"):
            return
        try:
            markdown = document.export_to_markdown()
        except Exception:  # noqa: BLE001
            logger.warning("Не удалось получить Markdown из Docling-документа", exc_info=True)
            return

        try:
            parsed = urlparse(source.uri)
            if parsed.scheme in ("http", "https"):
                original_name = Path(parsed.path).name
            elif parsed.scheme == "file":
                original_name = Path(unquote(parsed.path)).name
            else:
                original_name = Path(source.uri).name

            stem = Path(original_name).stem or "document"
            target_dir = Path("tmp")
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / f"{stem}.md"
            target_path.write_text(markdown, encoding="utf-8")
        except Exception:  # noqa: BLE001
            logger.warning("Не удалось сохранить Markdown-дамп Docling", exc_info=True)

    def _validate_conversion_result(
        self,
        result: ConversionResult,
        source: DocumentSource,
    ) -> None:
        """Валидирует результат конвертации на критические ошибки и неуспешные статусы.
        
        Выбрасывает исключение если:
        - Обнаружены критические ошибки в result.errors
        - Статус конвертации FAILURE или PARTIAL_SUCCESS
        """
        # Импортируем ConversionStatus для проверки статуса
        from docling.datamodel.base_models import ConversionStatus
        
        # Проверка статуса конвертации
        failed_statuses = {ConversionStatus.FAILURE, ConversionStatus.PARTIAL_SUCCESS}
        if result.status in failed_statuses:
            error_messages = [getattr(e, "error_message", str(e)) for e in (result.errors or [])]
            summary = "; ".join(msg[:200] for msg in error_messages[:3]) if error_messages else "нет деталей"
            
            logger.error(
                "Конвертация завершилась с ошибкой: tenant_id={tenant_id} document_id={document_id} "
                "status={status} errors={errors}",
                tenant_id=source.tenant_id,
                document_id=source.document_id,
                status=result.status.value,
                errors=summary,
            )
            raise RuntimeError(
                f"Конвертация документа завершилась неуспешно: status={result.status.value}, errors={summary}"
            )
        
        # Проверка критических ошибок в result.errors
        critical_errors = self._extract_critical_errors(result)
        if not critical_errors:
            return

        # Логируем детали критических ошибок
        error_count = len(critical_errors)
        logger.error(
            "Критические ошибки конвертации: tenant_id={tenant_id} document_id={document_id} "
            "errors_count={errors_count}",
            tenant_id=source.tenant_id,
            document_id=source.document_id,
            errors_count=error_count,
        )
        for idx, error_msg in enumerate(critical_errors, start=1):
            logger.error(
                "Критическая ошибка #{idx}: {error_msg}",
                idx=idx,
                error_msg=error_msg[:500],  # Ограничиваем длину сообщения
            )

        # Формируем сводное сообщение об ошибках
        summary = "; ".join(err[:200] for err in critical_errors[:3])
        if error_count > 3:
            summary += f" (и ещё {error_count - 3} ошибок)"
        
        raise RuntimeError(f"Критические ошибки конвертации: {summary}")

    def convert(self, source: DocumentSource) -> NormalizedDocument:
        """Конвертирует источник Docling'ом, собирает метаданные и возвращает нормализованный документ."""
        # Основная конвертация через Docling
        result = self._convert(source.uri)
        pages_count = len(getattr(result, "pages", []) or [])
        self._log_stage_event(
            stage="docling_convert",
            source=source,
            pages=pages_count,
        )

        # Отладочное логирование статуса и ошибок Docling
        confidence_info = ""
        if result.confidence:
            try:
                confidence_info = f"pages_with_confidence={len(result.confidence.pages)}"
            except Exception:
                pass
        
        logger.info(
            "Docling result: status={status} pages_count={pages_count} errors_count={errors_count} "
            "{confidence_info} errors={errors}",
            status=result.status.value if result.status else "None",
            pages_count=len(result.pages) if result.pages else 0,
            errors_count=len(result.errors) if result.errors else 0,
            confidence_info=confidence_info,
            errors=[getattr(e, "error_message", str(e))[:200] for e in (result.errors or [])],
        )

        # Валидация на критические ошибки (память, ONNX и т.д.)
        self._validate_conversion_result(result, source)

        # Постпроцессинг Excel-таблиц (если это Excel-документ)
        table_context_index = self._post_process_excel(source.uri, result)
        self._log_stage_event(
            stage="excel_post_process",
            source=source,
            tables=len(table_context_index),
        )

        # Сохраняем Excel как Arrow-артефакты для code-executor
        arrow_artifacts = {}
        if self._looks_like_excel(source.uri, result.document):
            arrow_artifacts = save_excel_as_arrow(
                source_uri=source.uri,
                tenant_id=source.tenant_id,
                document_id=source.document_id,
            )
            if arrow_artifacts:
                self._log_stage_event(
                    stage="excel_arrow_artifacts",
                    source=source,
                    sheets=len(arrow_artifacts.get("sheets", [])),
                )

        self._dump_markdown(result, source)

        # Сбор метаданных документа
        metadata = self._build_metadata(result, source)
        self._log_stage_event(
            stage="metadata_build",
            source=source,
            meta_keys=len(metadata),
        )

        # Добавляем индекс контекстов таблиц в метаданные
        if table_context_index:
            metadata["table_context_index"] = table_context_index

        # Добавляем информацию об Arrow-артефактах для code-executor
        if arrow_artifacts:
            metadata["arrow_artifacts"] = arrow_artifacts

        # Сбор ассетов (изображения, таблицы)
        total_items, assets = self._collect_assets(result)
        self._log_stage_event(
            stage="assets_collect",
            source=source,
            items=total_items,
            assets=len(assets),
        )
        if total_items:
            metadata["items_count"] = total_items

        # Завершение конвертации
        self._log_stage_event(stage="converter_ready", source=source)

        return NormalizedDocument(
            document_id=source.document_id,
            tenant_id=source.tenant_id,
            content=result.document,
            metadata=metadata,
            assets=assets,
        )

    def _log_stage_event(
        self,
        *,
        stage: str,
        source: DocumentSource,
        **extra: Any,
    ) -> None:
        """Логирует факт завершения этапа с коротким контекстом."""
        # Формируем строку с дополнительными параметрами
        extra_parts = " ".join(f"{key}={value}" for key, value in extra.items())
        extra_suffix = f" {extra_parts}" if extra_parts else ""
        logger.info(
            "Docling этап {stage} завершён: tenant_id={tenant_id} document_id={document_id} uri={uri}{extra_suffix}",
            stage=stage,
            tenant_id=source.tenant_id,
            document_id=source.document_id,
            uri=source.uri,
            extra_suffix=extra_suffix,
        )

    def _build_metadata(
        self,
        result: ConversionResult,
        source: DocumentSource,
    ) -> dict[str, Any]:
        """Объединяет статус Docling, ошибки, confidence и исходные метаданные в единый словарь."""
        metadata: dict[str, Any] = {
            "status": result.status.value,
            "errors": [error.error_message for error in result.errors],
        }

        source_meta = dict(source.metadata or {})
        for key, value in source_meta.items():
            metadata.setdefault(key, value)

        if result.confidence is not None:
            confidence_dict = result.confidence.model_dump()
            metadata["confidence"] = confidence_dict
            quality_report = self._evaluate_quality(confidence_dict)
            if quality_report is not None:
                metadata["quality"] = quality_report

        pages_count = len(getattr(result, "pages", []) or [])
        if pages_count:
            metadata["pages_count"] = pages_count

        origin_metadata = self._extract_origin(result)
        if origin_metadata:
            metadata["origin"] = origin_metadata

        return metadata
