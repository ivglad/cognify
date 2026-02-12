from __future__ import annotations

import re
from pathlib import Path
from loguru import logger

from typing import Annotated, Mapping, Sequence

from fastapi import APIRouter, Depends

from api import deps, schemas
from api.services import search as search_service
from api.services.context_builder import get_context_planner
from api.services.token_counter import get_token_counter
from api.services.code_executor import get_code_executor_client, CodeExecutionResult
from api.services.calculation_detector import detect_calculation_intent, build_code_generation_prompt
from convert.docling.excel_artifact import list_artifacts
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
    search_limit, retrieval_limit = search_service.resolve_limits_for_answer(request, settings, reranker)

    context_token_limit = _resolve_token_limit(request, "context_token_limit", 8192)
    history_token_limit = _resolve_token_limit(request, "history_token_limit", 4096)
    token_counter = get_token_counter()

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

    # Переупорядочиваем результаты для улучшения релевантности (берём широкий пул)
    rerank_pool_limit = min(len(results), 100)
    with timed(timings, "rerank"):
        import asyncio
        reranked = await asyncio.to_thread(reranker.rerank, normalized_query, results, rerank_pool_limit)
    all_contexts = search_service.serialize_results(reranked)
    _log_stage("rerank", timings, candidates=len(results), selected=len(reranked))

    # Оптимизируем контекст: объединяем табличные чанки, удаляем дублирующиеся шапки
    context_planner = get_context_planner()
    optimized_contexts = context_planner.optimize(all_contexts)

    # Собираем контекст по бюджету токенов
    selected_contexts, context_tokens_used = _select_contexts_by_token_budget(
        optimized_contexts, context_token_limit, token_counter
    )
    context_text = "\n\n".join(_format_context_entry(item) for item in selected_contexts)

    # Проверяем, нужно ли выполнение кода для аналитических расчётов
    code_execution_result: str | None = None
    analysis_intent = detect_calculation_intent(request.query, optimized_contexts)
    
    if analysis_intent.needs_code_execution:
        logger.info(f"Обнаружен аналитический запрос, пробуем выполнить код")
        
        # Извлекаем document_id из контекста для поиска Arrow-артефактов
        document_ids = _extract_document_ids(optimized_contexts)
        
        with timed(timings, "code_execution"):
            code_execution_result = await _execute_analytical_code(
                query=request.query,
                context_text=context_text,
                tenant_id=request.tenant_id,
                document_ids=document_ids,
                llm=llm,
                llm_options=request.llm_options,
                llm_models=request.llm_models,
            )
        if code_execution_result:
            _log_stage("code_execution", timings)
            logger.info(f"Результат выполнения кода:\n{code_execution_result}")


    # Формируем историю чата по бюджету токенов
    history_text, history_tokens_used = _select_history_by_token_budget(
        request.messages, history_token_limit, token_counter
    )

    # Создаём промпт для LLM с инструкциями и контекстом
    prompt_parts = [
        "Ты — умный помощник по поиску по документам. Рассуждай шаг за шагом для ответа на вопрос.",
        "Контекст может содержать как обычный текст так и сложные структуры: параграфы, списки, таблицы.",
        "В контексте содержится объединённый список чанков с основным текстом и информацией о документе и странице.\n",
        "ПРАВИЛА ФОРМАТИРОВАНИЯ ОТВЕТА:",
        "- Ответы должны быть краткими, точными и по существу",
        "- НЕ транслируй свои рассуждения в ответе.",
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
    
    prompt_tokens_count = token_counter.count(prompt)
    logger.info(
        f"Отправка промпта в LLM: {prompt_tokens_count} токенов (Контекст: {len(selected_contexts)} шт / {context_tokens_used} ток, История: {history_tokens_used} ток)",
        tokens_total=prompt_tokens_count,
        tokens_context=context_tokens_used,
        tokens_history=history_tokens_used,
        chunks_count=len(selected_contexts),
    )
    logger.info(f"Контекст, переданный в LLM:\n{context_text}")

    # Если код успешно выполнен - возвращаем результат напрямую без второго LLM вызова
    if code_execution_result:
        logger.info("Аналитический запрос выполнен, возвращаем результат напрямую")
        return schemas.AnswerResponse(
            answer=code_execution_result,
            contexts=selected_contexts,
            usage=None,
        )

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

    return schemas.AnswerResponse(answer=answer_text, contexts=selected_contexts, usage=usage)


async def _execute_analytical_code(
    query: str,
    context_text: str,
    tenant_id: str,
    document_ids: list[str],
    llm: object,
    llm_options: dict | None,
    llm_models: list[str] | None,
) -> str | None:
    """
    Генерирует и выполняет код для аналитического запроса.

    Args:
        query: Запрос пользователя.
        context_text: Текст контекста с таблицами.
        tenant_id: ID тенанта.
        document_ids: Список ID документов из контекста.
        llm: LLM провайдер.
        llm_options: Опции LLM.
        llm_models: Модели LLM.

    Returns:
        Результат выполнения кода или None.
    """
    # Ищем Arrow-артефакты для документов из контекста (только видимые листы)
    artifacts_info: list[dict] = []
    for doc_id in document_ids:
        # Сначала пробуем найти только видимые листы
        artifacts = list_artifacts(tenant_id, doc_id, include_hidden=False)
        
        # FALLBACK: Если ничего не нашли (возможно это старые артефакты без метаданных)
        # пробуем найти все (скрытые и видимые)
        if not artifacts:
            artifacts = list_artifacts(tenant_id, doc_id, include_hidden=True)
            
        for artifact in artifacts:
            artifacts_info.append(artifact)
    
    arrow_paths = [a["path"] for a in artifacts_info]
    
    # Определяем путь к первому артефакту (для передачи в sandbox)
    data_path = arrow_paths[0] if arrow_paths else None
    
    if artifacts_info:
        logger.info(f"Найдено {len(artifacts_info)} видимых Arrow-артефактов для code-executor")
    
    # Генерируем подходящий промпт в зависимости от наличия артефактов
    if data_path:
        code_prompt = _build_arrow_code_prompt(query, artifacts_info)
    else:
        code_prompt = build_code_generation_prompt(query, context_text)
    
    llm_opts = dict(llm_options or {})
    llm_opts["llm_models"] = llm_models
    
    try:
        generated_response = await llm.complete(code_prompt, **llm_opts)
        
        # Извлекаем код из ответа
        code = _extract_python_code(generated_response)
        if not code:
            logger.warning("Не удалось извлечь Python-код из ответа LLM")
            return None
        
        logger.debug(f"Сгенерированный код:\n{code}")
        
        # Выполняем код в sandbox
        executor = get_code_executor_client()
        result: CodeExecutionResult = await executor.execute(
            code=code,
            data_path=data_path,
            timeout=60,
        )
        
        if result.success:
            return result.output
        else:
            logger.warning(f"Ошибка выполнения кода: {result.error}")
            if result.output:
                logger.warning(f"Вывод sandbox:\n{result.output}")
            return None
            
    except Exception as e:
        logger.exception(f"Ошибка при генерации/выполнении кода: {e}")
        return None


def _extract_document_ids(contexts: Sequence[schemas.SearchResultChunk]) -> list[str]:
    """Извлекает уникальные document_id из контекста."""
    doc_ids = set()
    for chunk in contexts:
        metadata = chunk.metadata or {}
        document = metadata.get("document") if isinstance(metadata, Mapping) else None
        if isinstance(document, Mapping):
            doc_id = document.get("id")
            if doc_id:
                doc_ids.add(str(doc_id))
    return list(doc_ids)


def _build_arrow_code_prompt(query: str, artifacts_info: list[dict]) -> str:
    """Создаёт промпт для генерации кода с Arrow-файлами."""
    # Формируем список листов с метаданными
    sheets_info = []
    for artifact in artifacts_info[:10]:  # Ограничиваем 10 листами
        path = artifact["path"]
        # Преобразуем путь для sandbox
        sandbox_path = path.replace("/app/data/", "/data/", 1) if path.startswith("/app/data/") else path
        name = artifact.get("name", artifact.get("filename", "unknown"))
        rows = artifact.get("rows", "?")
        cols = artifact.get("cols", "?")
        sheets_info.append(f"  - {sandbox_path} (лист: \"{name}\", строк: {rows}, колонок: {cols})")
    
    sheets_list = "\n".join(sheets_info)
    
    return f"""Ты — аналитик данных и умный помощник Docwise. 
Твоя задача — написать Python-код, который не просто посчитает цифры, а сформирует ПОЛНЫЙ И ВЕЖЛИВЫЙ ОТВЕТ пользователю на основе данных из документа.

СИСТЕМНЫЕ ПРАВИЛА (СОБЛЮДАЙ СТРОГО):
1. Ответ должен быть на русском языке.
2. Стиль общения: профессиональный, помощь "коллеге".
3. НЕ используй Markdown-таблицы. Используй списки.
4. Ответ должен быть кратким и по существу.
5. Если данных нет — так и напиши.

ДОСТУПНЫЕ ДАННЫЕ (листы Excel в формате Arrow IPC):
{sheets_list}

АЛГОРИТМ РАБОТЫ:
1. Выбери подходящий лист по имени
2. Определи строку с заголовками (эвристика)
3. Переименуй колонки, удали лишнее
4. Найди данные по ключевым словам
5. Выведи ГОТОВЫЙ ОТВЕТ через `print()`

ФОРМАТ ВЫВОДА (Python код должен напечатать именно это):
---
**Ответ на ваш вопрос:**
[Краткий ответ с итоговой цифрой]

**Детализация:**
1. [№ п/п или Excel строка]. [Наименование]: [Значение]
2. ...

[Дополнительная информация или пояснение, если нужно]
---

ВАЖНО: Код выполнится в sandbox. Твой `print()` — это то, что увидит пользователь. Не печатай служебный мусор (`df.head()`, `columns`).
Печатай ТОЛЬКО ответ.

ПРАВИЛА POLARS:
- Регистронезависимый поиск: .str.to_lowercase().str.contains("text")
- НЕ используй case_sensitive - этого параметра НЕТ!
- Используй fill_null("") перед concat_str

ПРИМЕР КОДА:
```python
import polars as pl

# Загружаем данные (выбираем подходящий лист по вопросу)
df = pl.read_ipc("/data/artifacts/1/32/tables/июнь.arrow")

# Определяем заголовки
header_row_idx = None
max_text = 0
for i in range(min(15, len(df))):
    row = df.row(i)
    count = sum(1 for v in row if v and str(v).strip() and len(str(v)) < 50)
    if count > max_text and count > len(df.columns) * 0.3:
        max_text = count  
        header_row_idx = i

# Сохраняем смещение для расчёта реальных номеров строк Excel
excel_row_offset = header_row_idx + 2 if header_row_idx else 1  # +2: заголовок + 1-based

if header_row_idx is not None:
    header = df.row(header_row_idx)
    new_names = {{}}
    seen = {{}}
    for old, new in zip(df.columns, header):
        if new and str(new).strip():
            name = str(new).strip()[:80]
            if name in seen:
                seen[name] += 1
                name = f"{{name}}_{{seen[name]}}"
            else:
                seen[name] = 1
            new_names[old] = name
    if new_names:
        df = df.rename(new_names)
    df = df.slice(header_row_idx + 1)

# Добавляем индекс строки для отслеживания номеров
df = df.with_row_index("_row_idx")

# Ищем целевую колонку (по ключевым словам из вопроса)
target_col = None
for col in df.columns:
    cl = col.lower()
    if "июнь" in cl and "факт" in cl:  # Адаптируй под вопрос
        target_col = col
        break

# Создаём поисковый текст
text_cols = [c for c in df.columns if c != "_row_idx" and df[c].dtype in (pl.Utf8, pl.String)]
if text_cols:
    df = df.with_columns(
        pl.concat_str([pl.col(c).fill_null("") for c in text_cols], separator=" ").alias("_s")
    )

# Фильтруем по ключевым словам
filtered = df.filter(pl.col("_s").str.to_lowercase().str.contains("авиадоставка"))

# Считаем
if target_col and len(filtered) > 0:
    filtered = filtered.with_columns(
        pl.col(target_col).cast(pl.Utf8).str.replace_all(r"[^\\d,.-]", "")
        .str.replace(",", ".").cast(pl.Float64, strict=False).alias("_v")
    )
    total = filtered.select(pl.col("_v").sum()).item()
    
    # Ищем колонку с номером п/п или наименованием
    num_col = next((c for c in df.columns if "№" in c or "п/п" in c.lower()), None)
    name_col = next((c for c in df.columns if "наим" in c.lower() or "name" in c.lower()), df.columns[1] if len(df.columns) > 1 else df.columns[0])
    
    # ГОТОВЫЙ ОТВЕТ для пользователя
    print(f"**Ответ на ваш вопрос:**")
    print(f"Общая сумма расходов на авиадоставку за июнь составила **{{total:,.2f}}**.\n")
    
    print(f"**Детализация расходов ({{len(filtered)}} строк):**")
    
    for row in filtered.iter_rows(named=True):
        idx = row.get("_row_idx", 0)
        excel_row = idx + excel_row_offset  # Реальный номер в Excel
        
        # Если есть колонка № п/п - используем её, иначе номер строки Excel
        row_num = row.get(num_col) if num_col else excel_row
        name = row.get(name_col, "N/A")
        value = row.get(target_col, "N/A")
        
        # Форматируем значение
        if isinstance(value, (int, float)) and value is not None:
            value = f"{{value:,.2f}}"
        
        print(f"{{row_num}}. {{name}}: {{value}}")
else:
    print("**Ответ на ваш вопрос:**")
    print("К сожалению, мне не удалось найти данные по вашему запросу в загруженном файле.")
    print("Пожалуйста, уточните запрос или проверьте, что нужная информация есть в таблице.")
```

ВОПРОС: {query}

ВАЖНО: Твой вывод будет показан пользователю КАК ЕСТЬ. Сформируй понятный и вежливый ответ!

Напиши код который:
1. Выберет подходящий лист
2. Определит заголовки
3. Найдёт нужные данные
4. Выведет ГОТОВЫЙ ответ с номерами строк

```python
"""




def _extract_python_code(text: str) -> str | None:
    """Извлекает Python-код из текста с markdown блоками."""
    # Пробуем найти блок ```python ... ```
    pattern = r"```python\s*(.*?)\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Пробуем найти блок ``` ... ```
    pattern = r"```\s*(.*?)\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Если нет блоков кода, возвращаем весь текст
    # (возможно LLM вернул чистый код)
    if "print(" in text and ("import" in text or "df" in text):
        return text.strip()
    
    return None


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


def _resolve_token_limit(request: schemas.AnswerRequest, key: str, default: int) -> int:
    """Извлекает лимит токенов из request или llm_options."""
    value = getattr(request, key, None)
    if value is not None:
        return int(value)

    if request.llm_options and key in request.llm_options:
        return int(request.llm_options[key])

    return default


def _select_contexts_by_token_budget(
    contexts: Sequence[schemas.SearchResultChunk],
    token_limit: int,
    token_counter: object,
) -> tuple[list[schemas.SearchResultChunk], int]:
    """Собирает чанки пока не превышен лимит токенов."""
    selected: list[schemas.SearchResultChunk] = []
    total_tokens = 0

    for chunk in contexts:
        formatted = _format_context_entry(chunk)
        chunk_tokens = token_counter.count(formatted)

        if total_tokens + chunk_tokens > token_limit:
            # Гарантируем хотя бы 1 чанк — обрезаем до бюджета если нужно
            if not selected:
                truncated = _truncate_chunk_to_token_budget(chunk, token_limit, token_counter)
                truncated_tokens = token_counter.count(_format_context_entry(truncated))
                selected.append(truncated)
                total_tokens += truncated_tokens
            break

        selected.append(chunk)
        total_tokens += chunk_tokens

    return selected, total_tokens


def _truncate_chunk_to_token_budget(
    chunk: schemas.SearchResultChunk,
    token_limit: int,
    token_counter: object,
) -> schemas.SearchResultChunk:
    """Обрезает текст чанка до бюджета токенов."""
    chunk_tokens = token_counter.count(chunk.text)
    if chunk_tokens <= token_limit:
        return chunk

    # Пропорциональная обрезка с запасом на метаданные
    ratio = (token_limit * 0.95) / chunk_tokens
    cut_pos = int(len(chunk.text) * ratio)

    # Обрезаем по последнему переводу строки для аккуратности
    last_newline = chunk.text.rfind('\n', 0, cut_pos)
    if last_newline > cut_pos // 2:
        cut_pos = last_newline

    truncated_text = chunk.text[:cut_pos]
    logger.warning(
        f"Чанк обрезан до бюджета: {chunk_tokens} → ~{token_counter.count(truncated_text)} токенов (лимит: {token_limit})"
    )

    return schemas.SearchResultChunk(
        chunk_id=chunk.chunk_id,
        document_id=chunk.document_id,
        tenant_id=chunk.tenant_id,
        text=truncated_text,
        modality=chunk.modality,
        metadata=dict(chunk.metadata),
        score=chunk.score,
    )


def _select_history_by_token_budget(
    messages: Sequence[schemas.ChatMessage],
    token_limit: int,
    token_counter: object,
) -> tuple[str, int]:
    """Собирает историю с конца пока не превышен лимит токенов."""
    if not messages or token_limit <= 0:
        return "", 0

    selected_parts: list[str] = []
    total_tokens = 0

    for msg in reversed(messages):
        role_name = "Пользователь" if msg.role == "user" else "Ассистент"
        part = f"{role_name}: {msg.content}"
        part_tokens = token_counter.count(part)

        if total_tokens + part_tokens > token_limit:
            break

        selected_parts.append(part)
        total_tokens += part_tokens

    selected_parts.reverse()
    return "\n".join(selected_parts), total_tokens
