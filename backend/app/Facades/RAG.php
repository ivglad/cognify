<?php

namespace App\Facades;

use Illuminate\Support\Facades\Facade;

/**
 * @method static void publish(Document $document)
 * @method static void republish(Document $document)
 * @method static array getJobsBatchStatus(array $jobIds)
 * @method static bool delete(Document $document)
 * @method static void answer(string $query, ?string $tenantId = null, ?int $contextLimit = null, ?int $userId = null, array $llmModels = [])
 * @method static ?array answerSync(string $query, ?string $tenantId = null, ?int $contextLimit = null, array $documentIds = [], array $messages = [], array $llmModels = [])
 * @method static string getCurrentTenantId()
 *
 * @see \App\Services\RAGService
 */
class RAG extends Facade
{
    protected static function getFacadeAccessor(): string
    {
        return 'rag.service';
    }
}