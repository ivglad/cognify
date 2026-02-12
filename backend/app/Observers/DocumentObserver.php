<?php

namespace App\Observers;

use App\Models\Document;
use App\Facades\RAG;
use Illuminate\Support\Facades\Log;

class DocumentObserver
{
    /**
     * Handle the Document "created" event.
     */
    public function created(Document $document): void
    {
        RAG::publish($document);

        Log::info('Документ отправлен на обработку RAG', [
            'document_id' => $document->id,
            'tenant_id' => $document->tenant_id,
        ]);
    }


    /**
     * Handle the Document "updated" event.
     */
    public function updated(Document $document): void
    {
        //
    }

    /**
     * Handle the Document "deleted" event.
     */
    public function deleted(Document $document): void
    {
        RAG::delete($document);
    }

    /**
     * Handle the Document "restored" event.
     */
    public function restored(Document $document): void
    {
        //
    }

    /**
     * Handle the Document "force deleted" event.
     */
    public function forceDeleted(Document $document): void
    {
        //
    }
}
