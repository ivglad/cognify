<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Exception;

class YandexService
{
    private string $apiKey;
    private string $folderId;
    private string $url;

    public function __construct()
    {
        $this->apiKey = config('services.yandex.api_key');
        $this->folderId = config('services.yandex.folder_id');
        $this->url = config('services.yandex.url');
    }

    public function generateResponse(string $context, string $question): ?string
    {
        try {
            if (empty($this->apiKey) || empty($this->folderId)) {
                Log::error('YandexGPT API key or folder ID not configured');
                return null;
            }

            $currentPrompt = "Контекст: {$context}\n\nВопрос: {$question}\n\nОтветь на вопрос, используя только информацию из контекста. Если в контексте нет информации для ответа, тогда ответь с юмором.";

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
            
            return $responseText;
        } catch (Exception $e) {
            Log::error('YandexGPT completion error: ' . $e->getMessage(), [
                'context_length' => mb_strlen($context),
                'question_length' => mb_strlen($question),
            ]);
            return null;
        }
    }
}