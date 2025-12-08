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
use Illuminate\Support\Facades\Log;
use Symfony\Component\HttpFoundation\StreamedResponse;

class AudioController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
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
        if ($transcription) {
            $ragResult = RAG::answerSync($transcription);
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

        return new ChatHistoryResource($chatHistory);
    }

    public function stream(string $path): StreamedResponse|NotExistsResponse
    {
        $fullPath = storage_path("app/audio/{$path}");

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
