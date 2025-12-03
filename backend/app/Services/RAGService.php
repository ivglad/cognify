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

    /**
     * TODO: Временный вариант, заменить на async - answer
     */
    public function answerSync(string $query, string $tenantId = 'default', ?int $contextLimit = null): ?array
    {
        $url = config('services.rag.url') . '/answer';
        $timeout = config('services.rag.timeout', 60);

        $payload = [
            'tenant_id' => $tenantId,
            'query' => $query,
        ];

        if ($contextLimit !== null) {
            $payload['context_limit'] = $contextLimit;
        }

        try {
            $response = Http::timeout($timeout)->post($url, $payload);

            if (!$response->successful()) {
                Log::error('RAG API answer failed', [
                    'status' => $response->status(),
                    'body' => $response->body(),
                ]);
                return null;
            }

            return $response->json();
        } catch (Exception $e) {
            Log::error('RAG API error: ' . $e->getMessage());
            return null;
        }
    }
}