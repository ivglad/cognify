<?php

namespace App\Services;

use App\Models\Document;
use App\Enums\DocumentStatus;
use App\Jobs\GenerateAnswerInRAG;
use App\Jobs\PublishDocumentToRAG;


class RAGService
{
    public function publish(Document $document): void
    {
        PublishDocumentToRAG::dispatch($document);
    }

    public function republish(Document $document): void
    {
        $document->update(['rag_status' => DocumentStatus::QUEUED]);
        $this->publish($document);
    }

    public function answer(string $query, string $tenantId = '1', ?int $contextLimit = null): void
    {
        GenerateAnswerInRAG::dispatch($query, $tenantId, $contextLimit);
    }
}