<?php

namespace App\Services;

use App\Jobs\PublishDocumentToRAG;
use App\Models\Document;

class RAGService
{
    public function publish(Document $document): void
    {
        PublishDocumentToRAG::dispatch($document);
    }

    public function republish(Document $document): void
    {
        $document->update(['rag_status' => null]);
        $this->publish($document);
    }
}