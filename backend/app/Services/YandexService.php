<?php

namespace App\Services;

use App\Support\AiUsage;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Exception;

class YandexService
{
    private string $apiKey;
    private string $folderId;
    private string $url;
    private string $speechKitUrl;
    private int $speechKitTimeout;

    public function __construct(
        private AiUsageService $aiUsageService,
    ) {
        $this->apiKey = config('services.yandex.api_key');
        $this->folderId = config('services.yandex.folder_id');
        $this->url = config('services.yandex.url');
        $this->speechKitUrl = config('services.speechkit.url', 'http://speechkit:8000');
        $this->speechKitTimeout = config('services.speechkit.timeout', 30);
    }

    public function generateResponse(string $context, string $question): ?string
    {
        try {
            if (empty($this->apiKey) || empty($this->folderId)) {
                Log::error('YandexGPT API key or folder ID not configured');
                return null;
            }

            $currentPrompt = !empty($context) ? $context . "\n\n" . $question : $question;

            $messages = [
                [
                    'role' => 'user',
                    'text' => $currentPrompt,
                ]
            ];

            $response = Http::withHeaders([
                'Authorization' => 'Api-Key ' . $this->apiKey,
                'Content-Type' => 'application/json',
            ])
            ->timeout(60)
            ->post($this->url . '/foundationModels/v1/completion', [
                'modelUri' => "gpt://{$this->folderId}/yandexgpt-lite/latest",
                'completionOptions' => [
                    'stream' => false,
                    'temperature' => 0.3,
                    'maxTokens' => 2000,
                ],
                'messages' => $messages
            ]);

            if (!$response->successful()) {
                Log::error('YandexGPT API request failed', [
                    'status' => $response->status(),
                    'response' => $response->body(),
                    'context_length' => mb_strlen($context),
                    'question_length' => mb_strlen($question),
                ]);
                return null;
            }

            $data = $response->json();

            if (!isset($data['result']['alternatives'][0]['message']['text'])) {
                Log::error('YandexGPT completion response invalid', ['response' => $data]);
                return null;
            }

            $responseText = $data['result']['alternatives'][0]['message']['text'];

            $user = auth()->user();
            $tenantId = $user?->tenant_id;
            $userId = $user?->id;
            $usage = $data['result']['usage'] ?? $data['usage'] ?? null;
            if (is_array($usage)) {
                $this->aiUsageService->recordFromUsageArray(
                    service: AiUsage::SERVICE_YANDEX_LLM,
                    operation: AiUsage::OPERATION_COMPLETION,
                    tenantId: $tenantId,
                    userId: $userId,
                    usage: $usage,
                    metadata: [
                        'model_uri' => "gpt://{$this->folderId}/yandexgpt-lite/latest",
                        'input_chars' => mb_strlen($currentPrompt),
                        'output_chars' => mb_strlen((string) $responseText),
                    ],
                );
            } else {
                $this->aiUsageService->record(
                    service: AiUsage::SERVICE_YANDEX_LLM,
                    operation: AiUsage::OPERATION_COMPLETION,
                    tenantId: $tenantId,
                    userId: $userId,
                    requestsCount: 1,
                    promptTokens: null,
                    completionTokens: null,
                    totalTokens: null,
                    audioSeconds: null,
                    metadata: [
                        'model_uri' => "gpt://{$this->folderId}/yandexgpt-lite/latest",
                        'input_chars' => mb_strlen($currentPrompt),
                        'output_chars' => mb_strlen((string) $responseText),
                    ],
                );
            }

            return $responseText;
        } catch (Exception $e) {
            Log::error('YandexGPT completion error: ' . $e->getMessage(), [
                'context_length' => mb_strlen($context),
                'question_length' => mb_strlen($question),
            ]);
            return null;
        }
    }

    public function transcribe(string $filePath, string $language = 'ru-RU'): array
    {
        try {
            $response = Http::timeout($this->speechKitTimeout)
                ->post("{$this->speechKitUrl}/transcribe", [
                    'file_path' => $filePath,
                    'language' => $language,
                ]);

            if ($response->successful()) {
                return $response->json();
            }

            Log::error('SpeechKit transcribe error', [
                'status' => $response->status(),
                'body' => $response->body(),
            ]);

            return [
                'success' => false,
                'text' => '',
                'error' => "HTTP {$response->status()}: {$response->body()}",
            ];
        } catch (Exception $e) {
            Log::error('SpeechKit service error', [
                'message' => $e->getMessage(),
            ]);

            return [
                'success' => false,
                'text' => '',
                'error' => $e->getMessage(),
            ];
        }
    }

    public function speechKitHealth(): bool
    {
        try {
            $response = Http::timeout(5)->get("{$this->speechKitUrl}/health");
            return $response->successful();
        } catch (Exception $e) {
            return false;
        }
    }
}