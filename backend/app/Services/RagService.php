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
        array $answerOptions = [],
        array $messages = []
    ): ?array {
        try {
            $payload = [
                'tenant_id' => '1',
                'query' => $query,
            ];

            if (!empty($messages)) {
                $payload['messages'] = $messages;
            }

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

    public function uploadDocument(
        string $tenantId,
        $file,
        array $metadata = []
    ): ?array {
        try {
            $multipart = [
                [
                    'name' => 'tenant_id',
                    'contents' => $tenantId
                ],
                [
                    'name' => 'files',
                    'contents' => fopen($file->getRealPath(), 'r'),
                    'filename' => $file->getClientOriginalName()
                ]
            ];

            if (!empty($metadata)) {
                $multipart[] = [
                    'name' => 'metadata',
                    'contents' => json_encode($metadata)
                ];
            }

            $response = Http::timeout($this->timeout)
                ->asMultipart()
                ->post("{$this->ragUrl}/upload", $multipart);

            if (!$response->successful()) {
                Log::error('RAG API upload request failed', [
                    'status' => $response->status(),
                    'response' => $response->body(),
                ]);
                return null;
            }

            return $response->json();

        } catch (Exception $e) {
            Log::error('RAG API upload error: ' . $e->getMessage());
            return null;
        }
    }

    public function getJobStatus(string $jobId): ?array
    {
        try {
            $response = Http::timeout(10)
                ->get("{$this->ragUrl}/jobs/{$jobId}");

            if (!$response->successful()) {
                return null;
            }

            return $response->json();

        } catch (Exception $e) {
            Log::error('RAG API job status error: ' . $e->getMessage());
            return null;
        }
    }

    public function searchDocuments(
        string $tenantId,
        string $query,
        ?int $contextLimit = null
    ): ?array {
        try {
            $payload = [
                'tenant_id' => '1',
                'query' => $query,
            ];

            if ($contextLimit !== null) {
                $payload['context_limit'] = $contextLimit;
            }

            $response = Http::timeout($this->timeout)
                ->post("{$this->ragUrl}/search", $payload);

            if (!$response->successful()) {
                Log::error('RAG API search request failed', [
                    'status' => $response->status(),
                    'response' => $response->body(),
                ]);
                return null;
            }

            return $response->json();

        } catch (Exception $e) {
                    Log::error('RAG API search error: ' . $e->getMessage());
                    return null;
            }
    }
}