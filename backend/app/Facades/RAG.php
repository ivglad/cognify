<?php

namespace App\Facades;

use Illuminate\Support\Facades\Facade;

/**
 * @method static void publish(Document $document)
 * @method static void republish(Document $document)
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