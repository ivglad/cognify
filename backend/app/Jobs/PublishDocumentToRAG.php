<?php

namespace App\Jobs;

use App\Models\Document;
use App\Enums\DocumentStatus;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use DateTimeInterface;
use Exception;
use InvalidArgumentException;
use Throwable;

class PublishDocumentToRAG implements ShouldQueue
{
    use Queueable;

    /**
     * Количество попыток выполнения задания.
     */
    public $tries = 0;

    /**
     * Удаляет job, если связанная модель была удалена.
     */
    public $deleteWhenMissingModels = true;

    /**
     * Максимальное время выполнения задания в секундах.
     */
    public $timeout;

    /**
     * Максимальное количество исключений, которые можно проигнорировать
     * перед тем как пометить задание неудачным.
     */
    public $maxExceptions = 3;

    public function __construct(
        private Document $document
    ) {
        $this->timeout = (int) config('services.rag.job_timeout', 7200);
    }

    /**
     * Стратегия повторных попыток (exponential backoff).
     * [2, 5, 10, 20, 30, 30...] секунд.
     */
    public function backoff(): array
    {
        return [2, 5, 10, 20, 30];
    }

    public function retryUntil(): DateTimeInterface
    {
        return now()->addSeconds((int) config('services.rag.job_timeout', 7200));
    }

    public function handle(): void
    {
        try {
            // 1. Если job_id еще нет — отправляем на RAG (Ingest)
            if (!$this->document->rag_job_id) {
                $this->ingest();
                // Проверка статуса через паузу
                $this->release(2);
                return;
            }

            // 2. Если job_id есть — проверяем статус
            $this->check();

        } catch (Exception $e) {
            Log::warning("RAG job warning for doc {$this->document->id}: " . $e->getMessage());

            // При ошибке выбрасываем исключение
            throw $e;
        }
    }

    private function ingest(): void
    {
        $media = $this->document->getFirstMedia('documents');
        if (!$media) {
            $this->fail(new Exception("Медиафайл не найден"));
            return;
        }

        $this->document->update(['rag_status' => DocumentStatus::QUEUED]);

        // Путь соответствует TenantPathGenerator: {tenant_id}/{collection}/{media_id}/
        $tenantId = $this->document->getTenantIdForRag();
        $sharedPath = config('services.rag.shared_path');
        $filePath = "{$sharedPath}/{$tenantId}/documents/{$media->id}/{$media->file_name}";
        $url = config('services.rag.url').'/ingest';

        // Формируем метаданные с информацией об оригинальном названии документа
        // $media->name содержит оригинальное имя файла (без расширения) в Spatie Media Library
        $extension = pathinfo($media->file_name, PATHINFO_EXTENSION);
        $originalFilename = $extension ? "{$media->name}.{$extension}" : $media->name;
        $metadata = [
            'original_filename' => $originalFilename,
            'original_basename' => $media->name,
        ];
        // Пользовательское название файла из формы
        if (!empty($this->document->name)) {
            $metadata['user_filename'] = $this->document->name;
        }

        // tenant_id берём из документа (строка), согласно multi-tenant плану
        $http = Http::timeout(60);
        $apiKey = config('services.rag.api_key');
        if ($apiKey) {
            $http = $http->withHeaders(['X-API-Key' => $apiKey]);
        }
        
        $res = $http->post($url, [
            'tenant_id'   => $this->document->getTenantIdForRag(),
            'document_id' => (string)$this->document->id,
            'uri'         => $filePath,
            'metadata'    => $metadata,
        ]);

        if (!$res->successful()) {
            throw new Exception("RAG Ingest Error: " . $res->body());
        }

        $data = $res->json();
        Log::info("RAG ingest success", ['doc_id' => $this->document->id, 'data' => $data]);

        $jobId = $data['job_id'] ?? null;
        if (!$jobId) {
            throw new Exception("RAG не вернул job_id");
        }

        $this->document->update(['rag_job_id' => $jobId]);
    }

    private function check(): void
    {
        $jobId = $this->document->rag_job_id;
        $url = config('services.rag.url')."/jobs/{$jobId}";

        $http = Http::timeout(30);
        $apiKey = config('services.rag.api_key');
        if ($apiKey) {
            $http = $http->withHeaders(['X-API-Key' => $apiKey]);
        }
        
        $res = $http->get($url);

        if (!$res->successful()) {
            if ($res->status() === 404) {
                 $this->fail(new Exception("RAG Job ID {$jobId} не найден (404)"));
                 return;
            }
            throw new Exception("RAG Check Error: " . $res->body());
        }

        $data = $res->json();
        $statusStr = $data['status'] ?? null;

        // Мапим статус RAG на наш Enum с поддержкой legacy-статусов (completed/failed)
        try {
            $status = DocumentStatus::fromString(is_string($statusStr) ? $statusStr : null);
        } catch (InvalidArgumentException) {
            Log::warning("Неизвестный статус RAG: {$statusStr}", ['doc_id' => $this->document->id]);
            $this->release(10);
            return;
        }

        Log::info("RAG check status", [
            'doc' => $this->document->id,
            'job' => $jobId,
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
            $error = $data['error'] ?? 'Unknown RAG error';
            $this->document->update([
                'rag_status' => DocumentStatus::ERROR,
                'rag_error'  => $error
            ]);
            $this->fail(new Exception("RAG processing failed: {$error}"));
            return;
        }

        if ($status->isProcessing()) {
            $this->document->update(['rag_status' => $status]);
        }

        // Если все еще Processing или Queued — возвращаем в очередь с задержкой
        if ($status->isProcessing() || $status === DocumentStatus::QUEUED) {
             $this->release(5);
             return;
        }

        $this->release(10);
    }

    public function failed(?Throwable $exception): void
    {
        if ($this->document->rag_status !== DocumentStatus::ERROR) {
            $this->document->update([
                'rag_status' => DocumentStatus::ERROR,
                'rag_error' => $exception?->getMessage() ?? 'Job failed',
            ]);
        }

        Log::error("RAG Job failed final for doc {$this->document->id}: " . $exception?->getMessage());
    }
}
