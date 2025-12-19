<?php

namespace App\Services;

use App\Models\Document;
use App\Enums\DocumentStatus;
use App\Jobs\GenerateAnswerInRAG;
use App\Jobs\PublishDocumentToRAG;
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

    public function answer(string $query, string $tenantId = 'default', ?int $contextLimit = null): void
    {
        GenerateAnswerInRAG::dispatch($query, $tenantId, $contextLimit);
    }

    public function delete(Document $document): bool
    {
        if (!$document->rag_document_id) return true;

        $payload = [
            'tenant_id' => $document->getTenantIdForRag(),
            'document_ids' => [$document->rag_document_id],
        ];

        $this->call('delete', 'documents', $payload);

        return false;
    }

    public function getCurrentTenantId(): string
    {
        if (auth()->check() && auth()->user()->tenant_id) {
            return (string) auth()->user()->tenant_id;
        }

        return 'default';
    }


    /**
     * TODO: Временный вариант, заменить на async - answer
     */
    public function answerSync(string $query, string $tenantId = 'default', ?int $contextLimit = null, array $documentIds = []): ?array
    {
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

        $response = $this->call('post', 'answer', $payload);

        return $response?->successful() ? $response->json() : null;
    }


    private function call(string $method, string $endpoint, array $payload = [])
    {
        $url = rtrim(config('services.rag.url'), '/') . '/' . ltrim($endpoint, '/');
        $timeout = config('services.rag.timeout', 60);

        try {
            $response = Http::timeout($timeout)->{$method}($url, $payload);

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