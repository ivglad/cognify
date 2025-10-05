<?php

namespace App\Jobs;

use App\Models\Document;
use App\Services\DedocService;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Http\UploadedFile;
use Illuminate\Queue\InteractsWithQueue;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Facades\Log;
use Throwable;

class ProcessDocumentJob implements ShouldQueue
{
    use Queueable, InteractsWithQueue, SerializesModels;

    public int $tries = 3;
    public int $timeout = 600;

    public function __construct(
        public Document $document,
        public string $filePath,
        public string $originalName,
        public array $parameters = []
    ) {
        $this->onQueue('documents');
    }

    public function handle(DedocService $dedocService): void
    {
        try {
            $this->document->update(['processing_status' => 'processing']);

            Log::info("Обработка документа ID: {$this->document->id}, файл: {$this->filePath}");

            // Проверяем существование файла
            if (!file_exists($this->filePath)) {
                throw new \RuntimeException("Файл не найден: {$this->filePath}");
            }

            // Создаем UploadedFile из сохраненного файла
            $uploadedFile = new UploadedFile(
                $this->filePath,
                $this->originalName,
                null,
                null,
                true
            );

            // Используем существующую логику DedocService
            $result = $dedocService->parse($uploadedFile, $this->parameters);

            $this->document->update([
                'processing_status' => 'completed',
                'parsed_content' => $result,
                'processed_at' => now()
            ]);

            Log::info("Документ ID: {$this->document->id} успешно обработан");

        } catch (Throwable $e) {
            Log::error("Ошибка обработки документа ID: {$this->document->id}: {$e->getMessage()}");
            
            $this->document->update([
                'processing_status' => 'failed',
                'processing_error' => $e->getMessage(),
                'processed_at' => now()
            ]);

            throw $e;
        }
    }

    public function failed(Throwable $exception): void
    {
        $this->document->update([
            'processing_status' => 'failed',
            'processing_error' => $exception->getMessage(),
            'processed_at' => now()
        ]);
    }
}
