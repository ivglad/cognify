from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

from docling.document_converter import PdfFormatOption
from docling.datamodel.pipeline_options import ThreadedPdfPipelineOptions
from docling.pipeline.base_pipeline import BasePipeline
from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline, ThreadedItem


class ProgressLogOptions(BaseModel):
    """Настройки логирования прогресса конвертации страниц."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    every_pages: int = 10
    interval_seconds: float = 5.0


class ProgressThreadedPdfPipelineOptions(ThreadedPdfPipelineOptions):
    """Threaded PDF-опции с дополнительной конфигурацией прогресса."""

    progress_log: ProgressLogOptions = Field(default_factory=ProgressLogOptions)


@dataclass
class _ProgressState:
    """Состояние прогресса для одного документа."""

    total_pages: int
    processed: int = 0
    last_log_time: float = 0.0
    last_page_no: int = 0
    start_time: float = 0.0


class ProgressStandardPdfPipeline(StandardPdfPipeline):
    """PDF-пайплайн с логированием прогресса обработки страниц."""

    def __init__(self, pipeline_options: ProgressThreadedPdfPipelineOptions) -> None:
        super().__init__(pipeline_options)
        self._progress_lock = threading.Lock()
        self._progress_state: dict[int, _ProgressState] = {}

    def _release_page_resources(self, item: ThreadedItem) -> None:
        """Освобождает ресурсы страницы и логирует прогресс."""
        super()._release_page_resources(item)
        self._log_progress(item)

    def _log_progress(self, item: ThreadedItem) -> None:
        """Печатает прогресс по мере завершения страниц."""
        progress_options = self._get_progress_options()
        if progress_options is None or not progress_options.enabled:
            return

        conv_res_id = id(item.conv_res)
        now = time.monotonic()

        with self._progress_lock:
            state = self._progress_state.get(conv_res_id)
            if state is None:
                total_pages = len(item.conv_res.pages) or item.conv_res.input.page_count
                state = _ProgressState(total_pages=total_pages, start_time=now)
                self._progress_state[conv_res_id] = state

            state.processed += 1
            state.last_page_no = item.page_no + 1

            should_log_time = (
                progress_options.interval_seconds > 0
                and now - state.last_log_time >= progress_options.interval_seconds
            )
            should_log_final = state.processed >= state.total_pages

            if should_log_time or should_log_final:
                state.last_log_time = now
                progress_pct = (
                    (state.processed / state.total_pages) * 100.0
                    if state.total_pages
                    else 0.0
                )
                elapsed = now - state.start_time
                logger.info(
                    "Прогресс конвертации: обработано {processed}/{total} ({pct:.1f}%) "
                    "страница={page_no} время={elapsed:.1f}s",
                    processed=state.processed,
                    total=state.total_pages,
                    pct=progress_pct,
                    page_no=state.last_page_no,
                    elapsed=elapsed,
                )

            if should_log_final:
                self._progress_state.pop(conv_res_id, None)

    def _get_progress_options(self) -> ProgressLogOptions | None:
        """Возвращает настройки прогресса из pipeline_options."""
        options = getattr(self.pipeline_options, "progress_log", None)
        if isinstance(options, ProgressLogOptions):
            return options
        return None


class ProgressPdfFormatOption(PdfFormatOption):
    """PDF-опция формата с прогресс-логированием."""

    pipeline_cls: type[BasePipeline] = ProgressStandardPdfPipeline
