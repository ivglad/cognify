from __future__ import annotations

from fastapi import APIRouter, Depends

from rag.api import deps, schemas
from rag.api.services import search as search_service


router = APIRouter(prefix="/answer", tags=["answer"])


@router.post("", response_model=schemas.AnswerResponse, summary="Получение ответа на вопрос с поддержкой контекста")
async def answer(
    request: schemas.AnswerRequest,
    settings: deps.AppSettings = Depends(deps.get_settings),
    normalizer=Depends(deps.get_normalizer),
    embedding_provider=Depends(deps.get_embedding_provider),
    vector_db=Depends(deps.get_vector_db_adapter),
    reranker=Depends(deps.get_reranker),
    llm=Depends(deps.get_llm_provider),
) -> schemas.AnswerResponse:
    results, normalized_query, _limit = search_service.execute_search(
        request=request,
        default_limit=settings.search_default_limit,
        normalizer=normalizer,
        embedding_provider=embedding_provider,
        vector_db=vector_db,
    )

    context_limit = request.context_limit or settings.answer_context_limit
    reranked = reranker.rerank(normalized_query, results, context_limit)
    contexts = search_service.serialize_results(reranked)

    context_text = "\n\n".join(
        f"Документ {item.document_id}: {item.text}" for item in contexts
    )
    prompt = (
        "Ты помощник, отвечающий на вопрос пользователя по предоставленным выдержкам. "
        "Если ответ отсутствует в контексте, explicitly сообщи об этом.\n\n"
        f"Вопрос: {request.query}\n\nКонтекст:\n{context_text}"
    )

    answer_text = await llm.complete(prompt, **(request.answer_options or {}))
    return schemas.AnswerResponse(answer=answer_text, contexts=contexts)
