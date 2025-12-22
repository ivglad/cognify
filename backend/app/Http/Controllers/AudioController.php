<?php

namespace App\Http\Controllers;

use App\Enums\ChatMessageType;
use App\Facades\RAG;
use App\Facades\Yandex;
use App\Http\Requests\Audio\StoreAudioRequest;
use App\Http\Requests\Audio\UploadAudioRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Repositories\ChatHistoryRepository;
use App\Repositories\UserRepository;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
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
        // Используем диск 'audio' для получения правильного пути
        $fullPath = Storage::disk('audio')->path($path);

        if (!file_exists($fullPath)) {
            Log::warning('Audio file not found', [
                'requested_path' => $path,
                'full_path' => $fullPath,
                'exists' => file_exists($fullPath),
            ]);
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

    /**
     * Загрузка аудио файла с фронтенда (веб-интерфейса)
     */
    public function upload(UploadAudioRequest $request): ChatHistoryResource|NotExistsResponse
    {
        // Находим пользователя
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }

        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        // Сохраняем файл
        $file = $request->file('audio');
        $userId = $user->telegram_id ?? $user->id;
        $fileName = Str::uuid() . '.' . ($file->getClientOriginalExtension() ?: 'webm');
        $relativePath = "{$userId}/{$fileName}";

        // Сохраняем в storage/app/audio/{user_id}/{filename}
        // Используем диск 'audio', который настроен на storage/app/audio
        $savedPath = Storage::disk('audio')->putFileAs("{$userId}", $file, $fileName);
        
        // Проверяем, что файл действительно сохранился
        // $savedPath возвращает путь относительно корня диска audio, например "1/file.webm"
        $fullPath = Storage::disk('audio')->path($savedPath);
        if (!file_exists($fullPath)) {
            Log::error('Audio file not found after save', [
                'saved_path' => $savedPath,
                'full_path' => $fullPath,
                'relative_path' => $relativePath,
                'userId' => $userId,
            ]);
            return response()->json([
                'success' => false,
                'message' => 'Не удалось сохранить аудио файл'
            ], 500);
        }
        
        // metadataPath - это путь относительно корня диска audio, например "1/file.webm"
        // savedPath уже в правильном формате, так как диск 'audio' имеет root = storage/app/audio
        $metadataPath = $savedPath;

        $duration = $request->input('duration', 0);
        $fileSize = $file->getSize();
        $mimeType = $file->getMimeType() ?? 'audio/webm';
        
        // Парсим waveform из JSON строки
        $waveform = [];
        $waveformInput = $request->input('waveform');
        if ($waveformInput) {
            if (is_string($waveformInput)) {
                $decoded = json_decode($waveformInput, true);
                $waveform = is_array($decoded) ? $decoded : [];
            } elseif (is_array($waveformInput)) {
                $waveform = $waveformInput;
            }
        }

        Log::info('Audio uploaded from web', [
            'user_id' => $user->id,
            'telegram_id' => $user->telegram_id,
            'userId_used' => $userId,
            'relative_path' => $relativePath,
            'saved_path' => $savedPath,
            'metadata_path' => $metadataPath,
            'full_path' => $fullPath,
            'file_exists' => file_exists($fullPath),
            'duration' => $duration,
            'file_size' => $fileSize,
            'mime_type' => $mimeType,
            'waveform_length' => count($waveform),
        ]);

        // Создаем запись в БД БЕЗ транскрибации (пользователь нажмет кнопку транскрибации сам)
        // Используем metadataPath, который соответствует реальному пути файла
        $chatHistory = $this->chatHistoryRepository->create(
            user: $user,
            userMessage: '', // Пусто пока не транскрибировано
            botResponse: '', // Пусто пока нет транскрипции
            messageType: ChatMessageType::VOICE->value,
            metadata: [
                'audio_path' => $metadataPath, // Используем путь, соответствующий сохраненному файлу
                'duration' => $duration,
                'file_size' => $fileSize,
                'mime_type' => $mimeType,
                'waveform' => $waveform,
                'transcription_success' => null, // Еще не транскрибировано
            ],
        );

        return new ChatHistoryResource($chatHistory);
    }
}
