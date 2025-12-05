<?php

namespace App\Http\Controllers;

use App\Enums\ChatMessageType;
use App\Http\Requests\Audio\StoreAudioRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Repositories\ChatHistoryRepository;
use App\Repositories\UserRepository;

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

        $chatHistory = $this->chatHistoryRepository->create(
            user: $user,
            userMessage: $request->transcription ?? '',
            botResponse: '',
            messageType: ChatMessageType::VOICE->value,
            metadata: [
                'audio_path' => $request->audio_path,
                'duration' => $request->duration,
                'file_size' => $request->file_size,
                'mime_type' => $request->mime_type ?? 'audio/ogg',
            ],
        );

        return new ChatHistoryResource($chatHistory);
    }
}
