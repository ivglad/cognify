from __future__ import annotations

import logging

from typing import Annotated

from fastapi import APIRouter, Depends

from rag.api import deps, schemas
from rag.api.services import search as search_service
from rag.utils.timing import timed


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
    with timed(timings, "search"):
        results, normalized_query, _limit = await search_service.execute_search_async(
            request=request,
            default_limit=settings.search_default_limit,
            normalizer=normalizer,
            embedding_provider=embedding_provider,
            vector_db=vector_db,
        )

    context_limit = request.context_limit or settings.answer_context_limit
    # Переупорядочиваем результаты для улучшения релевантности
    with timed(timings, "rerank"):
        import asyncio
        reranked = await asyncio.to_thread(reranker.rerank, normalized_query, results, context_limit)
    contexts = search_service.serialize_results(reranked)

    # Формируем контекстный текст для LLM с метаданными документов
    context_text = "\n\n".join(
        f"Документ {item.metadata.get('original_basename', '')}, страница {item.metadata.get('page', '')}: {item.text}" for item in contexts
    )
    
    logger = logging.getLogger("uvicorn.error")
    logger.info({"event": "ответ_контекст", "context": context_text})
    
    # Создаём промпт для LLM с инструкциями и контекстом
    prompt = (
        "Ты — умный помощник по поиску по документам. Рассуждай шаг за шагом для ответа на вопрос. "
        "Контекст может содержать как обычный текст так и сложные структуры: параграфы, списки, таблицы в формате Markdown. "
        "Если контекст содержит таблицы (в том числе в формате Markdown), анализируй их и используй для ответа. "
        "В контексте содержится список чанков с основным текстом, заголовками, названиями листов и другой полезной metadata которая может содержать информацию и связь в таблицах и других объектах. "
        "Ответы должны быть короткими и точными - без примеров и пояснений, но допускаются короткие ссылки к источнику (контексту) в формате [Источник: <ссылка>]. "
        "ВАЖНО - если ответа в контексте нет, явно сообщи об этом, не выдумывай ответ.\n\n"
        f"Вопрос: {request.query}\n\nКонтекст:\n{context_text}"
    )

    llm_runtime_options = dict(request.llm_options or {})
    with timed(timings, "llm"):
        answer_text = await llm.complete(prompt, **llm_runtime_options)

    return schemas.AnswerResponse(answer=answer_text, contexts=contexts)
