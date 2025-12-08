<?php

namespace App\Observers;

use App\Models\Document;
use App\Facades\RAG;
use Filament\Notifications\Notification;
use Illuminate\Support\Facades\Log;

class DocumentObserver
{
    /**
     * Handle the Document "created" event.
     */
    public function created(Document $document): void
    {
        RAG::publish($document);
        
        Notification::make()
            ->info()
            ->body('Документ отправлен на обработку')
            ->send();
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
