<?php

namespace App\Services;

use App\Models\Document;
use App\Enums\DocumentStatus;
use App\Jobs\GenerateAnswerInRAG;
use App\Jobs\PublishDocumentToRAG;
use App\Services\LlmSettingsService;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Exception;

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

    public function getJobsBatchStatus(array $jobIds): array
    {
        $jobIds = array_values(array_unique(array_filter(array_map(static fn ($id) => (string) $id, $jobIds))));
        if (empty($jobIds)) {
            return [];
        }

        $response = $this->call('post', 'jobs/batch', [
            'job_ids' => $jobIds,
        ]);

        if (!$response?->successful()) {
            return [];
        }

        $statuses = $response->json('statuses');
        if (!is_array($statuses)) {
            return [];
        }

        $result = [];
        foreach ($statuses as $status) {
            if (!is_array($status)) {
                continue;
            }

            $jobId = $status['job_id'] ?? null;
            if (!is_string($jobId) || $jobId === '') {
                continue;
            }

            $result[$jobId] = $status;
        }

        return $result;
    }

    /**
     * Асинхронная генерация ответа через очередь.
     * Если tenant_id не передан, берётся из текущего auth-контекста.
     */
    public function answer(
        string $query,
        ?string $tenantId = null,
        ?int $contextLimit = null,
        ?int $userId = null,
        array $llmModels = []
    ): void
    {
        $tenantId = $tenantId ?? $this->getCurrentTenantId();
        $userId = $userId ?? auth()->id();
        $llmOptions = app(LlmSettingsService::class)->getDefaultModelOption();

        if (empty($llmModels)) {
            $llmModels = app(LlmSettingsService::class)->getActiveModels();
        }

        GenerateAnswerInRAG::dispatch($query, $tenantId, $contextLimit, $userId, $llmModels, $llmOptions);
    }

    /**
     * Удаляет документ из RAG-системы.
     * 
     * Удаляет все связанные данные: чанки из векторной БД, ключи Redis
     * и файлы на диске. Вызывается для ЛЮБОГО документа независимо от
     * статуса индексации (в т.ч. для документов с ошибками).
     * 
     * @param Document $document Документ для удаления
     * @return bool Всегда true (удаление инициировано)
     */
    public function delete(Document $document): bool
    {
        // Используем ID документа Laravel, так как именно он передаётся
        // в RAG при создании через ingest endpoint (не rag_document_id)
        $payload = [
            'tenant_id' => $document->getTenantIdForRag(),
            'document_ids' => [(string) $document->id],
        ];

        $this->call('delete', 'documents', $payload);

        return true;
    }

    public function getCurrentTenantId(): string
    {
        if (auth()->check() && auth()->user()->tenant_id) {
            return (string) auth()->user()->tenant_id;
        }

        return 'default';
    }


    /**
     * Синхронная генерация ответа (блокирующий вызов).
     * Если tenant_id не передан, берётся из текущего auth-контекста.
     */
    public function answerSync(
        string $query, 
        ?string $tenantId = null, 
        ?int $contextLimit = null, 
        array $documentIds = [],
        array $messages = [],
        array $llmModels = []
    ): ?array
    {
        $tenantId = $tenantId ?? $this->getCurrentTenantId();
        $llmOptions = app(LlmSettingsService::class)->getDefaultModelOption();

        if (empty($llmModels)) {
            $llmModels = app(LlmSettingsService::class)->getActiveModels();
        }
        
        $payload = [
            'tenant_id' => $tenantId,
            'query' => $query,
        ];

        if ($contextLimit) {
            $payload['context_limit'] = $contextLimit;
        }

        if (!empty($documentIds)) {
            $payload['document_ids'] = array_map('strval', $documentIds);
        }

        if (!empty($messages)) {
            $payload['messages'] = $messages;
        }

        if (!empty($llmModels)) {
            $payload['llm_models'] = array_values($llmModels);
        }

        if (!empty($llmOptions)) {
            $payload['llm_options'] = $llmOptions;
            
            // Пробрасываем лимиты на верхний уровень для совместимости со схемой AnswerRequest
            if (isset($llmOptions['context_token_limit'])) {
                $payload['context_token_limit'] = $llmOptions['context_token_limit'];
            }
            if (isset($llmOptions['history_token_limit'])) {
                $payload['history_token_limit'] = $llmOptions['history_token_limit'];
            }
        }

        $response = $this->call('post', 'answer', $payload);

        return $response?->successful() ? $response->json() : null;
    }


    private function call(string $method, string $endpoint, array $payload = [])
    {
        $url = rtrim(config('services.rag.url'), '/') . '/' . ltrim($endpoint, '/');
        $timeout = config('services.rag.timeout', 60);
        $apiKey = config('services.rag.api_key');

        try {
            $http = Http::timeout($timeout);
            
            // S2S аутентификация через API key
            if ($apiKey) {
                $http = $http->withHeaders(['X-API-Key' => $apiKey]);
            }
            
            $response = $http->{$method}($url, $payload);

            if (!$response->successful() && $response->status() !== 204) {
                Log::error("RAG API {$method} failed", [
                    'url' => $url,
                    'status' => $response->status(),
                    'body' => $response->body(),
                ]);
            }

            return $response;
        } catch (Exception $e) {
            Log::error("RAG API {$method} error: " . $e->getMessage(), [
                'url' => $url,
            ]);
            return null;
        }
    }

}