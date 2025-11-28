<?php

namespace App\Jobs;

use App\Models\ChatHistory;
use App\Enums\ChatMessageType;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Exception;

class GenerateAnswerInRAG implements ShouldQueue
{
    use Queueable;

    public $tries = 10;
    public $backoff = 1;
    public $timeout = 300;

    public function __construct(
        public string $query,
        public string $tenantId = '1',
        public ?int $contextLimit = null,
        public ?int $userId = 1
    ) {}

    public function handle(): array
    {
        $url = config('services.rag.url') . '/answer';
        $timeout = config('services.rag.timeout', 60);

        $payload = [
            'tenant_id' => $this->tenantId,
            'query' => $this->query,
        ];

        if ($this->contextLimit !== null) {
            $payload['context_limit'] = $this->contextLimit;
        }

        $res = Http::timeout($timeout)->post($url, $payload);

        if (!$res->successful()) {
            Log::error('RAG answer failed', [
                'status' => $res->status(),
                'body' => $res->body(),
            ]);

            if ($this->attempts() === $this->tries) {
                $this->storeChatHistory(
                    messageType: ChatMessageType::ERROR,
                    botResponse: '',
                    metadata: [
                        'error'     => $res->body(),
                        'code'      => $res->status(),
                        'tenant_id' => $this->tenantId,
                    ]
                );
            }

            throw new Exception('RAG answer failed: ' . $res->body());
        }

        $data = $res->json();

        $this->storeChatHistory(
            messageType: ChatMessageType::TEXT,
            botResponse: $data['answer'] ?? '',
            metadata: [
                'contexts'   => $data['contexts'] ?? [],
                'tenant_id'  => $this->tenantId,
            ]
        );

        Log::info('RAG answer generated', [
            'query' => $this->query,
            'answer' => $data['answer'] ?? '',
            'contexts_count' => count($data['contexts'] ?? []),
        ]);

        return $data;
    }

    private function storeChatHistory(ChatMessageType $messageType, string $botResponse, array $metadata): void
    {
        ChatHistory::create([
            'user_id'      => $this->userId,
            'user_message' => $this->query,
            'bot_response' => $botResponse,
            'message_type' => $messageType->value,
            'metadata'     => $metadata,
        ]);
    }
}
