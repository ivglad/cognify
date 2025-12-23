<?php

namespace App\Http\Controllers;

use App\Enums\ChatMessageType;
use App\Facades\RAG;
use App\Facades\Yandex;
use App\Http\Requests\Audio\StoreAudioRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Repositories\ChatHistoryRepository;
use App\Repositories\UserRepository;
use App\Services\AiUsageService;
use App\Support\AiUsage;
use Illuminate\Support\Facades\Log;
use Symfony\Component\HttpFoundation\StreamedResponse;

class AudioController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
        private AiUsageService $aiUsageService,
    ) {}

    public function store(StoreAudioRequest $request): ChatHistoryResource|NotExistsResponse
    {
        $user = $this->userRepository->findByTelegramId($request->telegram_id);

        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $transcribeResult = Yandex::transcribe($request->audio_path);
        $transcription = $transcribeResult['text'] ?? '';

        Log::info('Audio transcription', [
            'audio_path' => $request->audio_path,
            'success' => $transcribeResult['success'] ?? false,
            'transcription' => $transcription,
        ]);

        $botResponse = '';
        $ragResult = null;
        if ($transcription) {
            $tenantId = $user->getTenantIdForRag();
            $ragResult = RAG::answerSync($transcription, $tenantId);
            $botResponse = $ragResult['answer'] ?? '';
        }

        $chatHistory = $this->chatHistoryRepository->create(
            user: $user,
            userMessage: $transcription,
            botResponse: $botResponse,
            messageType: ChatMessageType::VOICE->value,
            metadata: [
                'audio_path' => $request->audio_path,
                'duration' => $request->duration,
                'file_size' => $request->file_size,
                'mime_type' => $request->mime_type ?? 'audio/ogg',
                'transcription_success' => $transcribeResult['success'] ?? false,
                'transcription_error' => $transcribeResult['error'] ?? null,
            ],
        );

        $durationSeconds = is_int($request->duration) && $request->duration >= 0 ? $request->duration : null;
        $this->aiUsageService->record(
            service: AiUsage::SERVICE_YANDEX_STT,
            operation: AiUsage::OPERATION_TRANSCRIBE,
            tenantId: $user->tenant_id,
            userId: $user->id,
            requestsCount: 1,
            audioSeconds: $durationSeconds,
            metadata: [
                'chat_history_id' => $chatHistory->id,
                'audio_path' => $request->audio_path,
                'file_size' => $request->file_size,
                'mime_type' => $request->mime_type ?? 'audio/ogg',
                'success' => (bool) ($transcribeResult['success'] ?? false),
            ],
        );

        if (is_array($ragResult)) {
            $usage = $ragResult['usage'] ?? null;
            if (is_array($usage)) {
                $this->aiUsageService->recordFromUsageArray(
                    service: AiUsage::SERVICE_RAG_LLM,
                    operation: AiUsage::OPERATION_ANSWER,
                    tenantId: $user->tenant_id,
                    userId: $user->id,
                    usage: $usage,
                    metadata: [
                        'chat_history_id' => $chatHistory->id,
                        'message_type' => ChatMessageType::VOICE->value,
                    ],
                );
            } else {
                $this->aiUsageService->record(
                    service: AiUsage::SERVICE_RAG_LLM,
                    operation: AiUsage::OPERATION_ANSWER,
                    tenantId: $user->tenant_id,
                    userId: $user->id,
                    requestsCount: 1,
                    metadata: [
                        'chat_history_id' => $chatHistory->id,
                        'message_type' => ChatMessageType::VOICE->value,
                    ],
                );
            }
        }

        return new ChatHistoryResource($chatHistory);
    }

    public function stream(string $path): StreamedResponse|NotExistsResponse
    {
        // Per-tenant структура: path = {tenant_id}/audio/{telegram_id}/{filename}
        $fullPath = storage_path("app/tenants/{$path}");

        if (!file_exists($fullPath)) {
            return new NotExistsResponse('Аудио файл не найден');
        }

        $mimeType = mime_content_type($fullPath) ?: 'audio/ogg';

        return response()->stream(function () use ($fullPath) {
            readfile($fullPath);
        }, 200, [
            'Content-Type' => $mimeType,
            'Content-Length' => filesize($fullPath),
            'Accept-Ranges' => 'bytes',
        ]);
    }
}
