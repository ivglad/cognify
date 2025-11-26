<?php

namespace App\Jobs;

use App\Models\Document;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Redis;
use Illuminate\Support\Str;

class PublishDocumentToRag implements ShouldQueue
{
    use Queueable;

    public $tries = 3;
    public $backoff = 1;

    public function __construct(private Document $document) {}

    public function handle(): void
    {
        $media = $this->document->getFirstMedia('documents');
        
        if (!$media) {
            throw new Exception("Media file not found for document #{$this->document->id}");
        }

        $jobId = Str::uuid()->toString();
        
        Redis::xadd('ingest:documents', '*', [
            'job_id' => $jobId,
            'attempt' => '0',
        ]);
        
        $this->document->update([
            'rag_job_id' => $jobId,
            'rag_status' => 'uploaded',
        ]);
    }
}