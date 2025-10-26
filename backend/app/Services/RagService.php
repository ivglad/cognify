<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Exception;

class RagService
{
    private string $ragUrl;
    private int $timeout;

    public function __construct()
    {
        $this->ragUrl = config('services.rag.url', 'http://rag-api:8000');
        $this->timeout = config('services.rag.timeout', 60);
    }

    public function answer(
        string $query,
        string $tenantId,
        ?int $contextLimit = null,
        array $answerOptions = []
    ): ?array {
        try {
            $payload = [
                'tenant_id' => "2",
                'query' => $query,
            ];

            if ($contextLimit !== null) {
                $payload['context_limit'] = $contextLimit;
            }

            if (!empty($answerOptions)) {
                $payload['answer_options'] = $answerOptions;
            }

            $response = Http::timeout($this->timeout)
                ->post("{$this->ragUrl}/answer", $payload);

            if (!$response->successful()) {
                Log::error('RAG API answer request failed', [
                    'status' => $response->status(),
                    'response' => $response->body(),
                ]);
                return null;
            }

            return $response->json();

        } catch (Exception $e) {
            Log::error('RAG API answer error: ' . $e->getMessage());
            return null;
        }
    }
}
