from __future__ import annotations

from loguru import logger

from typing import Annotated, Mapping

from fastapi import APIRouter, Depends

from api import deps, schemas
from api.services import search as search_service
from api.services.context_builder import get_context_planner
from utils.timing import timed


router = APIRouter(prefix="/answer", tags=["answer"])

Timings = Annotated[dict[str, float], Depends(deps.get_pipeline_timings)]


@router.post("", response_model=schemas.AnswerResponse, summary="Получение ответа на вопрос с поддержкой контекста")
async def answer(
    request: schemas.AnswerRequest,
    timings: Timings,
    settings: deps.AppSettings = Depends(deps.get_settings),
    normalizer=Depends(deps.get_normalizer),
    embedding_provider=Depends(deps.get_embedding_provider),
    vector_db=Depends(deps.get_vector_db_adapter),
    reranker=Depends(deps.get_reranker),
    llm=Depends(deps.get_llm_provider),
) -> schemas.AnswerResponse:
    """Генерирует ответ на вопрос на основе найденных документов."""
    app_config = deps.get_app_config()
    vector_db_config = app_config.get("vector_db", {}) if isinstance(app_config, dict) else {}
    search_limit, context_limit, retrieval_limit = search_service.resolve_limits_for_answer(request, settings, reranker)

    with timed(timings, "search"):
        results, normalized_query, _limit = await search_service.execute_search_async(
            request=request,
            retrieval_limit=retrieval_limit,
            normalizer=normalizer,
            embedding_provider=embedding_provider,
            vector_db=vector_db,
            vector_db_config=vector_db_config,
        )
    _log_stage("search", timings, documents=len(results))

    # Переупорядочиваем результаты для улучшения релевантности
    with timed(timings, "rerank"):
        import asyncio
        reranked = await asyncio.to_thread(reranker.rerank, normalized_query, results, context_limit)
    contexts = search_service.serialize_results(reranked)
    _log_stage("rerank", timings, candidates=len(results), selected=len(reranked))

    # Оптимизируем контекст: объединяем табличные чанки, удаляем дублирующиеся шапки
    context_planner = get_context_planner()
    optimized_contexts = context_planner.optimize(contexts)

    # Формируем контекстный текст для LLM с богатой метаинформацией
    context_text = "\n\n".join(_format_context_entry(item) for item in optimized_contexts)
    
    logger.info(
        f"Оптимизированных чанков в контексе: {len(contexts) - len(optimized_contexts)}",
        before=len(contexts),
        after=len(optimized_contexts),
    )
    logger.info(f"Контекст: {context_text}")

    # Формируем историю чата
    history_text = ""
    if request.messages:
        history_parts = []
        for msg in request.messages:
            role_name = "Пользователь" if msg.role == "user" else "Ассистент"
            history_parts.append(f"{role_name}: {msg.content}")
        history_text = "\n".join(history_parts)

    # Создаём промпт для LLM с инструкциями и контекстом
    prompt_parts = [
        "Ты — умный помощник по поиску по документам. Рассуждай шаг за шагом для ответа на вопрос.",
        "Контекст может содержать как обычный текст так и сложные структуры: параграфы, списки, таблицы.",
        "В контексте содержится объединённый список чанков с основным текстом и информацией о документе и странице.\n",
        "ПРАВИЛА ФОРМАТИРОВАНИЯ ОТВЕТА:",
        "- Ответы должны быть краткими и по существу",
        "- НЕ используй Markdown-таблицы (| --- |), они не поддерживаются",
        "- Для структурированных данных используй нумерованные или маркированные списки",
        "- Можно использовать *жирный* и _курсив_ для выделения",
        "- ВАЖНО: если ответа в контексте нет, явно сообщи об этом, не выдумывай ответ!\n",
        f"Контекст:\n{context_text}\n"
    ]

    if history_text:
        prompt_parts.append(f"История чата:\n{history_text}\n")

    prompt_parts.append(f"Текущий вопрос: {request.query}")
    
    prompt = "\n".join(prompt_parts)

    llm_runtime_options = dict(request.llm_options or {})
    llm_runtime_options["llm_models"] = request.llm_models
    with timed(timings, "llm"):
        answer_text = await llm.complete(prompt, **llm_runtime_options)
    _log_stage("llm", timings)

    get_model_info = getattr(llm, 'get_last_model_info', None)
    if callable(get_model_info):
        model_info = get_model_info()
        if model_info:
            timings["_meta_model"] = model_info.get("model")
            timings["_meta_provider"] = model_info.get("provider")

    usage = None
    get_usage = getattr(llm, 'get_last_usage', None)
    if callable(get_usage):
        usage = get_usage()

    return schemas.AnswerResponse(answer=answer_text, contexts=contexts, usage=usage)


def _log_stage(stage: str, timings: Mapping[str, float], **fields: object) -> None:
    """Логирует длительность этапа /answer в секундах."""
    duration = timings.get(stage)
    if duration is None:
        return
    duration_s = round(duration, 3)
    logger.info(
        f"Этап {stage} завершён за {duration_s:.3f} c",
        stage=stage,
        duration_s=duration_s,
        **fields,
    )


def _format_context_entry(chunk: schemas.SearchResultChunk) -> str:
    """Собирает текст чанка с ключевыми метаданными для LLM."""
    metadata: Mapping[str, any] = chunk.metadata or {}
    header_parts: list[str] = []

    document_name = _extract_document_name(metadata)
    if document_name:
        header_parts.append(f"Документ: {document_name}")

    page_label = _extract_page_label(metadata)
    if page_label:
        header_parts.append(page_label)

    header = " | ".join(header_parts)
    if header:
        return f"{header}\n{chunk.text}".strip()
    return chunk.text


def _extract_document_name(metadata: Mapping[str, any]) -> str | None:
    """Возвращает имя исходного документа из вложенных метаданных."""
    document = metadata.get("document") if isinstance(metadata, Mapping) else None
    if not isinstance(document, Mapping):
        return None
    for key in ("original_basename", "original_filename", "filename"):
        value = document.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _extract_page_label(metadata: Mapping[str, any]) -> str | None:
    """Подготавливает подпись страницы с учётом названия."""
    page_name = metadata.get("page_name") if isinstance(metadata, Mapping) else None
    if isinstance(page_name, str) and page_name.strip():
        return f"Страница: {page_name.strip()}"
    return None
