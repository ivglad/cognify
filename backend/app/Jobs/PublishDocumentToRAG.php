<?php

namespace App\Jobs;

use App\Models\Document;
use App\Enums\DocumentStatus;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Exception;

class PublishDocumentToRAG implements ShouldQueue
{
    use Queueable;

    public $tries = 100;
    public $timeout = 300;

    public function __construct(
        private Document $document,
        private bool $isFirstAttempt = true,
        private ?string $ragJobId = null
    ) {}

    public function handle(): void
    {
        try {
            $this->isFirstAttempt ? $this->ingest() : $this->check();
        } catch (Exception $e) {
            $this->release(10);
        }
    }

    private function ingest(): void
    {
        $media = $this->document->getFirstMedia('documents');
        if (!$media) throw new Exception("Media file not found");

        $this->document->update(['rag_status' => DocumentStatus::QUEUED]);

        $sharedPath = config('services.rag.shared_path');
        $filePath = "{$sharedPath}/{$this->document->id}/{$media->file_name}";
        $url = config('services.rag.url').'/ingest';

        $res = Http::timeout(60)->post($url, [
            'tenant_id'   => config('services.rag.tenant_id', 'default'),
            'document_id' => (string)$this->document->id,
            'uri'         => $filePath
        ]);

        if (!$res->successful()) throw new Exception($res->body());

        $data = $res->json();
        Log::info("RAG ingest", $data);

        $jobId = $data['job_id'] ?? null;
        $this->document->update(['rag_job_id' => $jobId]);

        self::dispatch($this->document, false, $jobId)->delay(5);
    }

    private function check(): void
    {
        if (!$this->ragJobId) throw new Exception("No job ID");

        $url = config('services.rag.url')."/jobs/{$this->ragJobId}";
        $res = Http::timeout(30)->get($url);

        if (!$res->successful()) throw new Exception($res->body());

        $data = $res->json();
        $status = DocumentStatus::fromString($data['status'] ?? null);

        Log::info("RAG status", [
            'doc' => $this->document->id,
            'job' => $this->ragJobId,
            'status' => $status->value
        ]);

        if ($status->isSuccess()) {
            $this->document->update([
                'rag_status'      => DocumentStatus::INDEXED,
                'rag_document_id' => $data['document_id'] ?? $this->document->id,
                'rag_indexed_at'  => now()
            ]);
            return;
        }

        if ($status->isError()) {
            $error = $data['error'] ?? 'Unknown error';
            $this->document->update([
                'rag_status' => DocumentStatus::ERROR,
                'rag_error'  => $error
            ]);
            throw new Exception($error);
        }

        if ($status->isProcessing()) {
            self::dispatch($this->document, false, $this->ragJobId)->delay(10);
            return;
        }

        throw new Exception("Unsupported DocumentStatus: ".$status->value);
    }

    public function failed(Exception $e): void
    {
        if ($this->document->rag_status !== DocumentStatus::ERROR) {
            $this->document->update([
                'rag_status' => DocumentStatus::ERROR,
                'rag_error' => $e->getMessage(),
            ]);
        }

        Log::error("RAG failed for doc {$this->document->id}: ".$e->getMessage());
    }
}
