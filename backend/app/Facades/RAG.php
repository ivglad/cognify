<?php

namespace App\Facades;

use Illuminate\Support\Facades\Facade;

/**
 * @method static void publish(Document $document)
 * @method static void republish(Document $document)
 * @method static void answer(string $query, string $tenantId = '1', ?int $contextLimit = null)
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