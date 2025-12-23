<?php

namespace App\Support;

final class AiUsage
{
    // Имена AI сервисов для унификации аналитики
    public const SERVICE_RAG_LLM = 'rag_llm';
    public const SERVICE_YANDEX_LLM = 'yandex_llm';
    public const SERVICE_YANDEX_STT = 'yandex_speechkit_stt';

    // Операции AI сервисов
    public const OPERATION_ANSWER = 'answer';
    public const OPERATION_COMPLETION = 'completion';
    public const OPERATION_TRANSCRIBE = 'transcribe';

    private function __construct() {}
}
